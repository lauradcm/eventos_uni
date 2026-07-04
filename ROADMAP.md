# ROADMAP.md — Plan de fases

> Orden sugerido para ir pidiéndole a Claude Code que construya el proyecto. Cada fase asume que las anteriores ya están hechas y probadas. No es obligatorio seguirlo al pie de la letra, pero evita pedir cosas de fase 5 sin tener fase 1-2 funcionando.

## Fase 0 — Setup del proyecto
- Estructura de carpetas backend (`/backend`) y frontend (`/mobile`) según `CLAUDE.md`.
- Conexión a MongoDB con Beanie, healthcheck endpoint (`GET /health`).
- Proyecto Expo inicial corriendo con navegación básica (splash + login placeholder).
- Configuración de variables de entorno (`.env.example` en ambos).

## Fase 1 — Autenticación y cuentas
- Modelos: `users`, `verification_codes`.
- Endpoints de `/auth/*` (registro, OTP, login, refresh, recuperar contraseña).
- Lógica de clasificación automática por dominio de correo (requiere al menos poder crear una institución de prueba con dominio, aunque sea manualmente en Fase 2 o vía seed script).
- Pantallas: registro, verificación OTP, login, recuperar contraseña.
- `EmailService` con implementación real o mock claramente señalado.

## Fase 2 — Instituciones
- Modelo `institutions`.
- Endpoints de `/institutions/*` (registro, aprobación por super_admin, configuración, staff).
- Rol `super_admin` y flujo de aprobación.
- Pantallas: registro de institución, pantalla "pendiente de aprobación", panel super_admin de aprobaciones, gestión de staff.

## Fase 3 — Verificación de documento
- Modelo `document_verifications`.
- Endpoint de subida de imagen + `DocumentVerificationService` (mock primero, OCR real después).
- Cola de revisión manual para `admin_institucion`.
- Pantallas: captura de documento con cámara, estado de verificación, cola de revisión (institución).

## Fase 4 — Eventos (CRUD + descubrimiento)
- Modelo `events`.
- Endpoints CRUD, publicar, cancelar, duplicar, agenda institucional.
- Endpoints de listado/búsqueda/mapa para usuarios.
- Pantallas: crear/editar evento (wizard), agenda institucional, home/feed, mapa, detalle de evento.

## Fase 5 — Inscripciones y cupos
- Modelo `registrations`.
- Lógica de cupo máximo + lista de espera + promoción automática (con transacción).
- Endpoints de inscripción/cancelación/calendario personal.
- Pantallas: botón inscribirse, confirmación, calendario personal, historial.

## Fase 6 — Pagos simulados
- Modelo `payments_simulated`.
- Endpoint de checkout simulado integrado al flujo de inscripción cuando `es_pagado=true`.
- Pantalla de checkout simulado.

## Fase 7 — Asistencia
- Modelo `attendance_codes`.
- Endpoints de activar/desactivar/consultar código, canje de código por el usuario, marcado manual por staff.
- Pantallas: panel de activación de código (institución), ingreso de código (usuario), vista de asistentes con tabs.

## Fase 8 — Reseñas
- Modelo `reviews`.
- Endpoints CRUD de reseñas con validación de asistencia previa.
- Recalculo de `calificacion_promedio`/`total_resenas` en `events`.
- Pantallas: formulario de reseña, listado de reseñas en detalle de evento.

## Fase 9 — Notificaciones
- Modelo `notifications`.
- Integración Expo Push (`expo_push_token` en `users`).
- Disparo de notificaciones en eventos clave (cambio/cancelación de evento, código habilitado, resultado de verificación, promoción desde lista de espera).
- Pantalla: centro de notificaciones in-app.

## Fase 10 — Compartir
- Deep linking de eventos (`expo-linking`).
- Botón compartir con share nativo (WhatsApp/redes/copiar link).

## Fase 11 — Reportes y moderación
- Endpoints de reportes por evento/institución.
- Modelo `abuse_reports` + endpoints de moderación para super_admin.
- Pantallas: reportes con gráficos simples, panel de reportes de abuso.

## Fase 12 — Pulido
- Manejo de errores consistente end-to-end.
- Tests de regresión sobre los flujos críticos (registro, inscripción con cupo límite, código de asistencia, reseña).
- Preparar `design.md` (diseño visual) como paso siguiente, fuera de este roadmap.

---

### Cómo usar este roadmap con Claude Code

Al iniciar cada fase, un prompt efectivo sería algo como:

> "Vamos a implementar la Fase 4 (Eventos) del roadmap.md. Usa product.md sección 6 y 7, y database.md sección 4 como referencia exacta. Crea el modelo, los schemas y los endpoints de api.md sección 4. No implementes nada de inscripciones todavía (eso es Fase 5)."

Esto evita que el modelo mezcle fases o invente campos no documentados.