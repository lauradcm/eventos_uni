# Roadmap — Plan de fases

> [← Volver al índice de documentación](README.md)

> Orden sugerido para ir pidiéndole a Claude Code que construya el proyecto. Cada fase asume que las anteriores ya están hechas y probadas.
>
> **Estado real (actualizado a Fase 12):** las Fases 0-12 están **completadas**. Cada sección abajo indica qué se implementó exactamente y qué quedó como limitación conocida — ver también las "Discrepancias encontradas" en [`api/api.md`](api/api.md) y las "Notas de implementación" en [`architecture/database.md`](architecture/database.md).

## Fase 0 — Setup del proyecto ✅
- Estructura de carpetas backend (`/backend`) y frontend (`/mobile`) según [`CLAUDE.md`](../CLAUDE.md).
- Conexión a MongoDB con Beanie, healthcheck endpoint (`GET /health`).
- Proyecto Expo inicial corriendo con navegación básica (splash + login placeholder).
- Configuración de variables de entorno (`.env.example` en ambos).
- **Nota real:** el scaffold inicial se generó en Expo SDK 51 y se migró a **SDK 54** durante el desarrollo (ver gotchas en `CLAUDE.md`).

## Fase 1 — Autenticación y cuentas ✅
- Modelos: `users`, `verification_codes` (`backend/app/models/user.py`, `verification_code.py`).
- Endpoints de `/auth/*` completos (registro, OTP, login, refresh, logout, recuperar contraseña).
- Lógica de clasificación automática por dominio de correo (`backend/app/services/auth_service.py`).
- Pantallas: registro, verificación OTP, login, recuperar contraseña.
- `EmailService` implementado como **mock** (`backend/app/services/email_service.py`) — imprime el OTP en logs (`# MOCK EMAIL:`), interfaz lista para un proveedor real.
- **Limitación conocida:** el token de sesión en mobile vive solo en memoria (`store/authStore.ts`) — no hay `expo-secure-store` instalado (restricción de no agregar dependencias nuevas), así que la sesión no persiste entre reinicios de la app.

## Fase 2 — Instituciones ✅
- Modelo `institutions` (`backend/app/models/institution.py`).
- Endpoints de `/institutions/*` (registro, aprobación por super_admin, configuración, staff).
- Rol `super_admin` y flujo de aprobación.
- Pantallas: registro de institución, pantalla "pendiente de aprobación", panel super_admin de aprobaciones, gestión de staff.
- **Limitación conocida:** no existe un endpoint de "eliminar institución" (soft-delete) mencionado en CU-33 de `product.md` — solo `suspender` (`estado_aprobacion=suspendido`) está implementado.

## Fase 3 — Verificación de documento ✅
- Modelo `document_verifications` (`backend/app/models/document_verification.py`).
- Endpoint de subida de imagen + `DocumentVerificationService`.
- Cola de revisión manual para `admin_institucion`.
- Pantallas: captura de documento con cámara, estado de verificación, cola de revisión (institución).
- **Estado real del mock:** `OCR_MODE=mock` sigue siendo el modo por defecto y el único verificado en producción. `TesseractDocumentVerificationService` (OCR real con `pytesseract`) está **implementado en código** (`backend/app/services/document_verification_service.py`) pero nunca se activó ni probó con `OCR_MODE=tesseract` — cambiar la variable de entorno debería bastar, pero no está validado.

## Fase 4 — Eventos (CRUD + descubrimiento) ✅
- Modelo `events` (`backend/app/models/event.py`), incluyendo el campo derivado `ubicacion_geo` (GeoJSON) necesario para el índice `2dsphere` — no documentado originalmente en `database.md`, ver Notas de implementación ahí.
- Endpoints CRUD, publicar, cancelar, duplicar, agenda institucional.
- Endpoints de listado/búsqueda/mapa para usuarios.
- Pantallas: crear/editar evento (wizard 3 pasos), agenda institucional, home/feed, mapa, detalle de evento.
- **Limitación conocida:** el "feed de eventos recomendados" de `product.md` sección 5 es en la práctica una lista filtrable/cronológica — no hay ningún algoritmo de recomendación por universidad/intereses.

## Fase 5 — Inscripciones y cupos ✅
- Modelo `registrations` (`backend/app/models/registration.py`), con índice único **parcial** (`activa=true`) en vez del compuesto simple documentado originalmente — ver Notas de implementación en `database.md`.
- Lógica de cupo máximo + lista de espera + promoción automática, con **transacciones multi-documento de MongoDB** (`session.with_transaction`) para evitar overbooking bajo concurrencia real — probado con `asyncio.gather` sobre 8 registros simultáneos a un evento de cupo=1.
- Endpoints de inscripción/cancelación/calendario personal.
- Pantallas: botón inscribirse (con todos los estados de feedback), calendario personal agrupado por fecha, historial.

