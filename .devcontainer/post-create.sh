#!/usr/bin/env bash
# Se ejecuta UNA sola vez al crear/reconstruir el Codespace (postCreateCommand).
# Deja backend y frontend con dependencias instaladas y listos para `./scripts/dev.sh`.
set -euo pipefail
cd "$(dirname "$0")/.."

echo "==> Backend: creando venv e instalando dependencias"
cd backend
python3 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements.txt
if [ ! -f .env ]; then
  cp .env.example .env
  echo "    backend/.env creado desde .env.example (falta pegar MONGODB_URI real)"
fi
cd ..

echo "==> Frontend: instalando dependencias npm"
cd mobile
npm install
if [ ! -f .env ]; then
  cp .env.example .env
  echo "    mobile/.env creado desde .env.example"
fi
cd ..

echo "==> Raíz: instalando concurrently (para ./scripts/dev.sh)"
npm install

echo "==> Resolviendo EXPO_PUBLIC_API_BASE_URL (localhost vs. URL forwarded de Codespaces)"
bash scripts/setup-env.sh

echo "==> Setup completo. Próximo paso: pega tu MONGODB_URI real en backend/.env y corre ./scripts/dev.sh"
