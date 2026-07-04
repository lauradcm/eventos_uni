#!/usr/bin/env bash
# Marca un puerto como público en el Codespace actual usando `gh codespace ports visibility`.
#
# No existe forma declarativa de esto en devcontainer.json: la propiedad
# portsAttributes.visibility todavía no existe en el spec de dev containers
# (ver https://github.com/orgs/community/discussions/10394), así que se hace
# en runtime con la CLI de gh.
#
# Importante: la API de Codespaces solo "conoce" un puerto una vez que algo
# ya está escuchando en él (el tunnel se registra recién ahí) — por eso este
# script reintenta con backoff en vez de correr una sola vez al crear el
# Codespace (momento en el que backend/mobile todavía no arrancaron).
set -uo pipefail

PORT="${1:?uso: make-port-public.sh <puerto>}"
MAX_ATTEMPTS=30
SLEEP_SECONDS=2

if [ -z "${CODESPACE_NAME:-}" ]; then
  exit 0 # no estamos en un Codespace, no hay nada que hacer
fi

if ! command -v gh >/dev/null 2>&1; then
  echo "[ports] gh CLI no disponible: hacé público el puerto $PORT manualmente" \
    "(pestaña Ports -> clic derecho -> Port Visibility -> Public)." >&2
  exit 0
fi

for _ in $(seq 1 "$MAX_ATTEMPTS"); do
  if gh codespace ports visibility "${PORT}:public" -c "$CODESPACE_NAME" >/dev/null 2>&1; then
    echo "[ports] Puerto $PORT marcado como público."
    exit 0
  fi
  sleep "$SLEEP_SECONDS"
done

echo "[ports] No se pudo marcar el puerto $PORT como público automáticamente" \
  "(¿el servidor no llegó a arrancar?). Hacelo manualmente: pestaña Ports ->" \
  "clic derecho sobre $PORT -> Port Visibility -> Public." >&2
