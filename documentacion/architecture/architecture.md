# Arquitectura — UniEventos

> [← Volver al índice de documentación](../README.md)

> Este documento **no existía** en la especificación original — se creó durante la Fase 12 para documentar la arquitectura tal como quedó realmente construida. Traduce lo que pide [`product/product.md`](../product/product.md) y [`database.md`](database.md) a decisiones técnicas concretas, citando siempre el archivo real del repositorio donde vive cada pieza.

---

## 1. Visión general del sistema

UniEventos es una app móvil (Expo/React Native) con un backend REST (FastAPI) y persistencia en MongoDB Atlas. No hay servidor propio de renderizado web ni panel de administración aparte — toda la gestión (estudiante, institución, super_admin) vive en la misma app móvil, con pantallas condicionadas por rol.

```mermaid
flowchart TD
    subgraph Cliente["App móvil (Expo / React Native), carpeta mobile/"]
        UI["Pantallas por rol<br/>(auth) / (student) / (institution) / (platform-admin)"]
    end

    subgraph Servidor["Backend FastAPI, carpeta backend/"]
        API["app/api/v1/*.py<br/>routers REST"]
        SVC["app/services/*.py<br/>logica de negocio"]
        DB_LAYER["app/db/client.py<br/>Beanie + Motor"]
    end

    ATLAS[("MongoDB Atlas")]
    EXPO_PUSH["Expo Push API<br/>(servicio externo de Expo)"]
    LOCAL_STORAGE["backend/uploads/<br/>almacenamiento local (mock de S3/Cloudinary)"]
    MOCK_EMAIL["MockEmailService<br/>solo escribe en logs (stderr)"]

    UI -->|"HTTPS + JWT Bearer<br/>fetch, ver mobile/services/api.ts"| API
    API --> SVC
    SVC --> DB_LAYER
    DB_LAYER -->|"Motor async driver"| ATLAS
    SVC -->|"httpx, best-effort"| EXPO_PUSH
    EXPO_PUSH -.->|"push notification"| Cliente
    SVC --> LOCAL_STORAGE
    SVC --> MOCK_EMAIL
```

**Por qué esta forma y no otra:**
- **Un solo backend REST, sin BFF ni gateway separado:** el volumen y la cantidad de roles (3) no justifican una capa adicional; los routers de `app/api/v1/` ya segmentan por permiso vía dependencias de FastAPI (`app/dependencies/auth.py`).
- **Sin WebSockets:** las notificaciones push (Expo) cubren el caso de "avisar en tiempo real" sin necesitar una conexión persistente — ver sección 5.
- **Servicios externos, todos con una interfaz mockeable:** OCR, email y pagos están detrás de una interfaz Python (`ABC`) con una implementación mock activa por defecto, para poder desarrollar y testear sin credenciales de terceros — ver sección 4.

---

## 2. Estructura de carpetas — Backend

```mermaid
flowchart LR
    main["main.py<br/>entrypoint FastAPI + lifespan"] --> router["api/v1/router.py<br/>agrega todos los routers"]
    router --> api["api/v1/*.py<br/>solo valida input y llama al service"]
    api --> deps["dependencies/auth.py<br/>get_current_user, require_role,<br/>require_institution_staff"]
    api --> services["services/*.py<br/>TODA la logica de negocio vive aca"]
    services --> models["models/*.py<br/>documentos Beanie"]
    services --> schemas["schemas/*.py<br/>DTOs Pydantic de entrada/salida"]
    services --> core["core/<br/>config, security, exceptions, storage, time, validation"]
    models --> db["db/client.py<br/>init_beanie + conexion Motor"]
    core --> db
```

Correspondencia real (verificada archivo por archivo en esta fase, `backend/app/`):

