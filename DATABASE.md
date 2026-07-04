# DATABASE.md — UniEventos

> Motor: **MongoDB**. Acceso desde FastAPI vía **Motor** (driver async) + **Beanie** (ODM sobre Pydantic) — ver justificación en `claude.md`.
> Convenciones: `snake_case`, todas las colecciones tienen `created_at`, `updated_at`. Los `_id` son `ObjectId` salvo que se indique lo contrario. Nada se borra físicamente (soft delete vía campo `estado`/`activo`).

---

## 1. Diagrama entidad-relación (lógico)

```mermaid
erDiagram
    INSTITUTIONS ||--o{ USERS : "emplea/matricula (institucion_id)"
    INSTITUTIONS ||--o{ EVENTS : "organiza"
    INSTITUTIONS ||--o{ INSTITUTION_DOMAINS : "configura"
    USERS ||--o{ REGISTRATIONS : "se inscribe"
    EVENTS ||--o{ REGISTRATIONS : "recibe"
    EVENTS ||--o{ ATTENDANCE_CODES : "activa"
    REGISTRATIONS ||--o| REVIEWS : "habilita"
    REGISTRATIONS ||--o| PAYMENTS_SIMULATED : "genera (si pagado)"
    USERS ||--o{ REVIEWS : "escribe"
    USERS ||--o{ NOTIFICATIONS : "recibe"
    USERS ||--o{ VERIFICATION_CODES : "solicita"
    USERS ||--o| DOCUMENT_VERIFICATIONS : "presenta"
    EVENTS ||--o{ REVIEWS : "recibe"
```

Nota: en MongoDB estas "relaciones" son referencias por `ObjectId` (no FKs reales); se listan explícitamente en cada colección qué campo referencia a qué.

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
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

**Índices:**
- `institucion_id`
- `visibilidad`
- `estado`
- `categoria`
- geoespacial `2dsphere` sobre `ubicacion.coordenadas` (para búsquedas por mapa/cercanía)
- `fecha_hora_inicio` (para orden cronológico y agenda)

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
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

**Índices:**
- compuesto único `(usuario_id, evento_id)` — un usuario solo puede tener una inscripción activa por evento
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

---

## 9. Colección: `document_verifications`

Guarda el histórico de intentos de verificación de identidad (auditoría + posible revisión manual).

```jsonc
{
  "_id": ObjectId,
  "usuario_id": "ObjectId",
  "tipo_documento": "carnet_universitario | dni",
  "imagen_url": "string",                  // imagen subida (almacenamiento externo, ver claude.md)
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
```

---

## 14. Consideraciones técnicas de modelado

1. **Contadores desnormalizados** (`inscritos_actuales`, `en_espera_actual`, `calificacion_promedio`, `total_resenas`) se actualizan de forma atómica (`$inc`, transacciones cortas) en vez de recalcularse con `COUNT` en cada lectura, por rendimiento en mobile.
2. **Transacciones de MongoDB** (multi-document ACID) se usan puntualmente en operaciones críticas: inscripción con verificación de cupo (evitar overbooking por condición de carrera), y promoción automática desde lista de espera al cancelar alguien.
3. **Imágenes** (documentos de identidad, logos, banners de eventos) no se guardan en MongoDB; se sube a almacenamiento de objetos (ver `claude.md`) y solo se guarda la URL/key.
4. **Soft delete:** todas las colecciones "de negocio" (`users`, `institutions`, `events`, `registrations`, `reviews`) usan campo `estado`/`activo` en vez de borrar documentos, para preservar integridad referencial e historial.
5. **Auditoría mínima:** cualquier acción sensible (marcar asistencia manual, aprobar institución, revisar documento) guarda quién la ejecutó (`*_por` fields) y cuándo.
6. **Zona horaria:** todas las fechas se guardan en UTC; la conversión a hora local de la institución/usuario se hace en el cliente.