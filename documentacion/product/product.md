# Producto — UniEventos

> [← Volver al índice de documentación](../README.md)

> **UniEventos**. Este documento es la **fuente de verdad funcional**. [`architecture/database.md`](../architecture/database.md) traduce esto a modelo de datos, [`architecture/architecture.md`](../architecture/architecture.md) traduce esto a stack/arquitectura, [`api/api.md`](../api/api.md) traduce esto a endpoints. Las 12 reglas de negocio de la sección 7 viven en detalle en [`business-rules.md`](business-rules.md), con diagramas de flujo de la lógica real implementada.
>
> **Estado real:** las Fases 0-12 de [`../roadmap.md`](../roadmap.md) están implementadas. Esta versión del documento incluye notas "Estado real" allí donde el código implementado se desvió de lo planeado originalmente aquí.

---

## 1. Visión del producto

Aplicación móvil (iOS/Android) que centraliza la publicación, descubrimiento, inscripción y control de asistencia a eventos académicos y estudiantiles: conferencias, seminarios, talleres, hackathons, reuniones de ramas estudiantiles (IEEE, ACM, AIESEC, etc.) y eventos interuniversitarios.

Dos tipos de organizaciones consumen la plataforma:
- **Instituciones** (universidades, institutos, empresas u organizaciones estudiantiles reconocidas) que crean y administran eventos.
- **Usuarios** (estudiantes, docentes o público general) que descubren eventos, se inscriben, asisten y los califican.

El diferenciador clave frente a un simple "calendario de eventos" es el **control de identidad y asistencia**: una institución puede confiar en que quien aparece como "asistió" realmente asistió, y un estudiante puede confiar en que su historial de participación es verificable.

---

## 2. Actores y roles

| Rol | Tipo de cuenta | Descripción |
|---|---|---|
| **Usuario público** | Usuario final | Se registra con cualquier correo. Solo ve y se inscribe a eventos marcados como **públicos**. No requiere verificación de documento para eventos públicos gratuitos (puede requerirse si el evento lo exige). |
| **Usuario universitario (estudiante/docente)** | Usuario final | Se registra con su **correo institucional** (dominio validado por la institución) + verifica identidad con documento (carné o DNI). Ve eventos privados de su institución + eventos públicos de otras. |
| **Staff de institución (organizador)** | Cuenta institucional, sub-rol | Creado por el Admin de institución. Permisos configurables: crear/editar eventos, gestionar asistencia, ver reportes. No gestiona usuarios ni configuración de la institución. |
| **Admin de institución** | Cuenta institucional | Representante de la institución. Configura dominio de correo institucional, gestiona staff, crea/edita/cancela eventos, gestiona asistencia, registra usuarios manualmente, ve reportes globales de su institución. |
| **Super Admin de plataforma** | Cuenta interna (UniEventos) | Aprueba/rechaza solicitudes de registro de instituciones, modera reportes de abuso, tiene visibilidad global de métricas. No gestiona eventos de terceros. |

**Nota de diseño:** Staff y Admin de institución son ambos `usuarios` con `institucion_id` asignado y un campo de `rol` + `permisos`; no son colecciones separadas (ver [`architecture/database.md`](../architecture/database.md)).

---

## 3. Alcance

### 3.1 Incluido en el MVP
- Registro/login de usuarios (público y universitario) e instituciones.
- Verificación de correo institucional por dominio + OTP.
- Verificación de identidad por documento (OCR + comparación de nombre) — puede implementarse en fase 1 como flujo **simulado/mock** (ver sección 8.3) y en fase 2 con OCR real. **Estado real:** el mock (`OCR_MODE=mock`, fuzzy-match por texto) sigue siendo el modo activo por defecto; el OCR real con Tesseract está implementado en código pero nunca se activó (`OCR_MODE=tesseract` no se ha probado en la práctica).
- CRUD de eventos con todos los campos configurables.
- Mapa de eventos por ciudad/universidad.
- Inscripción a eventos, cupos, lista de espera.
- Registro de asistencia manual y automático (código temporal).
- Calendario personal de eventos inscritos.
- Reseñas y calificaciones post-evento.
- Compartir evento (deep link / share nativo a WhatsApp y redes).
- Notificaciones push (recordatorios, cambios de evento, apertura de código de asistencia).
- Panel de institución: agenda de eventos, vista de asistentes (registrados / asistieron / no asistieron), reportes básicos.
- Pagos: **simulados** (no hay pasarela real). Un evento "pagado" simplemente exige un paso de "checkout ficticio" antes de confirmar inscripción.
- Aprobación de instituciones por Super Admin antes de operar.

