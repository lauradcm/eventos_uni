# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Estado actual del repositorio

**Fases 0-9 del `ROADMAP.md` están implementadas (Fase 10 compartir incluida); Fases 11-12 (reportes/moderación, pulido) todavía no.** Concretamente:

- **Backend con lógica real** (modelo + schema + service + router registrado en `backend/app/api/v1/router.py`): `auth` (incluye `invalidated_token` para logout), `users`, `institutions`, `verification` (document_verification, con `OCR_MODE=mock`), `events` (incluye asistencia: `/events/{id}/attendance-code/*`, `/events/{id}/attendees`), `registrations` (incluye `simulate-payment`, `check-in-code`, `mark-attendance` — todos viven ahí, no hay `payments.py`/`attendance.py` propios), `reviews`, `notifications`. Enums centralizados en `backend/app/models/enums.py`. `notification_service.create_and_send` es el punto central de push (Expo Push API vía `httpx`, no falla si falta `EXPO_ACCESS_TOKEN`/`expo_push_token`) y ya está conectado desde `event_service` (cambio/cancelación), `attendance_service` (código habilitado), `verification_service` (resultado) y `registration_service` (promoción de lista de espera).
- **Sin implementar todavía en backend:** `abuse_reports`, métricas de plataforma/reportes (Fases 11-12 del roadmap).
- **Mobile:** la mayoría de las pantallas de `mobile/app/` ya tienen implementación real (no placeholder), incluyendo asistencia (`attendance-code.tsx`, `attendees.tsx`, `check-in.tsx`), reseñas (en `history.tsx` y `event/[id].tsx`), centro de notificaciones (`notifications.tsx`, top-level), compartir evento (botón en `event/[id].tsx` + deep link `expo-linking`), nav inferior flotante para estudiante (`components/navigation/FloatingTabBar.tsx`) y header+drawer lateral para institución (`components/navigation/InstitutionHeader.tsx`). **Siguen en `PlaceholderScreen`** (pendiente, Fase 11): `(platform-admin)/metrics.tsx`.
- `DESIGN.md` existe (sistema de diseño visual completo: paleta, temas hero/app, tokens) y ya está reflejado en `mobile/theme/tokens.ts` y usado por las pantallas implementadas — úsalo como fuente de verdad de look & feel.

No asumas que un módulo está completo o ausente solo por lo anterior — verifica el contenido real del archivo antes de extenderlo, especialmente en `backend/app/services/`, `backend/app/api/v1/`, y las pantallas de `mobile/app/` (algunas mezclan lógica real con secciones aún mockeadas).

> Este archivo le dice a Claude Code **cómo** construir lo que `PRODUCT.md`, `DATABASE.md` y `API.md` definen (**qué** construir). Léelos siempre juntos: si hay conflicto, `PRODUCT.md` manda sobre reglas de negocio, `DATABASE.md` manda sobre modelo de datos, este archivo manda sobre arquitectura/convenciones técnicas.

---

## 1. Stack tecnológico

| Capa | Tecnología |
|---|---|
| Backend | **FastAPI** (Python 3.11+) |
| Base de datos | **MongoDB** (Atlas o local vía Docker) |
| ODM | **Beanie** (async, basado en Pydantic v2 + Motor) |
| Auth | JWT (access + refresh token), `passlib[bcrypt]` para hashing |
| Frontend móvil | **React Native con Expo** (managed workflow) |
| Navegación | `expo-router` o `React Navigation` (decidir en fase de setup, `expo-router` recomendado por convención de carpetas) |
| Notificaciones push | `expo-notifications` + `Expo Push API` |
| Cámara / OCR | `expo-camera` + `expo-image-picker` en cliente; OCR en backend con `pytesseract` (Tesseract) o servicio externo mockeable |
| Mapas | `react-native-maps` (Expo compatible) |
| Almacenamiento de imágenes | Servicio de objetos (ej. S3 compatible / Cloudinary) — **no** MongoDB. Definir proveedor concreto al iniciar backend; mientras tanto usar un stub local (`/uploads`) para desarrollo. |
| Envío de correo (OTP) | Servicio SMTP transaccional (ej. Resend, SendGrid, Amazon SES) — dejar interfaz abstracta (`EmailService`) para poder mockear en tests. |
| Testing backend | `pytest` + `pytest-asyncio` + `httpx.AsyncClient` |
| Testing frontend | `jest` + `@testing-library/react-native` |
| Gestión de estado (frontend) | `zustand` o `React Query` (`@tanstack/react-query`) para datos remotos + cache |
| Formularios (frontend) | `react-hook-form` + `zod` para validación |
| Linter/formatter | `ruff` + `black` (backend), `eslint` + `prettier` (frontend) |

