# UniEventos — Documentación del proyecto

Este set de documentos está pensado para alimentar a **Claude Code** y desarrollar la app de forma ordenada, sin perder funcionalidades en el camino.

| Archivo | Contenido | Cuándo consultarlo |
|---|---|---|
| `product.md` | Visión, actores, casos de uso, módulos, vistas, reglas de negocio, flujos | Antes de implementar cualquier funcionalidad nueva |
| `database.md` | Modelo de datos MongoDB completo (colecciones, campos, índices, relaciones) | Al crear/modificar modelos o schemas |
| `api.md` | Contrato de endpoints REST por módulo | Al crear/modificar endpoints |
| `CLAUDE.md` | Stack técnico, estructura de carpetas, convenciones, variables de entorno | Al configurar el proyecto o tomar decisiones de arquitectura |
| `roadmap.md` | Orden de implementación por fases + ejemplo de prompt por fase | Al decidir qué pedirle a Claude Code a continuación |

**Pendiente (a propósito, fuera de este set):** `design.md` con el diseño visual (UI/UX, paleta, tipografía, componentes) — se hará en una etapa posterior.

## Cómo empezar

1. Copia estos 5 archivos a la raíz de tu repositorio.
2. Pide a Claude Code que empiece por la **Fase 0** de `roadmap.md`.
3. Avanza fase por fase, citando explícitamente qué sección de `product.md`/`database.md`/`api.md` aplica en cada prompt (hay un ejemplo al final de `roadmap.md`).

---

## Cómo correr el proyecto (Fase 0 — scaffold)

Este repo está pensado para trabajarse en un **GitHub Codespace**. El `.devcontainer/` instala Python 3.12 + Node 20 y corre `postCreateCommand` automáticamente al crear/reconstruir el Codespace: crea el venv de `backend/`, instala dependencias de `backend/` y `mobile/` con pip/npm, e instala `concurrently` en la raíz. También copia `backend/.env.example` → `backend/.env` y `mobile/.env.example` → `mobile/.env` **solo si todavía no existen** (para no pisar credenciales reales ya configuradas).

La base de datos es **MongoDB Atlas** (no hay Mongo local ni contenedor). Después del primer build del Codespace:

1. Abre `backend/.env` y pega tu `MONGODB_URI` real de Atlas (`mongodb+srv://...`). Este archivo no se sube a git.
2. Corre:
   ```bash
   ./scripts/dev.sh
   # o, equivalente:
   npm run dev
   ```
   Esto levanta backend (`uvicorn`, puerto 8000) y frontend (`expo start`, puerto 8081) en paralelo con logs diferenciados (`BACKEND` / `MOBILE`).
3. Verifica `GET http://localhost:8000/health` → debe responder `{"status":"ok","db":"connected",...}` una vez que el `MONGODB_URI` es válido.

### Configuración necesaria en MongoDB Atlas

- Crea un cluster (el free tier M0 alcanza para desarrollo).
- Crea un usuario de base de datos (Database Access) con permisos de lectura/escritura.
- En **Network Access**, la IP de un Codespace es dinámica y cambia en cada rebuild — en desarrollo agrega `0.0.0.0/0` (permitir cualquier IP). No usar esto en producción.
- Copia el connection string desde "Connect → Drivers" y pégalo como `MONGODB_URI` en `backend/.env`.

### Variables de entorno pendientes de completar manualmente

Ninguna es obligatoria para el scaffold de Fase 0 (todo lo demás tiene default o modo mock), pero se van a necesitar a partir de fases posteriores según `CLAUDE.md` sección 4:

- `backend/.env`: `JWT_SECRET_KEY` (cambiar el valor de desarrollo antes de cualquier uso real), `EMAIL_PROVIDER_API_KEY` (Fase 1, envío de OTP), `STORAGE_BUCKET`/`STORAGE_PROVIDER` (cuando se use S3/Cloudinary en vez de `local`), `EXPO_ACCESS_TOKEN` (Fase 9, push notifications).
- `mobile/.env`: `EXPO_PUBLIC_GOOGLE_MAPS_API_KEY` (Fase 4, mapa de eventos).

### Lo que no se puede automatizar 100% dentro del Codespace

- **Probar en el celular con Expo Go:** el proyecto usa **Expo SDK 54** — instala la versión de Expo Go correspondiente a SDK 54 en tu celular (Expo Go solo soporta la versión de SDK que coincide con la app; no hay compatibilidad hacia atrás/adelante entre SDKs). Luego hay que escanear el QR que imprime `expo start` en la terminal, o abrir el link manualmente — no hay forma de automatizar ese paso.
- **Puerto de Expo en "Public":** si quieres abrir la app desde tu celular (fuera del navegador embebido del Codespace), en la pestaña "Ports" de VS Code/Codespaces cambia la visibilidad del puerto 8081 (y 19000-19002 si Expo los usa) de "Private" a "Public"; si no, Expo Go no podrá conectarse al Metro bundler.
- **iOS nativo:** `npm run ios` requiere macOS — dentro del Codespace (Linux) solo están disponibles Android (emulador/dispositivo vía Expo Go), web, y Expo Go en iOS/Android reales.