### 3.2 Explícitamente fuera de alcance (fase futura)
- Pasarela de pago real (Stripe/Culqi/Niubiz, etc.).
- Verificación biométrica avanzada (liveness detection).
- Panel web de administración (todo se maneja desde la misma app móvil con vistas condicionadas por rol).
- Chat/mensajería entre asistentes.
- Certificados PDF automáticos de participación (se puede dejar como placeholder de dato: `certificado_emitido: bool`).

---

## 4. Casos de uso

### 4.1 Usuario público / universitario

| ID | Caso de uso | Descripción |
|---|---|---|
| CU-01 | Registrarse | Ingresa nombre, apellidos, correo, contraseña. Si el dominio del correo coincide con el de una institución activa → flujo universitario; si no → flujo público. |
| CU-02 | Verificar correo institucional | Recibe código OTP de 6 dígitos por correo, válido por tiempo limitado, lo ingresa en la app. |
| CU-03 | Verificar identidad con documento | Escanea con la cámara su carné universitario o DNI. El sistema extrae texto (OCR), compara nombre/apellido extraído contra lo registrado (fuzzy match) y marca `documento_verificado`. Si no coincide, permite reintento o marca para revisión manual del Admin de institución. |
| CU-04 | Iniciar sesión / recuperar contraseña | Login estándar con JWT; recuperación vía OTP a correo. |
| CU-05 | Explorar eventos en mapa | Ve eventos geolocalizados, filtrables por ciudad, universidad, categoría, modalidad, fecha, gratis/pago. |
| CU-06 | Ver detalle de evento | Descripción, horario, ubicación/link, cupos disponibles, organizador, si es pagado (simulado) y su precio, reseñas previas de ediciones pasadas si aplica. |
| CU-07 | Inscribirse a un evento | Si hay cupo → se registra. Si el evento es pagado → pasa por checkout simulado antes de confirmar. Si no hay cupo → se ofrece lista de espera. |
| CU-08 | Cancelar inscripción | Libera el cupo; si había lista de espera, notifica al siguiente. |
| CU-09 | Ver calendario personal | Todos los eventos donde está inscrito, orden cronológico, con recordatorios configurables. |
| CU-10 | Registrar asistencia con código | Durante la ventana de tiempo habilitada por la institución, ingresa el código mostrado/dicho en el evento. Solo válido si el usuario ya estaba inscrito. |
| CU-11 | Ver historial de asistencia | Lista de eventos pasados con estado (asistió / no asistió) y opción de reseñar los que sí asistió. |
| CU-12 | Calificar y reseñar evento | Solo habilitado si `estado_asistencia = asistio`. Calificación 1-5 estrellas + comentario opcional. |
| CU-13 | Compartir evento | Genera enlace/deep link compartible vía share nativo (WhatsApp, redes, copiar link). |
| CU-14 | Editar perfil / configuración | Nombre, foto, contraseña, universidad/carrera, notificaciones, cerrar sesión, eliminar cuenta. |
| CU-15 | Ver notificaciones | Centro de notificaciones dentro de la app. |

### 4.2 Institución (Admin / Staff)