> **Nota sobre pagos:** no integrar ninguna pasarela real. Implementar el módulo `payments_simulated` como se describe en `DATABASE.md`/`API.md`: un endpoint que simplemente marca la orden como `pagado_simulado` tras una confirmación del usuario, sin llamadas externas.

> **Nota sobre OCR:** si en algún punto del desarrollo instalar/configurar Tesseract resulta bloqueante, es válido implementar primero una versión **mock** de `DocumentVerificationService` que simule el resultado (aprobado/pendiente aleatorio o basado en una regla simple), dejando la interfaz lista para reemplazar por el OCR real después. Comunicar explícitamente cuando se use un mock.

---

## 2. Estructura de carpetas

### 2.1 Backend (`/backend`)

```
backend/
  app/
    main.py                    # entrypoint FastAPI
    core/
      config.py                # settings (pydantic-settings), variables de entorno
      security.py               # JWT, hashing, dependencias de auth
      exceptions.py             # excepciones custom + handlers
    db/
      client.py                 # conexión Motor + init Beanie
    models/                     # documentos Beanie (uno por colección de DATABASE.md)
      user.py
      institution.py
      event.py
      registration.py
      attendance_code.py
      review.py
      verification_code.py
      document_verification.py
      notification.py
      payment_simulated.py
      abuse_report.py
    schemas/                    # Pydantic DTOs de entrada/salida (request/response), separados de los modelos de DB
      auth.py
      user.py
      institution.py
      event.py
      registration.py
      ...
    services/                   # lógica de negocio (reglas de PRODUCT.md), independiente de FastAPI
      auth_service.py
      email_service.py          # interfaz + implementación
      document_verification_service.py  # interfaz + implementación real/mock
      event_service.py
      registration_service.py
      attendance_service.py
      review_service.py
      notification_service.py
      payment_simulated_service.py
    api/
      v1/
        router.py                # agrega todos los routers
        auth.py
        users.py
        institutions.py
        events.py
        registrations.py
        attendance.py
        reviews.py
        notifications.py
        verification.py
        abuse_reports.py
        platform.py
    dependencies/
      auth.py                    # get_current_user, require_role, require_permission
  tests/
    conftest.py
    test_auth.py
    test_events.py
    ...
  pyproject.toml
  .env.example
```

### 2.2 Frontend (`/mobile`)

```
mobile/
  app/                          # rutas con expo-router
    (auth)/
      login.tsx
      register.tsx
      verify-email.tsx
      verify-document.tsx
    (student)/
      index.tsx                 # home
      map.tsx
      event/[id].tsx
      my-calendar.tsx
      check-in.tsx
      history.tsx
      profile.tsx
    (institution)/
      dashboard.tsx
      events/
        create.tsx
        [id]/index.tsx          # detalle organizador
        [id]/attendees.tsx
        [id]/attendance-code.tsx
      staff.tsx
      settings.tsx
      verification-queue.tsx
    (platform-admin)/
      institutions.tsx
      metrics.tsx
    _layout.tsx
  components/
    ui/                          # componentes reutilizables genéricos
    events/
    registrations/
  hooks/
  services/                      # clientes HTTP por módulo (auth.ts, events.ts, etc.), usando fetch/axios
  store/                         # zustand stores (sesión, filtros, etc.)
  types/                         # tipos TS espejo de los schemas del backend
  utils/
  app.json                       # config Expo
  package.json
  .env.example
```

---

## 3. Convenciones de código

- **Backend:** tipado estricto con Pydantic v2 en todos los schemas; funciones `async def` en toda la cadena (routers → services → db). Nunca lógica de negocio dentro de los routers: los routers solo validan input, llaman al service, retornan output.
- **Nombres:** campos y colecciones en `snake_case` (igual que `DATABASE.md`), rutas HTTP en `kebab-case`, componentes React en `PascalCase`.
- **Errores:** usar excepciones custom (`NotFoundError`, `PermissionDeniedError`, `ConflictError`, etc.) capturadas por handlers globales en `core/exceptions.py`, para no repetir `HTTPException` en cada endpoint.
- **Permisos:** implementar como dependencias de FastAPI reutilizables (`require_role("admin_institucion")`, `require_permission("gestionar_asistencia")`), no como `if` repetidos en cada función.
- **Fechas:** siempre UTC en backend (`datetime.now(timezone.utc)`), conversión a local en frontend.
- **Commits:** Conventional Commits (`feat:`, `fix:`, `docs:`, `refactor:`, `test:`).
- **Variables de entorno:** nunca hardcodear secretos; todo vía `.env` + `pydantic-settings` (backend) y `expo-constants`/`.env` (frontend, usando `EXPO_PUBLIC_` prefix cuando corresponda).

