# API — UniEventos

> [← Volver al índice de documentación](../README.md)

> Contrato de endpoints REST (FastAPI). Prefijo base: `/api/v1` (excepto `GET /health`, fuera del prefijo — ver [`architecture.md`](../architecture/architecture.md)).
> Autenticación: `Authorization: Bearer <access_token>` (JWT) salvo endpoints marcados como públicos.
>
> **Estado real:** los **37 endpoints** listados abajo están implementados en `backend/app/api/v1/` y verificados uno por uno contra el `openapi.json` real de la aplicación — no quedó ninguno documentado-y-no-implementado, ni ninguno implementado-y-no-documentado. Ver la sección "Discrepancias encontradas" al final para matices de comportamiento (paginación, rate limiting) que sí difieren de lo aquí escrito.

---

## 1. Auth (`/auth`)

| Método | Ruta | Rol requerido | Descripción |
|---|---|---|---|
| POST | `/auth/register` | Público | Registro de usuario. Detecta dominio de correo y clasifica automáticamente `publico` vs `universitario`. |
| POST | `/auth/verify-email` | Público (con correo pendiente) | Valida código OTP recibido por correo. |
| POST | `/auth/resend-otp` | Público | Reenvía código OTP (correo o recuperación). |
| POST | `/auth/login` | Público | Retorna `access_token` + `refresh_token`. |
| POST | `/auth/refresh` | Público (con refresh_token válido) | Renueva access token. |
| POST | `/auth/forgot-password` | Público | Envía OTP de recuperación. |
| POST | `/auth/reset-password` | Público (con OTP válido) | Cambia contraseña. |
| POST | `/auth/logout` | Autenticado | Invalida refresh token. |

## 2. Usuarios (`/users`)

| Método | Ruta | Rol requerido | Descripción |
|---|---|---|---|
| GET | `/users/me` | Autenticado | Perfil propio. |
| PATCH | `/users/me` | Autenticado | Editar perfil (nombre, carrera, foto, push token, etc.). |
| POST | `/users/me/change-password` | Autenticado | Cambiar contraseña estando logueado. |
| DELETE | `/users/me` | Autenticado | Soft-delete de cuenta propia. |
| POST | `/users/me/document-verification` | Autenticado (universitario) | Sube imagen de documento, dispara OCR/matching. |
| GET | `/users/me/document-verification/status` | Autenticado (universitario) | Consulta estado de verificación. |
| POST | `/users` | admin_institucion, staff_institucion (con permiso `gestionar_usuarios`) | Alta manual de usuario dentro de la institución. |
| GET | `/users` | admin_institucion, staff_institucion | Lista usuarios de la institución (con filtros). |
| PATCH | `/users/{user_id}/suspend` | admin_institucion, super_admin | Suspende cuenta. |

## 3. Instituciones (`/institutions`)

| Método | Ruta | Rol requerido | Descripción |
|---|---|---|---|
| POST | `/institutions` | Público | Solicitud de registro de nueva institución (queda `pendiente`). |
| GET | `/institutions/{id}` | Público | Datos públicos de una institución (nombre, logo, descripción). |
| PATCH | `/institutions/me` | admin_institucion | Editar datos propios (dominios de correo, logo, descripción). |
| GET | `/institutions/me/staff` | admin_institucion | Lista de staff. |
| POST | `/institutions/me/staff` | admin_institucion | Crear cuenta de staff con permisos. |
| PATCH | `/institutions/me/staff/{user_id}` | admin_institucion | Editar permisos o dar de baja staff. |
| GET | `/institutions/pending` | super_admin | Lista de instituciones pendientes de aprobación. |
| PATCH | `/institutions/{id}/approve` | super_admin | Aprueba institución. |
| PATCH | `/institutions/{id}/reject` | super_admin | Rechaza institución (con motivo). |
| PATCH | `/institutions/{id}/suspend` | super_admin | Suspende institución activa. |

> **Nota:** no existe `DELETE /institutions/{id}` — ver [`product/business-rules.md`](../product/business-rules.md) regla #12 y [`../architecture/database.md`](../architecture/database.md) sección 15.

## 4. Eventos (`/events`)

