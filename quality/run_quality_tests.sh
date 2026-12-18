#!/usr/bin/env bash
# Entrega 4: ejecuta las pruebas no funcionales. Desde la raíz del repositorio:
#   bash quality/run_quality_tests.sh [--deploy] [--teardown] qs1|qs2|qs3|qs4|qs5|qs6|all
# Variables: REPS (repeticiones, 3 por defecto), COMPOSE_FILE, BASE_BRANCH (QS-5), PYTHON.
set -u
cd "$(dirname "$0")/.."
source quality/common.sh

REPS="${REPS:-3}"
PYTHON="${PYTHON:-python3}"
DEPLOY=0; TEARDOWN=0; TARGETS=()
for a in "$@"; do case "$a" in --deploy) DEPLOY=1;; --teardown) TEARDOWN=1;; *) TARGETS+=("$a");; esac; done
[ ${#TARGETS[@]} -eq 0 ] && TARGETS=(all)
prepare_reports
STATUS=0
note() { echo; echo "=== $* ==="; }
run() { "$@" || STATUS=1; }                           # un fallo de veredicto no detiene las demás corridas
run_tee() {                                           # run_tee <archivo> <comando...>: guarda la salida y conserva el estado del comando
  local out="$1"; shift
  "$@" 2>&1 | tee "$out"
  [ "${PIPESTATUS[0]}" -eq 0 ] || STATUS=1
}

k6_run() {                                            # $1 usuarios  $2 duración  $3 nombre del reporte
  local script_dir="$PWD/quality/performance" report_dir="$PWD/$REPORTS"
  if command -v cygpath >/dev/null 2>&1; then
    script_dir="$(cygpath -m "$script_dir")"
    report_dir="$(cygpath -m "$report_dir")"
    MSYS_NO_PATHCONV=1 docker run --rm --network "$NETWORK" \
      -e BASE_URL=http://frontend:8080 -e VUS="$1" -e DURATION="$2" \
      -v "$script_dir:/scripts:ro" -v "$report_dir:/reports" \
      grafana/k6:0.55.0 run --summary-export "/reports/$3.json" /scripts/load.js
  else
    docker run --rm --network "$NETWORK" \
      -e BASE_URL=http://frontend:8080 -e VUS="$1" -e DURATION="$2" \
      -v "$script_dir:/scripts:ro" -v "$report_dir:/reports" \
      grafana/k6:0.55.0 run --summary-export "/reports/$3.json" /scripts/load.js
  fi
}

qs1() {
  note "QS-1 rendimiento (20 usuarios, 60 s)"
  for r in $(seq 1 "$REPS"); do
    if ! reset_state; then echo "ERROR: no se pudo preparar QS-1, corrida $r" >&2; STATUS=1; continue; fi
    run k6_run 20 60s "qs1_run$r"
  done
  "$PYTHON" quality/summarize.py "$REPORTS"
}

qs2() {
  note "QS-2 escalabilidad (escalones de carga, 30 s)"
  for v in 20 50 100 200 400; do
    for r in $(seq 1 "$REPS"); do
      if ! reset_state; then echo "ERROR: no se pudo preparar QS-2, ${v} VUs, corrida $r" >&2; STATUS=1; continue; fi
      ( while true; do docker stats --no-stream --format "$(date +%s),{{.Name}},{{.CPUPerc}},{{.MemUsage}}"; sleep 1; done \
          >> "$REPORTS/qs2_vus${v}_run${r}_stats.csv" ) &
      SAMPLER=$!
      run k6_run "$v" 30s "qs2_vus${v}_run$r"
      kill "$SAMPLER" 2>/dev/null; wait "$SAMPLER" 2>/dev/null
    done
  done
  "$PYTHON" quality/summarize.py "$REPORTS"
}

qs3() {
  note "QS-3 confiabilidad"
  # QS3_RESTART=no|unless-stopped cambia la política de reinicio de cartservice y redis-cart sin redesplegar
  # (línea base con "no", táctica con "unless-stopped"). QS3_TAG=base|tactica añade una etiqueta al nombre de los reportes.
  if [ -n "${QS3_RESTART:-}" ]; then
    docker update --restart="$QS3_RESTART" $(dc ps -q cartservice redis-cart) >/dev/null
  fi
  for mode in redis redis-kill redis-hardkill redis-recreate cart; do
    for r in $(seq 1 "$REPS"); do
      dc up -d cartservice redis-cart >/dev/null    # repone lo que la corrida anterior dejó caído
      if ! reset_state; then echo "ERROR: no se pudo preparar QS-3 ($mode), corrida $r" >&2; STATUS=1; continue; fi
      run_tee "$REPORTS/qs3_${QS3_TAG:+${QS3_TAG}_}${mode}_run$r.txt" "$PYTHON" quality/reliability/fault.py "$mode"
    done
  done
  if ! reset_state; then echo "ERROR: no se pudo preparar QS-4" >&2; STATUS=1; return; fi
}

qs4() {
  note "QS-4 seguridad: explotación de debilidades"
  reset_state
  for r in $(seq 1 3); do run_tee "$REPORTS/qs4_exploits_run$r.txt" bash quality/security/exploits.sh; done
  note "QS-4 candidatos: SAST (Semgrep, sobre src/)"
  docker run --rm -v "$PWD:/repo" semgrep/semgrep semgrep scan --config p/default --metrics=off \
    --json -o /repo/$REPORTS/semgrep.json /repo/src
  note "QS-4 candidatos: SCA (Trivy, imágenes y configuración)"
  for img in $(dc config --images | sort -u); do
    docker run --rm -v /var/run/docker.sock:/var/run/docker.sock aquasec/trivy:0.58.1 \
      image --severity HIGH,CRITICAL --ignore-unfixed "$img" > "$REPORTS/trivy_${img//\//_}.txt" 2>&1
  done
  docker run --rm -v "$PWD:/src" aquasec/trivy:0.58.1 config --severity HIGH,CRITICAL /src/system-test \
    > "$REPORTS/trivy_config.txt" 2>&1
  note "QS-4 candidatos: DAST (ZAP baseline, pasivo)"
  docker run --rm --network "$NETWORK" -v "$PWD/$REPORTS:/zap/wrk:rw" ghcr.io/zaproxy/zaproxy:stable \
    zap-baseline.py -t http://frontend:8080 -r zap.html -I
}

qs5() {
  note "QS-5 modificabilidad (medición del cambio ya hecho)"
  run_tee "$REPORTS/qs5_measure.txt" bash quality/change/measure_change.sh "${BASE_BRANCH:?defina BASE_BRANCH (rama o commit anterior al cambio)}"
  echo "Después ejecute la suite de la Entrega 3:  ./system-test/run_system_tests.sh"
}

qs6() {
  note "QS-6 desplegabilidad"
  for r in $(seq 1 "$REPS"); do
    if ! reset_state; then echo "ERROR: no se pudo preparar QS-6, corrida $r" >&2; STATUS=1; continue; fi
    run_tee "$REPORTS/qs6_run$r.txt" "$PYTHON" quality/change/redeploy.py
  done
}

[ "$DEPLOY" -eq 1 ] && { deploy || exit 1; }
for t in "${TARGETS[@]}"; do
  case "$t" in
    qs1) qs1;; qs2) qs2;; qs3) qs3;; qs4) qs4;; qs5) qs5;; qs6) qs6;;
    all) qs1; qs2; qs3; qs4; qs6; echo "QS-5 se ejecuta aparte: BASE_BRANCH=<rama> bash quality/run_quality_tests.sh qs5";;
    *) echo "uso: $0 [--deploy] [--teardown] qs1|qs2|qs3|qs4|qs5|qs6|all"; exit 2;;
  esac
done
[ "$TEARDOWN" -eq 1 ] && dc down -v --remove-orphans
exit "$STATUS"
