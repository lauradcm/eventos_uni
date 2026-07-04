#!/usr/bin/env bash
# Resuelve EXPO_PUBLIC_API_BASE_URL en mobile/.env automáticamente:
# - Dentro de un Codespace: usa la URL pública forwarded del backend (puerto 8000),
#   porque "localhost" no es alcanzable desde el bundler de Expo Go / navegador
#   fuera del propio contenedor.
# - Fuera de un Codespace (máquina local): usa localhost.
# Idempotente: no duplica líneas, no toca las demás variables (ej. GOOGLE_MAPS_API_KEY).
set -euo pipefail
cd "$(dirname "$0")/.."

MOBILE_ENV="mobile/.env"

if [ ! -f "$MOBILE_ENV" ]; then
  cp mobile/.env.example "$MOBILE_ENV"
fi

if [ -n "${CODESPACE_NAME:-}" ]; then
  DOMAIN="${GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN:-app.github.dev}"
  API_BASE_URL="https://${CODESPACE_NAME}-8000.${DOMAIN}/api/v1"
  echo "[setup-env] Codespace detectado ($CODESPACE_NAME) -> EXPO_PUBLIC_API_BASE_URL=$API_BASE_URL"
else
  API_BASE_URL="http://localhost:8000/api/v1"
  echo "[setup-env] Entorno local -> EXPO_PUBLIC_API_BASE_URL=$API_BASE_URL"
fi

# Upsert por concatenación literal (no sed/regex): evita tener que escapar
# los caracteres especiales que trae la URL (://, ., -).
upsert_env_var() {
  local file="$1" key="$2" value="$3"
  awk -v key="$key" -v val="$value" '
    BEGIN { done = 0 }
    $0 ~ "^" key "=" { print key "=" val; done = 1; next }
    { print }
    END { if (!done) print key "=" val }
  ' "$file" > "${file}.tmp"
  mv "${file}.tmp" "$file"
}

upsert_env_var "$MOBILE_ENV" "EXPO_PUBLIC_API_BASE_URL" "$API_BASE_URL"
