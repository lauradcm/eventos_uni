#!/usr/bin/env bash
# Levanta backend (uvicorn) y frontend (expo start) en paralelo, con logs diferenciados.
# Requiere haber corrido el setup del Codespace (postCreateCommand) al menos una vez,
# y haber pegado un MONGODB_URI real en backend/.env.
set -euo pipefail
cd "$(dirname "$0")/.."

if [ ! -f backend/.venv/bin/uvicorn ]; then
  echo "backend/.venv no existe todavía. Corre bash .devcontainer/post-create.sh primero." >&2
  exit 1
fi

if [ ! -f backend/.env ]; then
  echo "backend/.env no existe. Copia backend/.env.example a backend/.env y pega tu MONGODB_URI real." >&2
  exit 1
fi

# Resuelve EXPO_PUBLIC_API_BASE_URL (localhost fuera de Codespaces, URL pública
# forwarded dentro de uno) cada vez que arrancamos, no solo al crear el Codespace.
bash scripts/setup-env.sh

# Best-effort: si estamos en un Codespace, publica los puertos en background
# (necesita que uvicorn/expo ya estén escuchando, por eso no va en postCreateCommand).
# No usar `-k` de concurrently para esto: mataría backend/mobile en cuanto termine.
if [ -n "${CODESPACE_NAME:-}" ]; then
  bash scripts/make-port-public.sh 8000 &
  bash scripts/make-port-public.sh 8081 &
fi

# `-c` limpia la caché de Metro: EXPO_PUBLIC_* se hornea al bundlear, así que sin
# esto un valor viejo de EXPO_PUBLIC_API_BASE_URL puede quedar cacheado.
npx concurrently -k -n BACKEND,MOBILE -c "blue,magenta" \
  "cd backend && .venv/bin/python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000" \
  "cd mobile && npx expo start -c"
