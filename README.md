# UniEventos

App móvil que centraliza la publicación, descubrimiento, inscripción y control de asistencia a eventos académicos y estudiantiles (conferencias, seminarios, talleres, hackathons, reuniones de ramas estudiantiles, eventos interuniversitarios). Backend en **FastAPI + MongoDB Atlas**, frontend en **Expo / React Native**.

**Autora:** Laura Dayesari Carranza Marín — código **202211310**

---

## Estado del proyecto

**MVP funcionalmente completo — Fases 0 a 12 implementadas.** Autenticación y verificación de identidad, gestión de instituciones, eventos con mapa/geolocalización, inscripciones con cupo/lista de espera bajo concurrencia real, pagos simulados, código de asistencia, reseñas, notificaciones push, compartir por deep link, reportes y moderación.

Ver el detalle fase por fase, las limitaciones conocidas y los mocks activos a propósito en **[`documentacion/roadmap.md`](documentacion/roadmap.md)**.

## Documentación

Toda la documentación funcional y técnica del proyecto — con diagramas Mermaid de arquitectura, modelo de datos, reglas de negocio y flujos de la API — vive en **[`documentacion/`](documentacion/README.md)**. Empieza por ahí si quieres entender qué hace la app y cómo está construida.

| | |
|---|---|
| 🎯 [Producto](documentacion/product/product.md) | Visión, actores, casos de uso, reglas de negocio |
| 🏗️ [Arquitectura](documentacion/architecture/architecture.md) | Componentes, decisiones técnicas, flujo de autenticación |
| 🗄️ [Modelo de datos](documentacion/architecture/database.md) | Colecciones MongoDB, diagrama ER, índices |
| 🔌 [API](documentacion/api/api.md) | Contrato de los 37 endpoints REST |
| 🎨 [Diseño](documentacion/design/design.md) | Paleta, temas, tipografía, componentes |
| 🗺️ [Roadmap](documentacion/roadmap.md) | Historial de fases y estado real de cada una |

## Stack técnico

| Capa | Tecnología |
|---|---|
| Backend | FastAPI (Python 3.12), Beanie (ODM async sobre Pydantic v2), Motor |
| Base de datos | MongoDB Atlas |
| Auth | JWT (access + refresh) |
| Frontend móvil | Expo SDK 54 / React Native, `expo-router` |
| Notificaciones | Expo Push API |
| Gestión de estado | Zustand + TanStack Query |

Convenciones de código, estructura de carpetas y gotchas conocidos del stack están en **[`CLAUDE.md`](CLAUDE.md)**.

---

## Guía de usuario

### 1. Primer arranque del Codespace

Este repo está pensado para trabajarse en un **GitHub Codespace**. El `.devcontainer/` instala Python 3.12 + Node 20 y corre `postCreateCommand` automáticamente al crear/reconstruir el Codespace: crea el venv de `backend/`, instala dependencias de `backend/` y `mobile/`, e instala `concurrently` en la raíz. También copia `backend/.env.example` → `backend/.env` y `mobile/.env.example` → `mobile/.env` **solo si todavía no existen** (no pisa credenciales que ya hayas configurado).

La base de datos es **MongoDB Atlas** (no hay Mongo local ni contenedor). Configuración necesaria una sola vez:

- Crea un cluster (el free tier M0 alcanza para desarrollo).
- Crea un usuario de base de datos (Database Access) con permisos de lectura/escritura.
- En **Network Access**, la IP de un Codespace es dinámica y cambia en cada rebuild — en desarrollo agrega `0.0.0.0/0` (permitir cualquier IP). No usar esto en producción.
- Copia el connection string desde "Connect → Drivers" y pégalo como `MONGODB_URI` en `backend/.env`.

Después del primer build del Codespace:

1. Abre `backend/.env` y pega tu `MONGODB_URI` real de Atlas (`mongodb+srv://...`). Este archivo no se sube a git.
2. (Opcional pero recomendado) Siembra datos de prueba — ver sección 4 más abajo.
3. Levanta todo con un solo comando (ver sección 2).

### 2. Levantar el backend

**Opción recomendada — junto con el frontend, un solo comando:**
```bash
npm run dev
# equivalente a: ./scripts/dev.sh
```
Esto levanta backend (`uvicorn`, puerto 8000) y frontend (`expo start`, puerto 8081) en paralelo con logs diferenciados (`BACKEND` / `MOBILE`), y dentro de un Codespace además marca esos dos puertos como públicos automáticamente (`scripts/make-port-public.sh`, vía `gh` CLI).

**Opción manual — solo el backend:**
```bash
cd backend
.venv/bin/python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Verifica que responde: `GET http://localhost:8000/health` → debe responder `{"status":"ok","db":"connected","environment":"development"}` una vez que el `MONGODB_URI` es válido. La documentación interactiva (Swagger) queda disponible en `http://localhost:8000/docs`.

### 3. Levantar el frontend (Expo)

**Opción manual — solo el frontend** (si el backend ya está corriendo aparte):
```bash
cd mobile
npx expo start
```
Escanea el QR con la app **Expo Go** (debe ser la versión correspondiente a **Expo SDK 54** — Expo Go no tiene compatibilidad entre SDKs distintos) o presiona `w` para abrirlo en el navegador.