| Capa | Archivos reales |
|---|---|
| `models/` | `user`, `institution`, `event`, `registration`, `attendance_code`, `review`, `verification_code`, `document_verification`, `notification`, `payment_simulated`, `abuse_report`, `invalidated_token`, `enums` |
| `schemas/` | un archivo por módulo, mismo nombre que su `models/` equivalente, más `attendance.py`, `report.py` |
| `services/` | `auth_service`, `user_service`, `institution_service`, `verification_service`, `document_verification_service`, `event_service`, `registration_service`, `attendance_service`, `review_service`, `notification_service`, `payment_simulated_service`, `abuse_report_service`, `report_service`, `platform_service` |
| `api/v1/` | `auth`, `users`, `institutions`, `verification`, `events`, `registrations`, `reviews`, `notifications`, `abuse_reports`, `platform`, `router` |
| `core/` | `config` (pydantic-settings), `security` (JWT + hashing), `exceptions` (excepciones custom + handlers), `storage` (upload de archivos), `time` (utcnow/ensure_aware), `validation` (EmailField custom) |
| `dependencies/` | `auth` (únicamente) |
| `db/` | `client` (únicamente) |

**Regla arquitectónica seguida en todo el proyecto** (ver [`../../CLAUDE.md`](../../CLAUDE.md) sección 3): los routers de `api/v1/` **nunca** contienen lógica de negocio — solo dependencias de FastAPI, parseo de query params, y una llamada a la función correspondiente de `services/`. Verificado: ningún router usa `HTTPException` directamente (todos levantan las excepciones custom de `core/exceptions.py`).

---

## 3. Estructura de carpetas — Mobile

```mermaid
flowchart LR
    layout["app/_layout.tsx<br/>fonts, QueryClientProvider,<br/>usePushRegistration, useUnreadNotificationsBadge"] --> groups["Grupos de rutas (expo-router)"]
    groups --> auth_grp["(auth)/<br/>login, registro, OTP, verificar documento"]
    groups --> student_grp["(student)/<br/>home, mapa, evento/[id], checkout,<br/>my-calendar, history, check-in, profile"]
    groups --> inst_grp["(institution)/<br/>dashboard, events/*, staff, users,<br/>verification-queue, reports, settings"]
    groups --> admin_grp["(platform-admin)/<br/>institutions, metrics, abuse-reports"]

    student_grp --> components["components/<br/>ui/, events/, navigation/, reviews/"]
    inst_grp --> components
    admin_grp --> components

    components --> services_ts["services/api.ts<br/>un unico cliente HTTP (fetch + ApiError)"]
    services_ts --> store["store/authStore.ts<br/>zustand, sesion en memoria"]
    services_ts --> types["types/*.ts<br/>espejo de los schemas del backend"]
    components --> theme["theme/tokens.ts<br/>fuente de verdad de design.md"]
```

**Discrepancia encontrada vs. la estructura sugerida originalmente en `CLAUDE.md`:** existe una carpeta `components/registrations/` creada en el scaffold inicial que **quedó vacía** — la UI de inscripciones (botón inscribirse, checkout, calendario, historial) terminó viviendo directamente dentro de las pantallas de `app/(student)/` en vez de extraerse a componentes reutilizables separados. No afecta funcionalidad, es una desviación menor de la organización planeada.

---

## 4. Decisiones clave y dónde viven en el código

### 4.1 JWT (access + refresh) en vez de sesiones de servidor
- **Por qué:** stateless, no requiere sticky sessions ni un store de sesiones separado (Redis, etc.) — encaja con un backend simple de un solo proceso.
- **Dónde:** `backend/app/core/security.py` (`create_access_token`, `create_refresh_token`, `decode_token`); `backend/app/dependencies/auth.py::get_current_user` (valida el access token en cada request).
- **El problema real que resuelve JWT stateless (revocar antes de que expire) se resolvió con una colección auxiliar**, no con estado en memoria: `backend/app/models/invalidated_token.py` — al hacer logout se guarda el `jti` del refresh token; `POST /auth/refresh` lo rechaza si aparece ahí. TTL index para que Mongo limpie el registro solo cuando ya habría expirado de todos modos.

