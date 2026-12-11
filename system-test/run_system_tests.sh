#!/usr/bin/env bash
# Comando único: despliega el sistema, ejecuta las pruebas y limpia el entorno.
# Uso (desde la raíz del repositorio):  ./system-test/run_system_tests.sh
set -u
cd "$(dirname "$0")"
# --deploy / --install-deps: el script ya despliega e instala siempre; se aceptan por compatibilidad.
ARGS=(); for a in "$@"; do case "$a" in --deploy|--install-deps) ;; *) ARGS+=("$a");; esac; done
mkdir -p reports
exec > >(tee reports/run.log) 2>&1                          # log completo (despliegue + pruebas)
COMPOSE="docker compose -f docker-compose.yml"
export COMPOSE_FILE_PATH="$PWD/docker-compose.yml"

$COMPOSE down -v --remove-orphans >/dev/null 2>&1          # estado conocido: sin datos previos
$COMPOSE up -d --build || { echo "No se pudo desplegar el sistema"; }   # las pruebas lo reportarán INCONCLUSO

python3 -m venv .venv >/dev/null 2>&1
# shellcheck disable=SC1091
. .venv/bin/activate
pip install -q -r requirements.txt

pytest -v --junitxml=reports/junit.xml "${ARGS[@]}"
STATUS=$?

$COMPOSE logs --no-color > reports/system-logs.txt 2>&1     # evidencia del entorno
$COMPOSE down -v --remove-orphans                            # restauración
exit "$STATUS"