| Método | Ruta | Rol requerido | Descripción |
|---|---|---|---|
| GET | `/events` | Autenticado | Lista/búsqueda de eventos visibles para el usuario (público + privados de su institución), con filtros: categoría, ciudad, fecha, modalidad, pagado/gratis, texto libre. |
| GET | `/events/map` | Autenticado | Variante optimizada para mapa: retorna solo campos de geolocalización + resumen, filtrable por bounding box/ciudad. |
| GET | `/events/{id}` | Autenticado | Detalle completo de un evento. |
| POST | `/events` | admin_institucion, staff_institucion (permiso `crear_eventos`) | Crear evento (`borrador` por defecto). Requiere institución `aprobado`. |
| PATCH | `/events/{id}` | admin_institucion, staff_institucion (permiso `crear_eventos`) | Editar evento. Si cambia fecha/lugar y ya está publicado, dispara notificación a inscritos. |
| PATCH | `/events/{id}/publish` | admin_institucion, staff_institucion | Cambia estado a `publicado`. |
| PATCH | `/events/{id}/cancel` | admin_institucion, staff_institucion | Cancela evento, libera inscripciones, notifica. |
| POST | `/events/{id}/duplicate` | admin_institucion, staff_institucion | Crea copia en `borrador`. Requiere institución `aprobado`. |
| GET | `/events/mine/agenda` | admin_institucion, staff_institucion | Agenda institucional (todos los eventos propios, filtrables por estado). |
| GET | `/events/{id}/attendees` | admin_institucion, staff_institucion (permiso `gestionar_asistencia`) | Lista de inscritos con filtros por estado (confirmado/en_espera/asistio/no_asistio). |
| GET | `/events/{id}/report` | admin_institucion, staff_institucion (permiso `ver_reportes`) | Métricas del evento (show-up rate, calificación promedio, inscripciones en el tiempo). |

## 5. Inscripciones (`/registrations`)

| Método | Ruta | Rol requerido | Descripción |
|---|---|---|---|
| POST | `/events/{id}/register` | Autenticado | Inscribirse a un evento (o unirse a lista de espera si no hay cupo). Si `es_pagado=true`, la inscripción queda `confirmado`/`requiere_pago=true` — el checkout es un paso posterior, no bloquea la inscripción en sí. |
| POST | `/registrations/{id}/simulate-payment` | Autenticado (dueño de la inscripción) | Ejecuta el checkout simulado, marca `requiere_pago=false`. |
| DELETE | `/registrations/{id}` | Autenticado (dueño) | Cancela inscripción propia. |
| GET | `/registrations/me` | Autenticado | Lista de inscripciones propias (para calendario personal / historial). |
| POST | `/registrations/{id}/check-in-code` | Autenticado (dueño) | Envía el código de asistencia ingresado; valida ventana de tiempo y marca `asistio`. |
| PATCH | `/registrations/{id}/mark-attendance` | admin_institucion, staff_institucion (permiso `gestionar_asistencia`) | Marca asistencia manualmente (`asistio`/`no_asistio`). |

## 6. Código de asistencia (`/events/{id}/attendance-code`)

| Método | Ruta | Rol requerido | Descripción |
|---|---|---|---|
| POST | `/events/{id}/attendance-code/activate` | admin_institucion, staff_institucion (permiso `gestionar_asistencia`) | Genera y activa código con ventana de validez. Invalida el anterior si existía. |
| PATCH | `/events/{id}/attendance-code/deactivate` | admin_institucion, staff_institucion (permiso `gestionar_asistencia`) | Desactiva el código vigente manualmente antes de que expire. |
| GET | `/events/{id}/attendance-code/current` | admin_institucion, staff_institucion (permiso `gestionar_asistencia`) | Consulta el código activo actual (para mostrarlo/proyectarlo). |

## 7. Reseñas (`/reviews`)

| Método | Ruta | Rol requerido | Descripción |
|---|---|---|---|
| POST | `/events/{id}/reviews` | Autenticado (con `estado_asistencia=asistio` en ese evento) | Crear reseña. |
| GET | `/events/{id}/reviews` | Autenticado | Lista paginada de reseñas de un evento. |
| PATCH | `/reviews/{id}` | Autenticado (dueño, dentro de ventana editable de 15 días) | Editar reseña propia. |
| DELETE | `/reviews/{id}` | Autenticado (dueño) o super_admin | Elimina/oculta reseña propia o por moderación. |