## Fase 6 — Pagos simulados ✅
- Modelo `payments_simulated` (`backend/app/models/payment_simulated.py`), marcado `# MOCK:` en el código — nunca se integró ninguna pasarela real, tal como pedía el alcance.
- Endpoint de checkout simulado integrado al flujo de inscripción cuando `es_pagado=true`.
- Pantalla de checkout simulado con aviso explícito "Pago simulado — modo demo".

## Fase 7 — Asistencia ✅
- Modelo `attendance_codes` (`backend/app/models/attendance_code.py`), más una colección auxiliar `attendance_redeem_attempts` (no documentada originalmente) para rate limiting del canje.
- Endpoints de activar/desactivar/consultar código, canje de código por el usuario, marcado manual por staff.
- Pantallas: panel de activación de código (institución, con temporizador), ingreso de código (usuario), vista de asistentes con tabs.

## Fase 8 — Reseñas ✅
- Modelo `reviews` (`backend/app/models/review.py`).
- Endpoints CRUD de reseñas con validación de asistencia previa.
- Recalculo de `calificacion_promedio`/`total_resenas` en `events` (agregación Mongo `$avg`/`$sum`, exacta, dentro de la misma transacción del insert/update).
- Pantallas: formulario de reseña, listado de reseñas en detalle de evento.
- **Limitación conocida:** `product.md` sección 8.4 menciona recalcular el promedio "del evento y de la institución" — solo se implementó el promedio por evento; `institutions` no tiene ningún campo de rating agregado.

## Fase 9 — Notificaciones ✅
- Modelo `notifications` (`backend/app/models/notification.py`).
- Integración Expo Push (`expo_push_token` en `users`) vía `notification_service.create_and_send` — best-effort, nunca falla el flujo principal si no hay token o `EXPO_ACCESS_TOKEN`.
- Disparo conectado en 4 de los 5 eventos de la regla #11 de `product.md`: cambio/cancelación de evento, código habilitado, resultado de verificación, promoción desde lista de espera.
- Pantalla: centro de notificaciones in-app, con punto de no leídas en la nav.
- **Limitación conocida:** el "recordatorio configurable antes del evento (1 día / 1 hora)" de la regla #11 **no está implementado** — requeriría un scheduler/cron que este proyecto no tiene. `TipoNotificacion.RECORDATORIO_EVENTO` y `RESENA_DISPONIBLE` existen en el enum pero ningún servicio los dispara todavía.

## Fase 10 — Compartir ✅
- Deep linking de eventos (`expo-linking`, esquema `unieventos://event/{id}`).
- Botón compartir circular sobre el Hero del detalle de evento, con `Share` nativo de React Native.

## Fase 11 — Reportes y moderación ✅
- Endpoint de reportes **por evento** (`GET /events/{id}/report`) — `product.md` CU-31 también menciona un reporte "de institución" que **no tiene endpoint propio**; el frontend lo arma agregando del lado del cliente los reportes de cada evento de la agenda.
- Modelo `abuse_reports` + endpoints de moderación para super_admin, con acción real al resolver: oculta la reseña (`oculto_por_moderacion`) o suspende usuario/institución, reutilizando los services ya existentes de Fase 2.
- `GET /platform/metrics` con conteos reales sobre instituciones/eventos/usuarios/inscripciones.
- Pantallas: reportes de institución (barras de show-up rate), métricas globales (super_admin), gestión de reportes de abuso, botón "Reportar" en evento/reseña/usuario.

## Fase 12 — Pulido ✅
- Manejo de errores consistente end-to-end: se agregó un handler global para `RequestValidationError` (422 de Pydantic) que faltaba, homogeneizando el formato `{"detail", "code"}` en el 100% de las respuestas de error.
- Test de integración end-to-end completo (registro → OTP → verificación de documento → inscripción con concurrencia real → código de asistencia → reseña → notificación), corrido 3 veces sin fallos.
- Auditoría de las 12 reglas de negocio — ver [`product/business-rules.md`](product/business-rules.md).
- Nav inferior flotante (estudiante) y header + drawer lateral (institución) — quedaban pendientes al cierre de fases anteriores, se completaron acá.
- Documentación reorganizada en `/documentacion` con diagramas Mermaid (este mismo cambio).

---

### Cómo usar este roadmap con Claude Code

Al iniciar cada fase, un prompt efectivo sería algo como:

> "Vamos a implementar la Fase 4 (Eventos) del roadmap. Usa `product/product.md` sección 6 y 7, y `architecture/database.md` sección 4 como referencia exacta. Crea el modelo, los schemas y los endpoints de `api/api.md` sección 4. No implementes nada de inscripciones todavía (eso es Fase 5)."

Esto evita que el modelo mezcle fases o invente campos no documentados.
