# Modelo de datos — UniEventos

> [← Volver al índice de documentación](../README.md)

> Motor: **MongoDB Atlas**. Acceso desde FastAPI vía **Motor** (driver async) + **Beanie** (ODM sobre Pydantic) — ver justificación de estas elecciones en [`architecture.md`](architecture.md).
> Convenciones: `snake_case`, todas las colecciones tienen `created_at` (y casi todas `updated_at`). Los `_id` son `ObjectId` salvo que se indique lo contrario. Nada se borra físicamente por defecto (soft delete vía campo `estado`/`activo`) — únicas excepciones: `verification_codes` y `attendance_redeem_attempts`, que usan TTL index por ser datos transitorios de seguridad.
>
> **Este documento refleja el modelo tal como quedó implementado en `backend/app/models/`** (verificado archivo por archivo), no solo la especificación original. Toda divergencia encontrada entre el plan y el código real está documentada explícitamente en la sección 15 ("Notas de implementación"), en vez de silenciarse.

---

## 1. Diagrama entidad-relación (lógico)

```mermaid
erDiagram
    INSTITUTIONS ||--o{ USERS : "emplea/matricula (institucion_id)"
    INSTITUTIONS ||--o{ EVENTS : "organiza"
    USERS ||--o{ REGISTRATIONS : "se inscribe"
    EVENTS ||--o{ REGISTRATIONS : "recibe"
    EVENTS ||--o{ ATTENDANCE_CODES : "activa"
    EVENTS ||--o{ ATTENDANCE_REDEEM_ATTEMPTS : "rate-limit de canje"
    USERS ||--o{ ATTENDANCE_REDEEM_ATTEMPTS : "intenta canjear"
    REGISTRATIONS ||--o| REVIEWS : "habilita"
    REGISTRATIONS ||--o| PAYMENTS_SIMULATED : "genera (si pagado)"
    USERS ||--o{ REVIEWS : "escribe"
    USERS ||--o{ NOTIFICATIONS : "recibe"
    USERS ||--o{ VERIFICATION_CODES : "solicita"
    USERS ||--o| DOCUMENT_VERIFICATIONS : "presenta"
    EVENTS ||--o{ REVIEWS : "recibe"
    USERS ||--o{ ABUSE_REPORTS : "reporta / es reportado"
```

Nota: en MongoDB estas "relaciones" son referencias por `ObjectId` (no FKs reales); se listan explícitamente en cada colección qué campo referencia a qué. `ABUSE_REPORTS.entidad_id` es **polimórfico** (puede apuntar a `events`, `reviews`, `users` o `institutions` según `tipo_entidad_reportada`) y no se puede expresar como una única relación tipada en este diagrama — ver sección 12.
> **`invalidated_tokens`** (sección 8.1) no aparece en este diagrama: no tiene ninguna relación con otra colección (ni siquiera guarda `usuario_id`), es puramente un registro de JWT `jti` invalidados — ver esa sección para el porqué.

---

## 2. Colección: `users`

Usuarios finales **y** también Admin/Staff de institución (diferenciados por `rol` + `institucion_id`). Se unifica en una sola colección porque comparten autenticación, perfil y notificaciones.