## 8. Notificaciones (`/notifications`)

| Método | Ruta | Rol requerido | Descripción |
|---|---|---|---|
| GET | `/notifications/me` | Autenticado | Lista de notificaciones propias, paginada. |
| PATCH | `/notifications/{id}/read` | Autenticado (dueño) | Marca como leída. |
| PATCH | `/notifications/read-all` | Autenticado | Marca todas como leídas. |

## 9. Documentos / Verificación (`/verification`)

| Método | Ruta | Rol requerido | Descripción |
|---|---|---|---|
| GET | `/verification/pending` | admin_institucion | Cola de verificaciones de documento pendientes de revisión manual. |
| PATCH | `/verification/{id}/approve` | admin_institucion | Aprueba manualmente. |
| PATCH | `/verification/{id}/reject` | admin_institucion | Rechaza manualmente (con comentario). |

## 10. Reportes de abuso (`/abuse-reports`)

| Método | Ruta | Rol requerido | Descripción |
|---|---|---|---|
| POST | `/abuse-reports` | Autenticado | Reportar evento/reseña/usuario/institución. |
| GET | `/abuse-reports` | super_admin | Lista de reportes pendientes. |
| PATCH | `/abuse-reports/{id}/resolve` | super_admin | Marca como revisado (válido/inválido) y aplica acción real si es válido (oculta reseña / suspende usuario o institución). |

## 11. Plataforma / métricas (`/platform`)

| Método | Ruta | Rol requerido | Descripción |
|---|---|---|---|
| GET | `/platform/metrics` | super_admin | Métricas globales (instituciones activas/pendientes, eventos totales/publicados, usuarios activos/totales, inscripciones totales). |

---

## 12. Diagramas de secuencia — flujos multi-endpoint reales

### 12.1 Inscripción con cupo, lista de espera y checkout simulado

```mermaid
sequenceDiagram
    participant M as App móvil
    participant API as POST /events/{id}/register
    participant RS as registration_service
    participant DB as MongoDB (events, registrations)
    participant NS as notification_service

    M->>API: POST /events/{id}/register
    API->>RS: register_to_event(usuario, evento_id)
    RS->>DB: valida estado=publicado, visibilidad, documento_verificado si aplica
    alt validacion falla
        RS-->>M: 403/409 con code especifico<br/>(nunca convierte en espera silenciosamente)
    else validacion OK
        RS->>DB: session.with_transaction:<br/>find_one_and_update atomico sobre inscritos_actuales < cupo_maximo
        alt cupo disponible
            DB-->>RS: claim exitoso
            RS->>DB: insert Registration (estado_inscripcion=confirmado)
        else sin cupo
            RS->>DB: en_espera_actual += 1
            RS->>DB: insert Registration (estado_inscripcion=en_espera)
        end
        RS-->>M: 201 Registration (requiere_pago=true si es_pagado)
    end

    opt Si requiere_pago = true
        M->>API: POST /registrations/{id}/simulate-payment
        API->>DB: insert PaymentSimulated (estado=pagado_simulado)
        API->>DB: Registration.requiere_pago = false, pago_id = payment.id
        API-->>M: 200 Registration actualizada
    end

    M->>API: DELETE /registrations/{id}
    API->>RS: cancel_registration(usuario, registration_id)
    RS->>DB: session.with_transaction:<br/>marca cancelado/inactiva
    alt era confirmado
        RS->>DB: inscritos_actuales -= 1
        RS->>DB: find_one_and_update: primer en_espera activo ordenado por fecha_registro
        alt habia alguien en espera
            RS->>DB: promovido a confirmado, en_espera_actual -= 1
            RS->>NS: create_and_send(PROMOCION_LISTA_ESPERA, promovido)
            NS-->>M: push (best-effort, fuera de la transaccion)
        end
    else era en_espera
        RS->>DB: en_espera_actual -= 1 (sin promocion)
    end
    RS-->>M: 200 Registration cancelada
```

### 12.2 Toma de asistencia con código

