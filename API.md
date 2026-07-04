# API.md — UniEventos

> Especificación funcional de endpoints REST (FastAPI). No incluye implementación, solo contrato: método, ruta, quién puede llamarlo, y propósito. Los DTOs exactos (Pydantic schemas) se derivan de `database.md` y se definen durante el desarrollo.
> Prefijo base sugerido: `/api/v1`
> Autenticación: `Authorization: Bearer <access_token>` (JWT) salvo endpoints marcados como públicos.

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

## 4. Eventos (`/events`)

| Método | Ruta | Rol requerido | Descripción |
|---|---|---|---|
| GET | `/events` | Autenticado | Lista/búsqueda de eventos visibles para el usuario (público + privados de su institución), con filtros: categoría, ciudad, fecha, modalidad, pagado/gratis, texto libre. |
| GET | `/events/map` | Autenticado | Variante optimizada para mapa: retorna solo campos de geolocalización + resumen, filtrable por bounding box/ciudad. |
| GET | `/events/{id}` | Autenticado | Detalle completo de un evento. |
| POST | `/events` | admin_institucion, staff_institucion (permiso `crear_eventos`) | Crear evento (`borrador` por defecto). |
| PATCH | `/events/{id}` | admin_institucion, staff_institucion (permiso `crear_eventos`) | Editar evento. Si cambia fecha/lugar y ya está publicado, dispara notificación a inscritos. |
| PATCH | `/events/{id}/publish` | admin_institucion, staff_institucion | Cambia estado a `publicado`. |
| PATCH | `/events/{id}/cancel` | admin_institucion, staff_institucion | Cancela evento, libera inscripciones, notifica. |
| POST | `/events/{id}/duplicate` | admin_institucion, staff_institucion | Crea copia en `borrador`. |
| GET | `/events/mine/agenda` | admin_institucion, staff_institucion | Agenda institucional (todos los eventos propios, filtrables por estado). |
| GET | `/events/{id}/attendees` | admin_institucion, staff_institucion (permiso `gestionar_asistencia`) | Lista de inscritos con filtros por estado (confirmado/en_espera/asistio/no_asistio). |
| GET | `/events/{id}/report` | admin_institucion, staff_institucion (permiso `ver_reportes`) | Métricas del evento (show-up rate, calificación promedio, inscripciones en el tiempo). |

## 5. Inscripciones (`/registrations`)

| Método | Ruta | Rol requerido | Descripción |
|---|---|---|---|
| POST | `/events/{id}/register` | Autenticado | Inscribirse a un evento (o unirse a lista de espera si no hay cupo). Si `es_pagado=true`, retorna referencia para pasar por checkout simulado antes de confirmar. |
| POST | `/registrations/{id}/simulate-payment` | Autenticado (dueño de la inscripción) | Ejecuta el checkout simulado y confirma la inscripción. |
| DELETE | `/registrations/{id}` | Autenticado (dueño) | Cancela inscripción propia. |
| GET | `/registrations/me` | Autenticado | Lista de inscripciones propias (para calendario personal / historial). |
| POST | `/registrations/{id}/check-in-code` | Autenticado (dueño) | Envía el código de asistencia ingresado; valida ventana de tiempo y marca `asistio`. |
| PATCH | `/registrations/{id}/mark-attendance` | admin_institucion, staff_institucion (permiso `gestionar_asistencia`) | Marca asistencia manualmente (`asistio`/`no_asistio`). |

## 6. Código de asistencia (`/events/{id}/attendance-code`)

| Método | Ruta | Rol requerido | Descripción |
|---|---|---|---|
| POST | `/events/{id}/attendance-code/activate` | admin_institucion, staff_institucion (permiso `gestionar_asistencia`) | Genera y activa código con ventana de validez. Invalida el anterior si existía. |
| PATCH | `/events/{id}/attendance-code/deactivate` | admin_institucion, staff_institucion | Desactiva el código vigente manualmente antes de que expire. |
| GET | `/events/{id}/attendance-code/current` | admin_institucion, staff_institucion | Consulta el código activo actual (para mostrarlo/proyectarlo). |

## 7. Reseñas (`/reviews`)

| Método | Ruta | Rol requerido | Descripción |
|---|---|---|---|
| POST | `/events/{id}/reviews` | Autenticado (con `estado_asistencia=asistio` en ese evento) | Crear reseña. |
| PATCH | `/reviews/{id}` | Autenticado (dueño, dentro de ventana editable) | Editar reseña propia. |
| GET | `/events/{id}/reviews` | Autenticado | Lista paginada de reseñas de un evento. |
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
| PATCH | `/abuse-reports/{id}/resolve` | super_admin | Marca como revisado (válido/inválido) y aplica acción si corresponde. |

## 11. Plataforma / métricas (`/platform`)

| Método | Ruta | Rol requerido | Descripción |
|---|---|---|---|
| GET | `/platform/metrics` | super_admin | Métricas globales (instituciones activas, eventos totales, usuarios activos, etc). |

---

## Notas transversales

- **Paginación:** todos los `GET` de listas usan `?page=&page_size=` (o cursor-based si se prefiere para `events`/`notifications` por volumen).a
- **Errores:** formato estándar `{ "detail": "mensaje", "code": "ERROR_CODE" }`.
- **Permisos de staff:** los endpoints de institución validan no solo el rol (`admin_institucion`/`staff_institucion`) sino también el arreglo `permisos` del usuario cuando aplica (`crear_eventos`, `gestionar_asistencia`, `ver_reportes`, `gestionar_usuarios`).
- **Rate limiting sugerido:** `/auth/*` y `/registrations/{id}/check-in-code` (para evitar fuerza bruta del código de asistencia).