### 4.2 Beanie como ODM (sobre Motor)
- **Por qué:** modelos async nativos en Pydantic v2 (mismo lenguaje que los schemas de FastAPI), sin mapear manualmente `dict` ↔ objeto en cada service.
- **Dónde:** cada archivo de `backend/app/models/` es un `Document` de Beanie; `backend/app/db/client.py::init_db` llama `init_beanie(...)` con la lista completa de modelos.
- **Gotcha real encontrado y fijado durante el desarrollo:** `requirements.txt` fija `beanie<2.0.0` a propósito — Beanie 2.x llama a un método que la versión de Motor instalada no expone todavía (`TypeError: MotorDatabase object is not callable` en `init_beanie`). No subir esa versión sin verificar compatibilidad con Motor primero (ver `../../CLAUDE.md`, sección de gotchas).

### 4.3 Transacciones multi-documento de MongoDB (vía Motor directo, no Beanie)
- **Por qué:** dos operaciones (Fase 5, inscripción con cupo; Fase 8, recalculo de reseñas) necesitan que un incremento de contador y un insert queden atómicos entre sí, con reintento automático si Mongo aborta por conflicto de escritura concurrente.
- **Dónde:** `backend/app/services/registration_service.py::register_to_event`/`cancel_registration` y `backend/app/services/review_service.py::create_review` — ambos usan `collection.get_motor_collection()` para bajar al driver Motor crudo, `client.start_session()` + `session.with_transaction(callback)` (no `start_transaction()` a mano, para aprovechar el reintento automático de `with_transaction` ante `TransientTransactionError`/`WriteConflict`).
- **Bug real encontrado y corregido:** el cliente de la sesión debe salir de `collection.database.client` (el mismo cliente al que Beanie ató esa colección), **no** del cliente global de `app/db/client.py` — en tests, `conftest.py` crea su propio `AsyncIOMotorClient` distinto, y Mongo rechaza una sesión de un cliente distinto al que la iba a usar (`"Can only use session with the MongoClient that started it"`).

### 4.4 Índice único parcial en `registrations`
- **Por qué:** ver [`database.md`](database.md) sección 5 y [`product/business-rules.md`](../product/business-rules.md) regla #5 — `partialFilterExpression` de MongoDB solo soporta igualdad, así que se agregó el campo derivado `activa: bool`.

### 4.5 Campo GeoJSON derivado (`ubicacion_geo`) para el índice `2dsphere`
- **Dónde:** `backend/app/models/event.py` + `backend/app/services/event_service.py::_sync_ubicacion_geo`. Ver [`database.md`](database.md) sección 4.

### 4.6 Excepciones custom + handlers globales (formato de error uniforme)
- **Por qué:** para no repetir `HTTPException(status_code=..., detail=...)` en cada endpoint, y para que el 100% de las respuestas de error tengan la misma forma `{"detail", "code"}` que exige [`api/api.md`](../api/api.md).
- **Dónde:** `backend/app/core/exceptions.py` — `AppError` y sus subclases (`NotFoundError`, `ConflictError`, `UnauthorizedError`, `ForbiddenError`, `ValidationAppError`), más un handler para `RequestValidationError` (errores 422 de Pydantic) agregado en la Fase 12 al notar que ese caso específico no pasaba por el formato uniforme.

### 4.7 Notificaciones centralizadas, best-effort
- **Por qué:** un solo punto de entrada evita que cada service reimplemente el "intentar enviar push, pero no fallar el flujo principal si no se puede".
- **Dónde:** `backend/app/services/notification_service.py::create_and_send` — inserta el documento en Mongo siempre; intenta un push real vía Expo Push API (`httpx.AsyncClient`) solo si el usuario tiene `expo_push_token` y `EXPO_ACCESS_TOKEN` está configurado en el entorno. Conectado desde `event_service`, `attendance_service`, `verification_service` y `registration_service` — ver [`product/business-rules.md`](../product/business-rules.md) regla #11 para la tabla completa de disparadores.