```mermaid
sequenceDiagram
    participant Staff as App móvil (institución)
    participant Est as App móvil (estudiante)
    participant API as attendance_service
    participant DB as MongoDB (attendance_codes, registrations)
    participant NS as notification_service

    Staff->>API: POST /events/{id}/attendance-code/activate
    API->>DB: desactiva codigo anterior (activo=false)
    API->>DB: genera codigo alfanumerico, nueva ventana de validez
    API->>NS: create_and_send(CODIGO_HABILITADO) a cada inscrito activo
    NS-->>Est: push "Código de asistencia habilitado"
    API-->>Staff: 200 codigo + ventana (para proyectar)

    Est->>API: POST /registrations/{id}/check-in-code {codigo}
    API->>DB: valida registration.activa y no asistio todavia
    API->>DB: valida rate limit (menos de 5 fallos en 60s)
    API->>DB: busca codigo activo del evento, valida ventana vigente
    alt codigo correcto y vigente
        API->>DB: estado_asistencia=asistio, metodo_validacion=codigo, fecha_checkin=ahora
        API-->>Est: 200 Registration actualizada
    else codigo incorrecto
        API->>DB: registra intento fallido (TTL 60s)
        API-->>Est: 409 INVALID_CODE
    end

    Staff->>API: PATCH /registrations/{id}/mark-attendance {asistio}
    API->>DB: estado_asistencia, metodo_validacion=manual,<br/>validado_por=staff.id, fecha_checkin
    API-->>Staff: 200 Registration actualizada
```

---

## Notas transversales

- **Errores:** formato estándar `{ "detail": "mensaje", "code": "ERROR_CODE" }` en el 100% de las respuestas, incluyendo errores 422 de validación de body/query (homogeneizado en la Fase 12 — antes usaban el formato por defecto de FastAPI, distinto al del resto de la API).
- **Permisos de staff:** los endpoints de institución validan no solo el rol (`admin_institucion`/`staff_institucion`) sino también el arreglo `permisos` del usuario cuando aplica (`crear_eventos`, `gestionar_asistencia`, `ver_reportes`, `gestionar_usuarios`).
- **Paginación:** ver "Discrepancias encontradas" — no es uniforme en todos los `GET` de listas como se planeaba originalmente.
- **Rate limiting:** `POST /registrations/{id}/check-in-code` tiene rate limiting real implementado (máx. 5 intentos fallidos por usuario/evento en 60 segundos, ver [`product/business-rules.md`](../product/business-rules.md) regla #6). `/auth/*` **no** tiene rate limiting a nivel de red/infraestructura — ver discrepancias.

---

## Discrepancias encontradas (spec original vs. código real)

1. **Paginación no es uniforme.** La nota original decía "todos los `GET` de listas usan `?page=&page_size=`". En la implementación real, solo `GET /events/{id}/reviews` y `GET /notifications/me` reciben y usan esos query params. `GET /events`, `GET /events/mine/agenda`, `GET /registrations/me`, `GET /users`, `GET /institutions/me/staff`, `GET /institutions/pending` y `GET /abuse-reports` devuelven la lista completa sin paginar — aceptable para el volumen esperado del MVP, pero diferente de lo documentado originalmente.
2. **Rate limiting de `/auth/*` no está implementado a nivel de infraestructura.** La nota original lo "sugería" para `/auth/*` en general; lo único implementado ahí es una mitigación puntual (máximo 5 intentos por código OTP antes de invalidarlo, en `auth_service.py`), no un rate limit por IP/usuario a nivel de red. `check-in-code`, en cambio, sí tiene rate limiting real y completo (ver sección 6/regla #6).
3. **`POST /events/{id}/register` no "retorna una referencia para pasar por checkout"** como decía la redacción original — el checkout es simplemente otra llamada (`POST /registrations/{id}/simulate-payment`) usando el mismo `registration.id` que ya devolvió el registro; no hay un objeto de "referencia de pago" intermedio separado.
4. **`GET /events/{id}/report` es el único endpoint de reportes** — no existe un endpoint de "reporte de institución" agregado pese a que `product.md` CU-31 lo menciona (ver [`roadmap.md`](../roadmap.md) Fase 11 y [`architecture.md`](../architecture/architecture.md)).
5. **Todos los demás endpoints documentados existen tal cual, y no se encontró ningún endpoint implementado que no estuviera documentado** (verificado contra `openapi.json` real de la aplicación, ruta por ruta, en esta revisión).