| ID | Caso de uso | Descripción |
|---|---|---|
| CU-20 | Registrar institución | Nombre, tipo, datos legales (RUC u equivalente), dominio(s) de correo institucional, ciudad, descripción, logo. Queda en estado `pendiente` hasta aprobación del Super Admin. |
| CU-21 | Configurar dominio de correo institucional | Uno o más dominios válidos (ej. `@urp.edu.pe`) usados para clasificar automáticamente a los usuarios que se registran con ese correo. |
| CU-22 | Gestionar staff | Admin de institución invita/crea cuentas de staff y define permisos (crear eventos, gestionar asistencia, ver reportes, gestionar usuarios). |
| CU-23 | Registrar usuarios manualmente | La institución puede dar de alta estudiantes/docentes directamente (por ejemplo, carga masiva o registro individual), sin esperar autoregistro. |
| CU-24 | Crear evento | Formulario completo (ver sección 6) incluyendo si es presencial/virtual/híbrido, cupo máximo, visibilidad, si es pagado (simulado), formulario de asistencia personalizado. |
| CU-25 | Editar / cancelar / duplicar evento | Modificar evento (con notificación a inscritos si cambia fecha/lugar), cancelarlo (notifica y libera a todos), duplicar para crear una edición nueva rápidamente. |
| CU-26 | Publicar evento | Pasar de `borrador` a `publicado` para que sea visible/inscribible. |
| CU-27 | Ver agenda institucional | Vista calendario/lista de todos los eventos creados por la institución, filtrables por estado. |
| CU-28 | Ver panel de un evento | Lista de inscritos, asistieron, no asistieron, en espera; exportable; búsqueda por nombre. |
| CU-29 | Habilitar código de asistencia | Genera un código (alfanumérico) y define ventana de validez (hora inicio/fin o duración en minutos desde activación). Se puede regenerar. |
| CU-30 | Marcar asistencia manual | El staff, desde la lista de inscritos, marca manualmente "asistió" / "no asistió" (para casos sin código, offline, o corrección). |
| CU-31 | Ver reportes de evento e institución | Tasa de asistencia (show-up rate), calificación promedio, evolución de inscripciones, eventos por categoría. |
| CU-32 | Revisar verificaciones de documento pendientes | Cuando el OCR no logra confirmar automáticamente, un usuario queda en cola de revisión manual para el Admin de institución. |
| CU-33 | Configuración de institución | Editar datos, logo, dominios de correo, dar de baja staff, eliminar institución (soft-delete). |

### 4.3 Super Admin de plataforma

| ID | Caso de uso | Descripción |
|---|---|---|
| CU-40 | Aprobar / rechazar institución | Revisa solicitudes nuevas de instituciones y sus datos legales antes de habilitarlas. |
| CU-41 | Suspender institución o usuario | En caso de abuso o reporte. |
| CU-42 | Ver métricas globales | Número de instituciones activas, eventos totales, usuarios activos, etc. |
| CU-43 | Gestionar reportes de abuso | Ej. reseñas ofensivas, eventos fraudulentos reportados por usuarios. |

> **Notas de estado real (casos de uso que se implementaron con alcance reducido):**
> - **CU-28** ("exportable; búsqueda por nombre"): la vista de asistentes implementó los tabs (Todos/Asistieron/No asistieron/En espera) pero **no** tiene exportación a CSV/PDF ni una caja de búsqueda por nombre.
> - **CU-31** ("reportes de evento **e institución**"): solo existe `GET /events/{id}/report` (por evento). El "reporte de institución" se arma en el frontend agregando los reportes de todos los eventos de la agenda — no hay un endpoint de backend dedicado.
> - **CU-33** ("eliminar institución (soft-delete)"): no implementado. Solo existe `suspender` institución (`estado_aprobacion=suspendido`).

---

## 5. Módulos funcionales

1. **Autenticación y Cuentas**
   - Registro/login (usuario y institución), JWT + refresh token, recuperación de contraseña, logout, eliminar cuenta.
2. **Verificación de Identidad**
   - Verificación de correo (dominio + OTP).
   - Verificación de documento (OCR + matching + cola de revisión manual).
3. **Gestión de Instituciones**
   - Alta, aprobación, configuración de dominios, gestión de staff y permisos.
4. **Gestión de Eventos**
   - CRUD, estados de ciclo de vida, formulario de asistencia personalizado, duplicado, categorías/tags.
5. **Descubrimiento**
   - Mapa geolocalizado, buscador, filtros. *Estado real:* el "feed recomendado" es una lista filtrable/cronológica (categoría, ciudad, modalidad, pagado/gratis, texto libre) — no hay un algoritmo de recomendación por universidad/intereses.
