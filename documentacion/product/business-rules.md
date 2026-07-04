# Reglas de negocio — UniEventos

> [← Volver al índice de documentación](../README.md) · [Producto](product.md)

Las 12 reglas de negocio clave de [`product.md`](product.md) sección 7, extraídas a un documento dedicado. Para las reglas con lógica de decisión no trivial se incluye un diagrama de flujo (`flowchart`) que refleja el código real de `backend/app/services/`, no solo el enunciado original — donde el comportamiento implementado difiere de la especificación, queda anotado explícitamente como **Estado real**.

---

## Regla #1 — Clasificación automática por dominio de correo

> Al registrarse, el backend compara el dominio del correo contra la lista de dominios institucionales **aprobados**. Si coincide → `tipo_usuario = universitario`, se asocia `institucion_id` y se exige verificación OTP. Si no coincide con ninguno → `tipo_usuario = publico`.

Implementado en `backend/app/services/auth_service.py::register` + `_find_institution_by_domain`.

```mermaid
flowchart TD
    A[POST /auth/register] --> B{Correo ya existe?}
    B -- si --> B1[409 EMAIL_ALREADY_EXISTS]
    B -- no --> C[Extraer dominio del correo]
    C --> D{Existe institucion con ese dominio<br/>Y estado_aprobacion = aprobado?}
    D -- si --> E[tipo_usuario = universitario<br/>rol = estudiante<br/>institucion_id asignado<br/>correo_verificado = false<br/>documento_verificado = pendiente]
    D -- no --> F[tipo_usuario = publico<br/>institucion_id = null<br/>correo_verificado = true<br/>documento_verificado = no_aplica]
    E --> G[Genera OTP 6 digitos, expira en 15 min<br/>VerificationCode.insert]
    G --> H[EmailService.send_otp - MOCK: log en stderr]
    H --> I[201 - requiere_verificacion_correo = true]
    F --> J[201 - requiere_verificacion_correo = false]
```