```jsonc
{
  "_id": ObjectId,
  "nombres": "string",
  "apellidos": "string",
  "correo": "string (unique, lowercase)",
  "password_hash": "string",
  "tipo_usuario": "publico | universitario",
  "rol": "estudiante | docente | staff_institucion | admin_institucion | super_admin",
  "institucion_id": "ObjectId | null",           // null si tipo_usuario = publico
  "permisos": ["crear_eventos", "gestionar_asistencia", "ver_reportes", "gestionar_usuarios"], // solo relevante si rol = staff_institucion
  "correo_verificado": "bool",
  "documento_verificado": "pendiente | verificado | rechazado | no_aplica",
  "carrera": "string | null",
  "ciclo_o_semestre": "string | null",
  "foto_perfil_url": "string | null",
  "expo_push_token": "string | null",
  "estado_cuenta": "activo | suspendido | eliminado",
  "creado_por": "ObjectId | null",  // si fue registrado manualmente por una institución, referencia al user admin/staff que lo creó
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

**Índices:**
- `correo` (unique)
- `institucion_id`
- `rol`

**Relaciones:**
- `institucion_id` → `institutions._id`
- `creado_por` → `users._id`

---

## 3. Colección: `institutions`

```jsonc
{
  "_id": ObjectId,
  "nombre": "string",
  "tipo_institucion": "universidad | instituto | empresa | organizacion_estudiantil | otro",
  "identificador_legal": "string",       // RUC u otro
  "ciudad": "string",
  "pais": "string",
  "descripcion": "string | null",
  "logo_url": "string | null",
  "dominios_correo": ["urp.edu.pe", "alumno.urp.edu.pe"],  // lista de dominios institucionales válidos
  "admin_contacto_id": "ObjectId",        // referencia a users._id (rol=admin_institucion)
  "estado_aprobacion": "pendiente | aprobado | rechazado | suspendido",
  "motivo_rechazo": "string | null",
  "aprobado_por": "ObjectId | null",       // referencia a users._id (super_admin)
  "fecha_aprobacion": "datetime | null",
  "estado": "activo | eliminado",
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

**Índices:**
- `dominios_correo` (para lookup rápido al registrar usuarios)
- `estado_aprobacion`

**Relaciones:**
- `admin_contacto_id` → `users._id`
- `aprobado_por` → `users._id`

---

## 4. Colección: `events`

```jsonc
{
  "_id": ObjectId,
  "institucion_id": "ObjectId",
  "creado_por": "ObjectId",               // users._id (admin o staff)
  "titulo": "string",
  "descripcion": "string",
  "categoria": "conferencia | seminario | taller | hackathon | reunion_rama_estudiantil | evento_interuniversitario | otro",
  "tags": ["string"],
  "modalidad": "presencial | virtual | hibrido",
  "ubicacion": {
    "direccion": "string | null",
    "ciudad": "string | null",
    "coordenadas": { "lat": "float", "lng": "float" },   // null si es 100% virtual
    "campus_o_referencia": "string | null"
  },
  "link_virtual": "string | null",
  "fecha_hora_inicio": "datetime",
  "fecha_hora_fin": "datetime",
  "cupo_maximo": "int | null",             // null = sin límite
  "inscritos_actuales": "int",             // contador desnormalizado, se recalcula con transacciones/hooks
  "en_espera_actual": "int",
  "visibilidad": "publico | privado",
  "requiere_verificacion_documento": "bool", // si true, solo se puede inscribir con documento_verificado = verificado
  "es_pagado": "bool",
  "precio_simulado": "float | null",
  "moneda": "string | null",               // ej. PEN, USD
  "imagen_banner_url": "string | null",
  "formulario_asistencia_campos": [
    { "campo": "string", "tipo": "texto | numero | seleccion", "opciones": ["string"], "obligatorio": "bool" }
  ],
  "estado": "borrador | publicado | en_curso | finalizado | cancelado",
  "motivo_cancelacion": "string | null",
  "calificacion_promedio": "float",        // desnormalizado, recalculado al crear reseñas
  "total_resenas": "int",
  "ubicacion_geo": "GeoJSON Point | null",  // ⚠️ NO estaba en la spec original — ver nota abajo
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

> ⚠️ **Campo `ubicacion_geo` (derivado, no en la especificación original):** el índice `2dsphere` requiere GeoJSON válido (`{"type": "Point", "coordinates": [lng, lat]}`), y `ubicacion.coordenadas` tal como está especificado arriba es un objeto simple `{lat, lng}` — un `2dsphere` no se puede construir directamente sobre esa forma. `backend/app/services/event_service.py::_sync_ubicacion_geo` mantiene este campo sincronizado automáticamente a partir de `ubicacion.coordenadas` en cada create/update. El resto del código (y la API pública, `EventPublic`) solo conoce `ubicacion.coordenadas` — `ubicacion_geo` es un detalle interno de indexación.

**Índices:**
- `institucion_id`
- `visibilidad`
- `estado`
- `categoria`
- `fecha_hora_inicio` (para orden cronológico y agenda)
- geoespacial `2dsphere` sobre **`ubicacion_geo`** (no sobre `ubicacion.coordenadas` directamente — ver nota arriba)

**Relaciones:**
- `institucion_id` → `institutions._id`
- `creado_por` → `users._id`

---

## 5. Colección: `registrations` (inscripciones)

```jsonc
{
  "_id": ObjectId,
  "usuario_id": "ObjectId",
  "evento_id": "ObjectId",
  "estado_inscripcion": "confirmado | en_espera | cancelado",
  "estado_asistencia": "pendiente | asistio | no_asistio | cancelado",
  "metodo_validacion": "codigo | manual | null",
  "validado_por": "ObjectId | null",       // users._id del staff, si fue manual
  "fecha_checkin": "datetime | null",
  "respuestas_formulario": [
    { "campo": "string", "valor": "string" }
  ],
  "requiere_pago": "bool",
  "pago_id": "ObjectId | null",             // referencia a payments_simulated._id
  "fecha_registro": "datetime",
  "fecha_cancelacion": "datetime | null",
  "activa": "bool",                         // ⚠️ NO estaba en la spec original — ver nota abajo
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

> ⚠️ **Campo `activa` (derivado, no en la especificación original):** la intención de "un usuario solo puede tener una inscripción **activa** por evento" no se puede expresar con un índice único simple — eso bloquearía para siempre volver a inscribirse después de cancelar (Mongo rechazaría un segundo documento con el mismo par `(usuario_id, evento_id)`, sin importar su estado). La solución requiere un índice único **parcial**, pero `partialFilterExpression` de MongoDB solo soporta expresiones de **igualdad** (además de `$exists`/`$gt`/`$gte`/`$lt`/`$lte`/`$type`) — no `$ne`/`$in`/`$or`. Por eso no se puede filtrar directamente por `estado_inscripcion != cancelado`; en cambio, `backend/app/services/registration_service.py` mantiene `activa=true` mientras `estado_inscripcion` sea `confirmado`/`en_espera`, y lo pone en `false` al cancelar.

**Índices:**
- compuesto único **parcial** `(usuario_id, evento_id)` con `partialFilterExpression: {"activa": true}` — no un unique simple (ver nota arriba)
- `evento_id` (para listar inscritos)
- `usuario_id` (para calendario personal)
- `estado_asistencia`

**Relaciones:**
- `usuario_id` → `users._id`
- `evento_id` → `events._id`
- `validado_por` → `users._id`
- `pago_id` → `payments_simulated._id`

---

## 6. Colección: `attendance_codes`

```jsonc
{
  "_id": ObjectId,
  "evento_id": "ObjectId",
  "codigo": "string",                      // ej. 6 caracteres alfanuméricos
  "activado_por": "ObjectId",              // users._id (staff/admin)
  "fecha_hora_inicio_validez": "datetime",
  "fecha_hora_fin_validez": "datetime",
  "activo": "bool",
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

**Índices:**
- `evento_id`
- `activo`
- TTL opcional sobre `fecha_hora_fin_validez` para limpieza automática (no obligatorio, se puede manejar por estado)

**Relaciones:**
- `evento_id` → `events._id`
- `activado_por` → `users._id`

**Regla:** al generar un nuevo código para el mismo evento, el anterior se marca `activo = false` (no se borra, queda como histórico/auditoría).

**Implementado tal cual:** el índice TTL se dejó como "opcional" en la especificación y efectivamente no se implementó — la expiración se maneja de forma perezosa (`activo` se pone en `false` la primera vez que algo consulta el código después de vencida su ventana), no por un TTL de Mongo.

### 6.1 Colección auxiliar: `attendance_redeem_attempts` (⚠️ no está en la especificación original)

Colección puramente de implementación para mitigar fuerza bruta en el canje de código (`POST /registrations/{id}/check-in-code`) — decisión tomada durante el desarrollo, no especificada en ningún documento original.

```jsonc
{
  "_id": ObjectId,
  "usuario_id": "ObjectId",
  "evento_id": "ObjectId",
  "expira_en": "datetime",   // ahora + 60 segundos, al insertar
  "created_at": "datetime"
}
```

Se inserta **un documento por intento fallido** (los aciertos no cuentan). `attendance_service._ensure_not_rate_limited` rechaza un nuevo intento de canje si hay 5 o más documentos para el mismo `(usuario_id, evento_id)` en este momento.

**Índices:**
- `usuario_id`
- TTL sobre `expira_en` (`expireAfterSeconds=0`) — Mongo borra el documento automáticamente al pasar la ventana de rate limit; es el único borrado físico permitido junto con `verification_codes`, por ser dato transitorio de seguridad.

**Relaciones:**
- `usuario_id` → `users._id`
- `evento_id` → `events._id`

---

## 7. Colección: `reviews`

```jsonc
{
  "_id": ObjectId,
  "usuario_id": "ObjectId",
  "evento_id": "ObjectId",
  "registration_id": "ObjectId",           // valida que exista asistencia confirmada
  "calificacion": "int (1-5)",
  "comentario": "string | null",
  "estado": "activo | oculto_por_moderacion | eliminado",
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

**Índices:**
- compuesto único `(usuario_id, evento_id)`
- `evento_id`

**Relaciones:**
- `usuario_id` → `users._id`
- `evento_id` → `events._id`
- `registration_id` → `registrations._id`

---

## 8. Colección: `verification_codes` (OTP)

Usado tanto para verificación de correo institucional como recuperación de contraseña.

```jsonc
{
  "_id": ObjectId,
  "usuario_id": "ObjectId | null",         // null si aún no existe el user (ej. verificación durante registro)
  "correo": "string",
  "codigo": "string",                      // 6 dígitos
  "tipo": "verificacion_correo | recuperacion_password",
  "expira_en": "datetime",
  "usado": "bool",
  "intentos": "int",
  "created_at": "datetime"
}
```

**Índices:**
- `correo`
- TTL index sobre `expira_en` (borrado automático de códigos vencidos — este es el único caso donde sí se permite borrado físico, por ser dato transitorio de seguridad)

### 8.1 Colección auxiliar: `invalidated_tokens` (⚠️ no está en la especificación original)

Mecanismo de logout para JWT stateless: cada `refresh_token` lleva un `jti` (UUID) único; al hacer `POST /auth/logout` se guarda ese `jti` acá, y `POST /auth/refresh` lo rechaza si aparece en esta colección. No es una entidad de negocio, es un detalle de implementación de la estrategia de autenticación — ver [`architecture.md`](architecture.md) para la justificación de JWT vs. sesiones.

```jsonc
{
  "_id": ObjectId,
  "jti": "string",          // UUID del refresh token invalidado
  "expira_en": "datetime",  // igual a la expiración original del refresh token
  "created_at": "datetime"
}
```

**Índices:**
- `jti`
- TTL sobre `expira_en` (`expireAfterSeconds=0`) — Mongo limpia el registro solo cuando el token ya habría expirado de todos modos, así no crece sin límite.

**Sin relaciones:** no guarda `usuario_id` — el `jti` por sí solo es suficiente para la verificación, no hace falta saber de quién es.

---

## 9. Colección: `document_verifications`

Guarda el histórico de intentos de verificación de identidad (auditoría + posible revisión manual).

```jsonc
{
  "_id": ObjectId,
  "usuario_id": "ObjectId",
  "tipo_documento": "carnet_universitario | dni",
  "imagen_url": "string",                  // imagen subida (almacenamiento local en esta fase, ver architecture.md)
  "texto_extraido_ocr": "string | null",
  "nombre_detectado": "string | null",
  "porcentaje_similitud": "float | null",  // resultado del fuzzy match contra nombres registrados
  "resultado": "aprobado_automatico | rechazado_automatico | pendiente_revision | aprobado_manual | rechazado_manual",
  "revisado_por": "ObjectId | null",       // users._id (admin_institucion), si fue revisión manual
  "comentario_revision": "string | null",
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

**Índices:**
- `usuario_id`
- `resultado`

**Relaciones:**
- `usuario_id` → `users._id`
- `revisado_por` → `users._id`

---

## 10. Colección: `notifications`

```jsonc
{
  "_id": ObjectId,
  "usuario_id": "ObjectId",
  "tipo": "recordatorio_evento | cambio_evento | cancelacion_evento | codigo_habilitado | resultado_verificacion | promocion_lista_espera | resena_disponible | otro",
  "titulo": "string",
  "mensaje": "string",
  "referencia_tipo": "evento | institucion | null",
  "referencia_id": "ObjectId | null",
  "leido": "bool",
  "enviado_push": "bool",
  "created_at": "datetime"
}
```

**Índices:**
- `usuario_id`
- `leido`

**Relaciones:**
- `usuario_id` → `users._id`
- `referencia_id` → `events._id` o `institutions._id` según `referencia_tipo`

---

## 11. Colección: `payments_simulated`

```jsonc
{
  "_id": ObjectId,
  "registration_id": "ObjectId",
  "usuario_id": "ObjectId",
  "evento_id": "ObjectId",
  "monto": "float",
  "moneda": "string",
  "estado": "pagado_simulado | fallido_simulado",
  "metodo_simulado": "tarjeta_simulada | billetera_simulada",
  "created_at": "datetime"
}
```

**Relaciones:**
- `registration_id` → `registrations._id`
- `usuario_id` → `users._id`
- `evento_id` → `events._id`

> ⚠️ Esta colección existe únicamente para simular el flujo de pago. Al integrar una pasarela real en el futuro, se reemplaza la lógica interna manteniendo el mismo contrato de campos (`monto`, `moneda`, `estado`) para minimizar cambios en el resto del sistema.

---

## 12. Colección: `abuse_reports` (moderación — soporta CU-43)

```jsonc
{
  "_id": ObjectId,
  "reportado_por": "ObjectId",
  "tipo_entidad_reportada": "evento | resena | usuario | institucion",
  "entidad_id": "ObjectId",
  "motivo": "string",
  "estado": "pendiente | revisado_valido | revisado_invalido",
  "revisado_por": "ObjectId | null",
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

**Relaciones:**
- `reportado_por` → `users._id`
- `revisado_por` → `users._id` (super_admin)

---

## 13. Enums centralizados (para mantener consistencia backend/frontend)

```
tipo_usuario:          publico | universitario
rol:                   estudiante | docente | staff_institucion | admin_institucion | super_admin
documento_verificado:  pendiente | verificado | rechazado | no_aplica
estado_cuenta:         activo | suspendido | eliminado

tipo_institucion:      universidad | instituto | empresa | organizacion_estudiantil | otro
estado_aprobacion:     pendiente | aprobado | rechazado | suspendido

categoria_evento:      conferencia | seminario | taller | hackathon | reunion_rama_estudiantil | evento_interuniversitario | otro
modalidad:             presencial | virtual | hibrido
visibilidad:           publico | privado
estado_evento:         borrador | publicado | en_curso | finalizado | cancelado

estado_inscripcion:    confirmado | en_espera | cancelado
estado_asistencia:     pendiente | asistio | no_asistio | cancelado
metodo_validacion:     codigo | manual

tipo_notificacion:     recordatorio_evento | cambio_evento | cancelacion_evento | codigo_habilitado |
                       resultado_verificacion | promocion_lista_espera | resena_disponible | otro
referencia_tipo:       evento | institucion                              # ⚠️ implementación, ver sección 15
tipo_entidad_reportada: evento | resena | usuario | institucion          # ⚠️ implementación, ver sección 15
estado_abuse_report:   pendiente | revisado_valido | revisado_invalido   # ⚠️ implementación, ver sección 15
```

---

## 14. Consideraciones técnicas de modelado

1. **Contadores desnormalizados** (`inscritos_actuales`, `en_espera_actual`, `calificacion_promedio`, `total_resenas`) se actualizan de forma atómica (`$inc`, transacciones cortas) en vez de recalcularse con `COUNT` en cada lectura, por rendimiento en mobile.
2. **Transacciones de MongoDB** (multi-document ACID) se usan puntualmente en operaciones críticas: inscripción con verificación de cupo (evitar overbooking por condición de carrera), promoción automática desde lista de espera al cancelar alguien, y recalculo de `calificacion_promedio` al crear una reseña.
3. **Imágenes** (documentos de identidad, logos, banners de eventos) no se guardan en MongoDB; se suben a almacenamiento de objetos y solo se guarda la URL/key — ver [`architecture.md`](architecture.md) para el estado real de este almacenamiento (local en esta fase, no S3/Cloudinary todavía).
4. **Soft delete:** todas las colecciones "de negocio" (`users`, `registrations`, `reviews`) usan campo `estado`/`activo` en vez de borrar documentos. **Excepción real encontrada:** `institutions` define el campo `estado: activo|eliminado` pero ningún service lo pone en `eliminado` — ver sección 15.
5. **Auditoría mínima:** cualquier acción sensible (marcar asistencia manual, aprobar institución, revisar documento) guarda quién la ejecutó (`*_por` fields) y cuándo.
6. **Zona horaria:** todas las fechas se guardan en UTC (`backend/app/core/time.py::utcnow`); la conversión a hora local de la institución/usuario se hace en el cliente.

---

## 15. Notas de implementación — discrepancias encontradas vs. el código real

Esta sección documenta explícitamente cada punto donde el modelo de datos implementado (`backend/app/models/`) se desvió de lo especificado más arriba, en vez de dejarlo implícito.

1. **Colecciones auxiliares no documentadas originalmente**, todas de implementación (rate limiting / JWT), no de negocio: `attendance_redeem_attempts` (sección 6.1) e `invalidated_tokens` (sección 8.1).
2. **Campos derivados agregados durante la implementación**, ambos documentados in-línea en el código con un comentario explicando el porqué: `events.ubicacion_geo` (sección 4) y `registrations.activa` (sección 5).
3. **Índice único de `registrations` es parcial, no simple** (sección 5) — MongoDB no permite expresar "activa" con los operadores que haría falta (`$ne`) dentro de `partialFilterExpression`.
4. **`INSTITUTION_DOMAINS` no existe como colección separada.** El diagrama ER original de este documento la mencionaba como una entidad relacionada (`INSTITUTIONS ||--o{ INSTITUTION_DOMAINS`), pero la sección 3 nunca definió esa colección — en el código, `dominios_correo` siempre fue un array embebido dentro de `institutions`. Se corrigió el diagrama de la sección 1 para no referenciar una entidad inexistente.
5. **`institutions.estado` (soft-delete) nunca se usa.** El campo existe en el modelo (`EstadoActivo.ACTIVO` por defecto) pero ningún endpoint/service lo cambia a `eliminado` — la única acción de baja implementada es `suspend()`, que en realidad modifica `estado_aprobacion` (no `estado`). "Eliminar institución" de [`product/product.md`](../product/product.md) CU-33 no está implementado.
6. **Enums de implementación no centralizados originalmente en la sección 13** (`ReferenciaTipo`, `TipoEntidadReportada`, `EstadoAbuseReport`) — existían como valores de string inline en las secciones 10 y 12, ahora agregados también como líneas propias en la sección 13 para que quede un solo lugar de referencia.
7. **`notifications.tipo` tiene dos valores nunca emitidos:** `recordatorio_evento` y `resena_disponible` están en el enum pero ningún service los dispara (no hay scheduler/cron en el proyecto) — ver [`product/business-rules.md`](../product/business-rules.md) regla #11.