6. **Inscripciones**
   - Registro a evento, cupos, lista de espera, cancelación, checkout simulado para eventos pagados.
7. **Asistencia**
   - Código temporal, ingreso de código por el usuario, marcado manual por staff, estado final (asistió/no asistió/cancelado).
8. **Calendario personal**
   - Vista de eventos inscritos. *Estado real:* sin recordatorios automáticos (ver regla #11 en [`business-rules.md`](business-rules.md)).
9. **Reseñas y calificaciones**
   - Solo post-asistencia, agregación de rating promedio **por evento**. *Estado real:* no hay agregación a nivel de institución.
10. **Notificaciones**
    - Push (Expo) + centro de notificaciones in-app.
11. **Compartir**
    - Deep links + share nativo.
12. **Reportes / Analítica**
    - Por evento, por institución, y globales (Super Admin).
13. **Moderación de plataforma**
    - Aprobación de instituciones, suspensión de cuentas, gestión de reportes de abuso.
14. **Pagos simulados**
    - Registro de "orden" con estado `pagado_simulado`, sin integración real.

---

## 6. Vistas / Pantallas (funcional, sin diseño visual)

> Se listan las pantallas necesarias; el archivo de diseño visual (UI/UX) se hará aparte y no está incluido aquí.

### 6.1 Usuario (público/universitario)
- Splash / Onboarding
- Registro (elige tipo o se detecta automático por dominio de correo)
- Verificación de correo (OTP)
- Verificación de documento (cámara + resultado)
- Login / Recuperar contraseña
- Home: eventos destacados/recomendados
- Mapa de eventos
- Buscador y filtros
- Detalle de evento
- Checkout simulado (solo si es pagado)
- Confirmación de inscripción
- Mi calendario (eventos inscritos)
- Ingreso de código de asistencia
- Historial de eventos pasados
- Formulario de reseña
- Notificaciones (centro)
- Perfil / Configuración
- Editar perfil

### 6.2 Institución (Admin / Staff)
- Registro de institución
- Pantalla "en espera de aprobación"
- Login institucional
- Dashboard / Agenda de eventos (calendario + lista, filtro por estado)
- Crear/Editar evento (wizard multi-paso: datos generales → ubicación/modalidad → cupos y formulario de asistencia → pago sí/no → revisión y publicar)
- Detalle de evento (vista organizador): resumen, lista de inscritos con tabs (Todos / Asistieron / No asistieron / En espera)
- Panel de activación de código de asistencia (activar, ver código, temporizador, regenerar, desactivar)
- Marcado manual de asistencia (lista con checkbox/switch)
- Gestión de staff (lista, invitar, permisos)
- Configuración de institución (datos, logo, dominios de correo)
- Cola de verificaciones de documento pendientes
- Reportes (gráficos simples: asistencia, calificación, inscripciones en el tiempo)

### 6.3 Super Admin de plataforma
- Login Super Admin
- Lista de instituciones (pendientes / aprobadas / rechazadas / suspendidas)
- Detalle de solicitud de institución (aprobar/rechazar con motivo)
- Métricas globales
- Gestión de reportes de abuso

---

## 7. Reglas de negocio clave

> Las 12 reglas de negocio se movieron a un documento dedicado con diagramas de flujo de la lógica real: **[`business-rules.md`](business-rules.md)**. Resumen de una línea por regla:
>
> 1. Clasificación automática por dominio de correo.
> 2. Un usuario universitario pertenece a una sola institución a la vez.
> 3. Visibilidad de eventos (`publico`/`privado`).
> 4. Verificación de documento no bloquea el uso básico, pero sí ciertos eventos.
> 5. Cupo y lista de espera, con promoción automática.
> 6. Código de asistencia (ventana de validez, no reutilizable, regenerable).
> 7. Asistencia manual con auditoría.
> 8. Reseñas solo post-asistencia, una por usuario/evento, editable por ventana de tiempo.
> 9. Eventos pagados (simulados).
> 10. Aprobación de instituciones antes de poder crear eventos.
> 11. Notificaciones obligatorias (push).
> 12. Soft delete en todas las colecciones de negocio.

---

## 8. Flujos clave (paso a paso)

### 8.1 Registro y verificación de estudiante
1. Usuario ingresa nombre, apellidos, correo, contraseña.
2. Backend detecta dominio del correo → si coincide con institución aprobada, marca como universitario y dispara OTP al correo.
3. Usuario ingresa OTP → `correo_verificado = true`.
4. App solicita escanear documento (carné/DNI) con la cámara.
5. Backend extrae texto (OCR mock o Tesseract, ver sección 3.1), compara nombre/apellido contra lo registrado.
   - Coincidencia suficiente → `documento_verificado = verificado`, cuenta queda completamente activa, **y se envía notificación push al usuario** (regla #11).
   - Coincidencia insuficiente → cuenta queda `documento_verificado = pendiente_revision`, y el usuario puede seguir usando funciones básicas mientras espera. *Estado real:* **no** se envía ninguna notificación al Admin de institución en este paso — el admin descubre los pendientes visitando la cola (`GET /verification/pending`), no hay push activo que le avise.
6. Usuario completa perfil (carrera, ciclo, foto opcional) y ya puede ver eventos privados de su institución.

### 8.2 Creación y publicación de evento
1. Admin/Staff con permiso crea evento en estado `borrador`, llenando: datos generales, ubicación/modalidad, cupos, formulario de asistencia personalizado, si es pagado (simulado) y precio, visibilidad.
2. Revisa vista previa → publica (`estado = publicado`).
3. Evento aparece en mapa/búsqueda según su visibilidad.

### 8.3 Toma de asistencia el día del evento
1. Antes de iniciar, staff activa el código de asistencia definiendo la ventana de validez (ej. "válido de 9:00 a 9:15").
2. Staff comunica el código verbalmente o lo proyecta.
3. Asistentes (ya inscritos) ingresan el código desde su calendario personal → `estado_asistencia = asistio`, `metodo_validacion = codigo`.
4. Al finalizar la ventana, el código se desactiva automáticamente.
5. Staff revisa la lista final y marca manualmente excepciones (personas sin señal, sin batería, etc.) → `metodo_validacion = manual`.
6. Los inscritos que nunca ingresaron código ni fueron marcados manualmente quedan como `no_asistio`.

### 8.4 Reseña
1. Finalizado el evento, a los usuarios con `estado_asistencia = asistio` se les habilita el botón "Calificar" en su historial.
2. Envían calificación (1-5) + comentario opcional.
3. Se recalcula el promedio **del evento** (`calificacion_promedio`/`total_resenas`). *Estado real:* no existe agregación a nivel de institución — `institutions` no tiene ningún campo de rating.

---

## 9. Glosario

- **Institución:** entidad organizadora (universidad, instituto, empresa, rama estudiantil registrada de forma independiente).
- **Usuario universitario:** persona verificada con correo institucional y documento.
- **Usuario público:** persona registrada con correo no institucional.
- **Evento privado:** solo visible/inscribible por miembros de la institución organizadora.
- **Código de asistencia:** código temporal que el staff genera y comparte para validar presencia física/virtual.
- **Checkout simulado:** flujo de "pago" ficticio para eventos marcados como pagados, sin procesar dinero real.
- **Show-up rate:** porcentaje de inscritos que efectivamente asistieron.

---

## 10. Preguntas abiertas / decisiones pendientes — resueltas durante la implementación

- ¿El código de asistencia es el mismo para todos los inscritos, o se genera uno único por persona? → **Resuelto: código único compartido por evento** (`backend/app/services/attendance_service.py`), como asumía este documento.
- ¿Se permite que un usuario universitario también vea/inscriba eventos públicos simultáneamente? → **Sí**, sin restricción adicional.
- ¿Cuántos días después del evento se puede seguir dejando/editando una reseña? → **Resuelto: 15 días**, como una única constante configurable (`DIAS_VENTANA_EDICION` en `backend/app/services/review_service.py`).
- ¿La app soporta múltiples idiomas? → **No**, fuera de alcance del MVP; toda la UI y los mensajes de error están en español.