**Con `--tunnel` (recomendado si el QR normal no conecta):** dentro de un Codespace, el celular necesita alcanzar tanto el bundler de Metro (puerto 8081) como el backend (puerto 8000) — normalmente `npm run dev` ya los marca como públicos automáticamente, pero si tu celular está en una red que bloquea el dominio `*.app.github.dev` (redes corporativas/universitarias suelen hacerlo), usa el túnel de Expo en su lugar:
```bash
cd mobile
npx expo start --tunnel
```
Esto usa `@expo/ngrok` (ya incluido como devDependency, no hace falta instalar nada) para exponer Metro por una URL pública de ngrok, evitando depender del forwarding de puertos de Codespaces para el bundler. El backend (`EXPO_PUBLIC_API_BASE_URL` en `mobile/.env`) sigue apuntando a la URL pública del Codespace — asegúrate de que el puerto **8000** esté en "Public" (pestaña *Ports* de VS Code → clic derecho sobre 8000 → *Port Visibility* → *Public*; `npm run dev` ya lo hace solo, pero si corriste el frontend por separado con `--tunnel` puede que necesites confirmarlo a mano).

> **Nota:** cualquier cambio a variables `EXPO_PUBLIC_*` en `mobile/.env` requiere limpiar la caché de Metro (`expo start -c`) para que tomen efecto — `npm run dev` ya lo hace por vos.

### 4. Sembrar datos de prueba (usuarios, institución, eventos)

Desde `backend/`, con el venv activo y `MONGODB_URI` configurado:
```bash
cd backend
.venv/bin/python scripts/seed_all.py
```
Este script corre en orden, de forma **idempotente** (se puede ejecutar varias veces sin duplicar nada), todos los seeds del proyecto: institución + super_admin (`seed.py`), staff/estudiantes/usuario público (`seed_identity.py`), eventos e inscripciones (`seed_events.py`), asistencia/reseñas/notificaciones (`seed_engagement.py`), y reportes de abuso de prueba. Al terminar deja sembrados en tu Atlas: 1 institución aprobada, 8 usuarios (tabla completa abajo), 6 eventos publicados, inscripciones con cupo lleno/lista de espera, un código de asistencia canjeado, 3 reseñas y varias notificaciones reales.

### 5. Usuarios y administradores de prueba

Todos pertenecen a la institución **"Universidad de Prueba (seed Fase 1)"** (dominio `test.edu.pe`, `estado_aprobacion=aprobado`) salvo el usuario público y el super_admin.

| Correo | Contraseña | Rol | Notas |
|---|---|---|---|
| `super-admin@unieventos.app` | `SuperAdmin123!` | `super_admin` | Aprobar instituciones, métricas globales, moderación de reportes de abuso |
| `admin@test.edu.pe` | `AdminInstitucion123!` | `admin_institucion` | Crear/publicar/cancelar eventos, gestionar staff y usuarios, ver reportes |
| `staff@test.edu.pe` | `password123` | `staff_institucion` | Permisos limitados: `gestionar_asistencia`, `ver_reportes` (no gestiona usuarios ni configuración) |
| `maria.lopez@test.edu.pe` | `password123` | `estudiante` | Documento **verificado** — puede inscribirse a eventos que lo requieran |
| `jorge.ramirez@test.edu.pe` | `password123` | `estudiante` | Documento **verificado** |
| `karla.mendoza@test.edu.pe` | `password123` | `estudiante` | Documento **pendiente_revision** — para probar la cola de verificación manual y el bloqueo de inscripción a eventos que requieren documento verificado |
| `diego.torres.publico@gmail.com` | `password123` | `estudiante` (`tipo_usuario=publico`) | Correo no institucional — solo ve eventos públicos |
| `luis.fernandez@test.edu.pe` | `password123` | `estudiante` | Sembrado por `seed_engagement.py`, documento aprobado automáticamente (para ver la notificación de resultado de verificación) |

> ⚠️ Estas credenciales son **solo para desarrollo/demo** contra tu propio Atlas de prueba — nunca uses `SuperAdmin123!`/`AdminInstitucion123!`/`password123` en un entorno real.

### 6. Comandos útiles

```bash
# Tests backend
cd backend && .venv/bin/pytest

# Lint/format backend
cd backend && .venv/bin/ruff check app tests && .venv/bin/black --check app tests

# Mobile
cd mobile && npm run lint
cd mobile && npm test
```

### Variables de entorno pendientes de completar manualmente

Ninguna es obligatoria para levantar el proyecto (todo lo demás tiene default o modo mock — ver [`documentacion/roadmap.md`](documentacion/roadmap.md) para el detalle de qué sigue en modo mock a propósito):

- `backend/.env`: `JWT_SECRET_KEY` (cambiar el valor de desarrollo antes de cualquier uso real), `EMAIL_PROVIDER_API_KEY` (envío real de OTP), `STORAGE_BUCKET`/`STORAGE_PROVIDER` (para usar S3/Cloudinary en vez de `local`), `EXPO_ACCESS_TOKEN` (push notifications reales).
- `mobile/.env`: `EXPO_PUBLIC_GOOGLE_MAPS_API_KEY` (mapa de eventos).

### Lo que no se puede automatizar 100% dentro del Codespace

- **Probar en el celular con Expo Go:** instala la versión de Expo Go correspondiente a **SDK 54**, luego escanea el QR (o usa `--tunnel`, sección 3).
- **iOS nativo:** `npm run ios` requiere macOS — dentro del Codespace (Linux) solo están disponibles Android (emulador/dispositivo vía Expo Go), web, y Expo Go en iOS/Android reales.