### 4.8 Servicios mock detrás de una interfaz (`ABC`)
| Servicio | Interfaz | Implementación activa | Archivo |
|---|---|---|---|
| OCR / verificación de documento | `DocumentVerificationService` | `MockDocumentVerificationService` (fuzzy-match de texto plano vía `difflib`) | `backend/app/services/document_verification_service.py` |
| Email (OTP) | `EmailService` | `MockEmailService` (imprime en `stderr`) | `backend/app/services/email_service.py` |
| Almacenamiento de imágenes | — (función `save_upload`) | Local (`backend/uploads/`, servido como estático en `/uploads`) | `backend/app/core/storage.py` |
| Pagos | — (`payment_simulated_service`) | Simulado, sin pasarela real por diseño (fuera de alcance del MVP) | `backend/app/services/payment_simulated_service.py` |

En los primeros tres casos, la interfaz ya soporta un reemplazo real sin tocar el resto del código: `TesseractDocumentVerificationService` ya existe (activable con `OCR_MODE=tesseract`, no probado en la práctica); un `RealEmailService` y un backend de `s3`/`cloudinary` solo requieren una nueva clase + una rama en el factory correspondiente.

---

## 5. Diagrama de secuencia — flujo de autenticación completo

Refleja el código real de `backend/app/services/auth_service.py` (no solo el plan original): registro → clasificación automática por dominio → OTP (si aplica) → verificación → login.

```mermaid
sequenceDiagram
    participant M as App móvil
    participant A as POST /auth/register
    participant S as auth_service
    participant DB as MongoDB (users, institutions, verification_codes)
    participant E as EmailService (mock)

    M->>A: nombres, apellidos, correo, password
    A->>S: register(data)
    S->>DB: User.find_one(correo)
    alt correo ya existe
        S-->>A: 409 EMAIL_ALREADY_EXISTS
    else correo disponible
        S->>DB: Institution.find_one(dominio, estado_aprobacion=aprobado)
        alt dominio coincide con institucion aprobada
            S->>DB: insert User (tipo_usuario=universitario, correo_verificado=false)
            S->>DB: insert VerificationCode (OTP 6 digitos, expira en 15 min)
            S->>E: send_otp(correo, codigo)
            E-->>M: (mock) log en stderr, no email real
            S-->>M: 201 requiere_verificacion_correo=true
        else sin institucion o no aprobada
            S->>DB: insert User (tipo_usuario=publico, correo_verificado=true)
            S-->>M: 201 requiere_verificacion_correo=false
        end
    end

    opt Si requiere_verificacion_correo = true
        M->>S: POST /auth/verify-email (correo, codigo)
        S->>DB: busca VerificationCode no usado, valida codigo y expiracion
        alt codigo valido
            S->>DB: marca VerificationCode.usado=true<br/>User.correo_verificado=true
            S-->>M: 200 "Correo verificado correctamente"
        else codigo invalido o expirado
            S-->>M: 400 OTP_INVALID (incrementa intentos, max 5)
        end
    end

    M->>S: POST /auth/login (correo, password)
    S->>DB: User.find_one(correo)
    alt credenciales invalidas o cuenta no activa
        S-->>M: 401 INVALID_CREDENTIALS / ACCOUNT_NOT_ACTIVE
    else OK
        S-->>M: 200 access_token + refresh_token (JWT)
    end
```

**Notas sobre este flujo, verificadas contra el código:**
- El registro de una **institución** (`POST /institutions`) es un flujo aparte que no pasa por OTP: el `admin_institucion` se crea con `correo_verificado=true` directamente (`backend/app/services/institution_service.py::register`) — la institución en sí queda `pendiente` de aprobación por el Super Admin (ver [`product/business-rules.md`](../product/business-rules.md) regla #10), pero su admin ya puede iniciar sesión de inmediato.
- `POST /auth/forgot-password` siempre responde el mismo mensaje genérico exista o no el correo, para no filtrar qué correos están registrados — mismo patrón para `POST /auth/reset-password` con un correo inexistente.
- El `refresh_token` lleva un `jti` (UUID); el `access_token` no — ver sección 4.1.
