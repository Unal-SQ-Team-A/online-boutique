#!/usr/bin/env bash
# Funciones comunes de la Entrega 4. Se usa con:  source quality/common.sh   (desde la raíz del repo)
COMPOSE_FILE="${COMPOSE_FILE:-system-test/docker-compose.yml}"
PROJECT="sq-system-test"                    # "name:" del compose
NETWORK="${PROJECT}_default"                # red a la que se conectan k6 y ZAP
BASE_PUBLIC="http://localhost:${FRONTEND_PORT:-8080}"
REPORTS="${REPORTS:-quality/reports}"      # se puede cambiar para no sobrescribir reportes previos

dc() { docker compose -f "$COMPOSE_FILE" "$@"; }

wait_ready() {                              # espera a que el frontend responda
  for _ in $(seq 1 90); do
    curl -sf -o /dev/null "$BASE_PUBLIC/" && return 0
    sleep 2
  done
  echo "El sistema no respondió en 180 s" >&2
  return 1
}

deploy() { dc up -d --build && wait_ready; }

# Entorno de cada corrida: todos los servicios arriba y Redis vacío (sin carritos).
reset_state() {
  dc up -d >/dev/null && wait_ready || return 1
  dc exec -T redis-cart redis-cli FLUSHALL >/dev/null
}

prepare_reports() { mkdir -p "$REPORTS" && chmod 777 "$REPORTS"; }   # k6 y ZAP escriben como otro usuario