---

## 4. Variables de entorno esperadas

### Backend (`.env`)
```
MONGODB_URI=
MONGODB_DB_NAME=unieventos
JWT_SECRET_KEY=
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=30
EMAIL_PROVIDER_API_KEY=
EMAIL_FROM_ADDRESS=no-reply@unieventos.app
OCR_MODE=mock                      # mock | tesseract
STORAGE_PROVIDER=local             # local | s3 | cloudinary
STORAGE_BUCKET=
EXPO_ACCESS_TOKEN=                 # para enviar push vía Expo Push API
ENVIRONMENT=development
```

### Frontend (`.env`)
```
EXPO_PUBLIC_API_BASE_URL=http://localhost:8000/api/v1
EXPO_PUBLIC_GOOGLE_MAPS_API_KEY=
```

---

## 5. Cómo debe trabajar Claude Code con estos documentos

1. Antes de generar código nuevo, **releer** la sección relevante de `PRODUCT.md` (reglas de negocio) y `DATABASE.md` (modelo exacto) para ese módulo — no asumir campos que no estén documentados.
2. Seguir el orden sugerido en `ROADMAP.md` (fases). No implementar módulos de fases posteriores antes que los de fases anteriores salvo que el usuario lo pida explícitamente.
3. Cada vez que se cree un modelo (`models/`), su schema (`schemas/`) debe reflejar exactamente los campos de `DATABASE.md`, incluyendo enums.
4. Cada vez que se cree un endpoint, debe corresponder a una fila de `API.md` (mismo método/ruta) — si Claude Code detecta que necesita un endpoint no listado, debe señalarlo explícitamente en vez de improvisarlo en silencio.
5. Escribir tests básicos (al menos happy path + 1 caso de error) para cada endpoint de lógica crítica: registro, login, inscripción con cupos, código de asistencia, reseñas.
6. Cuando se implemente algo como **mock/simulado** (pagos, OCR, envío de correo en dev), dejarlo claramente comentado en el código (`# MOCK:` / `// MOCK:`) y mencionarlo en la respuesta al usuario.
7. `DESIGN.md` ya existe: usar sus tokens (paleta, temas hero/app, tipografía Sora/Inter) reflejados en `mobile/theme/tokens.ts` al implementar pantallas reales, en vez del estilo neutro de los `PlaceholderScreen` actuales.

---

## 6. Comandos (referencia rápida)

> Para el setup inicial del Codespace (Mongo Atlas, `.env`, puertos) ver `README.md`. Esto es para el día a día una vez que el entorno ya está levantado.

```bash
# Levantar backend + mobile juntos (recomendado)
npm run dev                    # == ./scripts/dev.sh

# Backend a mano
cd backend
.venv/bin/python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Tests backend (pytest-asyncio, modo auto — ver backend/pyproject.toml)
cd backend && .venv/bin/pytest                       # toda la suite
cd backend && .venv/bin/pytest tests/test_health.py   # un archivo
cd backend && .venv/bin/pytest tests/test_health.py::test_health_responds_ok -v  # un test puntual

# Lint/format backend
cd backend && .venv/bin/ruff check app tests
cd backend && .venv/bin/black --check app tests

# Mobile
cd mobile && npx expo start          # Metro bundler (usar npm run dev desde la raíz normalmente)
cd mobile && npm test                # jest --watchAll (jest-expo preset)
cd mobile && npm run lint            # expo lint
```

**Gotchas conocidos:**
- `backend/requirements.txt` fija `beanie<2.0.0` a propósito: Beanie 2.x llama a un método que la versión de Motor instalada no expone todavía (`TypeError: MotorDatabase object is not callable` en `init_beanie`). No subir esa versión sin verificar compatibilidad con Motor primero.
- `mobile/CLAUDE.md` apunta a `mobile/AGENTS.md`, que indica leer la documentación versionada de Expo SDK 54 (`https://docs.expo.dev/versions/v54.0.0/`) antes de escribir código en `/mobile` — la API de Expo cambia seguido entre versiones mayores. Si se vuelve a migrar de SDK, actualizar ese link.
- Cambios a `EXPO_PUBLIC_*` en `mobile/.env` requieren limpiar la caché de Metro (`expo start -c`, que ya usa `scripts/dev.sh`) para que tomen efecto.