**Nota:** una institución con `estado_aprobacion = pendiente` o `rechazado` **no clasifica** a sus correos como universitarios — sus usuarios entran como `publico` hasta que la institución sea aprobada (regla #10).

---

## Regla #2 — Una institución a la vez

> Un usuario universitario solo puede pertenecer a una institución a la vez (MVP). Cambiar de institución requiere revalidar correo y documento.

No hay ningún endpoint para "cambiar de institución" — `institucion_id` se asigna una única vez en el registro y nunca se reasigna desde ningún service. La regla se cumple por simple ausencia de la funcionalidad, no por una validación activa.

---

## Regla #3 — Visibilidad de eventos

> `publico`: visible e inscribible por cualquier usuario. `privado`: visible e inscribible solo por usuarios cuyo `institucion_id` coincide con el del evento.

Implementado en `backend/app/services/event_service.py::_ensure_can_view` (bloquea `GET /events/{id}` de un evento privado ajeno) y en el filtro de `list_events`/`list_events_map` (`e.visibilidad == PUBLICO or e.institucion_id == current_user.institucion_id`). También se re-valida en `registration_service.register_to_event` antes de aceptar una inscripción — la visibilidad no es solo un filtro de listado, también es una validación de negocio en el momento de inscribirse.

---

## Regla #4 — Verificación de documento no bloquea el uso básico

> No bloquea el uso básico de la app, pero sí puede ser requisito obligatorio para inscribirse a eventos que la institución marque `requiere_verificacion_documento = true`.

Implementado en `registration_service.register_to_event`: si el evento lo requiere y `current_user.documento_verificado != verificado`, se rechaza con `ForbiddenError(code="DOCUMENT_VERIFICATION_REQUIRED")`. **Punto explícitamente verificado durante el desarrollo:** esta validación **nunca** convierte silenciosamente la inscripción en lista de espera — rechaza con un error claro antes de tocar el cupo del evento.

---

## Regla #5 — Cupo y lista de espera

> Si `inscritos_actuales >= cupo_maximo`, el usuario se une a lista de espera. Al cancelarse una confirmada, se promueve automáticamente al primero en espera (por `fecha_registro`) y se le notifica.

Implementado en `backend/app/services/registration_service.py::register_to_event` (claim de cupo) y `cancel_registration` (liberación + promoción), ambos dentro de una transacción multi-documento de MongoDB (`session.with_transaction`) para que el conteo de cupo sea atómico bajo concurrencia real.

```mermaid
flowchart TD
    A[POST /events/id/register] --> B{Evento publicado?<br/>Visibilidad OK?<br/>Requiere doc verificado?}
    B -- falla algo --> B1[4xx con code especifico]
    B -- OK --> C{Ya existe inscripcion<br/>activa de este usuario?}
    C -- si --> C1[409 ALREADY_REGISTERED]
    C -- no --> D{cupo_maximo es null?}
    D -- si, sin limite --> E[inscritos_actuales += 1<br/>estado = confirmado]
    D -- no --> F["find_one_and_update atomico:<br/>inscritos_actuales menor que cupo_maximo ?"]
    F -- si, cupo libre --> E
    F -- no, sin cupo --> G[en_espera_actual += 1<br/>estado = en_espera]
    E --> H[Insert Registration en la misma transaccion]
    G --> H
    H --> I[201 Registration]

    J[DELETE /registrations/id] --> K{estado_inscripcion era confirmado?}
    K -- si --> L[inscritos_actuales -= 1]
    L --> M["find_one_and_update: primer en_espera activo<br/>ordenado por fecha_registro asc"]
    M -- encontrado --> N[Promovido a confirmado<br/>inscritos_actuales += 1, en_espera_actual -= 1]
    N --> O[Notificacion PROMOCION_LISTA_ESPERA al promovido]
    K -- no, era en_espera --> P[en_espera_actual -= 1<br/>sin promocion]
```

**Detalle técnico no trivial:** el índice único que impide doble inscripción es **parcial** (`{"activa": true}`), no un unique simple — ver [`database.md`](../architecture/database.md) sección de notas de implementación.

---

## Regla #6 — Código de asistencia

> Solo válido dentro de la ventana de validez. Solo lo puede canjear quien ya tenga una inscripción previa. Un mismo código no se reutiliza para la misma persona. La institución puede regenerar el código en cualquier momento.

Implementado en `backend/app/services/attendance_service.py`.

```mermaid
flowchart TD
    A[POST /registrations/id/check-in-code] --> B{Registration existe<br/>y pertenece al usuario?}
    B -- no --> B1[404 / 403]
    B -- si --> C{registration.activa?}
    C -- no --> C1[409 NO_REGISTRATION]
    C -- si --> D{estado_asistencia ya es asistio?}
    D -- si --> D1[409 ALREADY_CHECKED_IN]
    D -- no --> E{Rate limit: 5+ intentos<br/>fallidos en 60s?}
    E -- si --> E1[409 RATE_LIMITED]
    E -- no --> F{Existe codigo activo<br/>para el evento?}
    F -- no --> F1[409 NO_ACTIVE_CODE]
    F -- si --> G{Ventana de validez vencida?}
    G -- si --> G1[Se desactiva perezosamente<br/>409 NO_ACTIVE_CODE]
    G -- no --> H{codigo ingresado == codigo activo?}
    H -- no --> H1[Registra intento fallido<br/>409 INVALID_CODE]
    H -- si --> I[estado_asistencia = asistio<br/>metodo_validacion = codigo<br/>fecha_checkin = ahora]

    J[POST activate-code] --> K[Desactiva el codigo anterior del evento<br/>activo = false, no se borra]
    K --> L[Genera codigo alfanumerico 6 caracteres<br/>excluye 0/O/1/I/L ambiguos]
    L --> M[Nueva ventana: ahora + duracion_minutos]
    M --> N[Notifica CODIGO_HABILITADO<br/>a todos los inscritos activos]
```

**Decisiones tomadas sin spec exacta (documentadas en el propio código, `attendance_service.py`):** ventana por duración en minutos desde activación (no rango de fechas explícito, default 15 min); expiración perezosa (sin cron, se desactiva la primera vez que alguien consulta después de vencida); rate limiting de 5 intentos fallidos por `(usuario, evento)` en 60 segundos, vía una colección auxiliar `attendance_redeem_attempts` con TTL — no especificado en las specs, agregado como mitigación básica de fuerza bruta.

---

## Regla #7 — Asistencia manual con auditoría

> Siempre disponible como respaldo/corrección; queda registrada con `metodo_validacion = manual` y quién la marcó.

Implementado en `attendance_service.mark_attendance_manual`: setea `validado_por = current_user.id` y `fecha_checkin` (incluso en el marcado manual, para que la auditoría de "cuándo" quede completa igual que con el canje por código) — este último detalle no estaba explícito en `database.md`, fue una decisión tomada durante la implementación.

---

## Regla #8 — Reseñas

> Solo puede reseñar un usuario con `estado_asistencia = asistio`, y solo una reseña por usuario por evento (editable hasta X días después, configurable).

Implementado en `backend/app/services/review_service.py`. La ventana editable es una única constante `DIAS_VENTANA_EDICION = 15`. El recalculo de `calificacion_promedio`/`total_resenas` usa una agregación Mongo (`$avg`/`$sum` sobre reseñas `estado=activo`) dentro de la **misma transacción** que el insert/update de la reseña — exacto siempre, no un incremento acumulativo que pueda desincronizarse.

---

## Regla #9 — Eventos pagados (simulados)

> El checkout no cobra dinero real; registra una orden simulada `pagado_simulado` y desbloquea la confirmación.

Implementado en `backend/app/services/payment_simulated_service.py`, marcado `# MOCK:` en el código. Detalle no especificado en las specs: `Registration.requiere_pago` pasa a `false` recién después de pagar (no antes) — necesario para distinguir "ya pagó" de "nunca requirió pago" en un segundo intento de pago.

---

## Regla #10 — Aprobación de instituciones

> Una institución no puede crear eventos hasta que `estado_aprobacion = aprobado` por el Super Admin.

```mermaid
flowchart TD
    A[POST /institutions] --> B[Crea admin_institucion<br/>correo_verificado = true sin OTP]
    B --> C[Crea Institution<br/>estado_aprobacion = pendiente]
    C --> D[Super Admin: GET /institutions/pending]
    D --> E{Decision}
    E -- aprobar --> F[estado_aprobacion = aprobado<br/>aprobado_por, fecha_aprobacion]
    E -- rechazar --> G[estado_aprobacion = rechazado<br/>motivo_rechazo]
    F --> H[POST /events y POST /events/id/duplicate<br/>ahora permitidos]
    G --> I[POST /events sigue bloqueado:<br/>403 INSTITUTION_NOT_APPROVED]
```

**Decisión de alcance tomada durante la implementación:** la regla se aplica literalmente solo a **crear** (`POST /events`) y **duplicar** (que también crea un documento nuevo) — no a editar/publicar/cancelar eventos que ya existían de cuando la institución sí estaba aprobada (por ejemplo, si luego es suspendida, sus eventos existentes se pueden seguir gestionando, solo no se pueden crear eventos nuevos).

---

## Regla #11 — Notificaciones obligatorias (push)

> Cambio de fecha/lugar/cancelación de un evento inscrito; apertura de código de asistencia; resultado de verificación de documento; recordatorio configurable antes del evento.

Punto central: `backend/app/services/notification_service.py::create_and_send` — inserta en Mongo y, si hay `expo_push_token` + `EXPO_ACCESS_TOKEN`, intenta push real vía Expo Push API (`httpx`); si falta cualquiera de los dos, solo lo deja registrado en logs sin fallar el flujo que lo invoca.

| Disparador | Conectado desde | Estado |
|---|---|---|
| Cambio de fecha/hora/lugar | `event_service.update_event` | ✅ Implementado |
| Cancelación de evento | `event_service.cancel_event` | ✅ Implementado |
| Código de asistencia habilitado | `attendance_service.activate_code` | ✅ Implementado |
| Resultado de verificación de documento | `verification_service` (aprobación automática/manual/rechazo) | ✅ Implementado |
| Promoción desde lista de espera | `registration_service.cancel_registration` | ✅ Implementado (no listado en la regla original, pero es un disparador obligatorio real del negocio) |
| Recordatorio configurable (1 día / 1 hora antes) | — | ❌ **No implementado** — requeriría un scheduler/cron que el proyecto no tiene |

---

## Regla #12 — Soft delete

> Ningún registro se borra físicamente por defecto; se marca `estado`/`activo` para preservar historial.

| Colección | Campo de soft-delete | Verificado |
|---|---|---|
| `users` | `estado_cuenta = eliminado` (`user_service.delete_account`) | ✅ |
| `institutions` | `estado: activo\|eliminado` en el modelo, **pero ningún service lo setea a `eliminado`** | ⚠️ Campo existe, acción nunca implementada (ver `roadmap.md` Fase 2) |
| `events` | `estado = cancelado` (no elimina, cancela) | ✅ (modelo de ciclo de vida, no un booleano `activo` separado) |
| `registrations` | `activa = false` + `estado_inscripcion = cancelado` | ✅ |
| `reviews` | `estado: activo\|oculto_por_moderacion\|eliminado` | ✅ |

**Únicas excepciones documentadas y aceptadas a "nada se borra físicamente":** `verification_codes` y `attendance_redeem_attempts` usan TTL index de MongoDB (borrado automático al expirar) — son datos transitorios de seguridad/rate-limiting, no historial de negocio.
