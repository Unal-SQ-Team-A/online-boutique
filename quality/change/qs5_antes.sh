#!/usr/bin/env bash
# QS-5, ensayo "antes de la táctica": agregar COP y medir el cambio.
# Uso: bash quality/change/qs5_antes.sh
# No usa "set -e": la suite de la entrega 3 y qs5 terminan con código distinto de cero a propósito.

BASE=test/project-delivery-4
BRANCH=qs5/antes
export FRONTEND_PORT=8090 BASE_URL=http://localhost:8090

cd "$(git rev-parse --show-toplevel)" || exit 1
DC="docker compose -f system-test/docker-compose.yml"
OUT=quality/reports/qs5_antes
mkdir -p "$OUT"
exec > >(tee "$OUT/ensayo.log") 2>&1

wait_up() {  # espera hasta 90 s a que la tienda responda
  for i in $(seq 1 90); do
    curl -sf -o /dev/null "$BASE_URL/" && return 0
    sleep 1
  done
  echo "AVISO: la tienda no respondió en 90 s"; return 1
}
count_cop() { curl -s "$BASE_URL/" | grep -c COP; }
timed() {  # timed <etiqueta> <comando...>: imprime los segundos
  local label=$1; shift
  local t=$(date +%s)
  "$@"; local rc=$?
  echo "TIEMPO[$label]: $(( $(date +%s) - t )) s (rc=$rc)"
  return $rc
}

echo "== 0. Comprobaciones =="
git checkout -- system-test/reports 2>/dev/null
[ "$(git rev-parse --abbrev-ref HEAD)" = "$BASE" ] || { echo "ERROR: debes estar en $BASE"; exit 1; }
[ -z "$(git status --porcelain --untracked-files=no)" ] || { echo "ERROR: hay cambios sin commit"; git status --short; exit 1; }
git checkout -b "$BRANCH" || exit 1

echo "== 1. Estado base =="
$DC up -d
wait_up
BASE_COUNT=$(count_cop)
echo "COP en la tienda (base): $BASE_COUNT"
T0=$(date +%s)

echo "== 2. Intento 1: tasa en currencyservice =="
sed -i 's/"ZAR": "16.0583"/"ZAR": "16.0583",\n  "COP": "4500.0"/' src/currencyservice/data/currency_conversion.json
grep -q '"COP"' src/currencyservice/data/currency_conversion.json || { echo "ERROR: no se pudo agregar COP"; exit 1; }
git diff --stat
( cd src/currencyservice && { [ -d node_modules ] || npm ci --silent; } && npm test 2>&1 | tail -n 15 ); NPM_RC=${PIPESTATUS[0]}
timed "despliegue currencyservice" $DC up -d --build currencyservice
wait_up
C1=$(count_cop)
echo "COP en la tienda tras el intento 1: $C1 (esperado 0)"

echo "== 3. Intento 2: lista permitida en frontend =="
grep -q '"TRY": true,' src/frontend/main.go || { echo "ERROR: formato inesperado de whitelistedCurrencies"; grep -n -A8 whitelistedCurrencies src/frontend/main.go; exit 1; }
sed -i 's/"TRY": true,/"TRY": true,\n\t"COP": true,/' src/frontend/main.go
git diff --stat
timed "despliegue frontend" $DC up -d --build frontend
wait_up
C2=$(count_cop)
echo "COP en la tienda tras el intento 2: $C2 (esperado > 0)"

echo "== 4. Suite de la entrega 3 =="
./system-test/run_system_tests.sh > "$OUT/suite_stdout.txt" 2>&1
SUITE_RC=$?
cp system-test/reports/junit.xml system-test/reports/run.log system-test/reports/system-logs.txt "$OUT/" 2>/dev/null
git checkout -- system-test/reports
python3 - "$OUT/junit.xml" <<'EOF'
import sys, xml.etree.ElementTree as ET
r = ET.parse(sys.argv[1]).getroot()
cases = list(r.iter("testcase"))
bad = [c for c in cases if c.find("failure") is not None or c.find("error") is not None]
print(f"SUITE: {len(cases)} pruebas, {len(cases)-len(bad)} pasan, {len(bad)} fallan")
for c in bad: print("  FALLA:", c.get("name"))
EOF
ELAPSED=$(( $(date +%s) - T0 ))
echo "TIEMPO TOTAL del cambio (incluye suite): $ELAPSED s"

echo "== 5. Commit y veredicto =="
git add src quality
git commit -q -m "QS-5 antes: agregar COP (currencyservice y frontend)"
BASE_BRANCH=$BASE bash quality/run_quality_tests.sh qs5 > "$OUT/qs5_veredicto.txt" 2>&1
QS5_RC=$?
cat "$OUT/qs5_veredicto.txt"

echo
echo "================ RESUMEN DEL ENSAYO ================"
echo "grep COP: base=$BASE_COUNT, intento1=$C1, intento2=$C2"
echo "npm test (currencyservice): rc=$NPM_RC"
echo "suite entrega 3: rc=$SUITE_RC"
echo "tiempo total: $ELAPSED s"
echo "veredicto qs5: rc=$QS5_RC"
git diff --shortstat $BASE
echo "archivos cambiados:"; git diff --name-only $BASE | grep -v '^quality/'
echo "archivos de prueba cambiados:"; git diff --name-only $BASE | grep -v '^quality/' | grep -i -E 'test|spec' || echo "  ninguno"
echo "Rama actual: $BRANCH (no vuelvas a $BASE hasta definir la táctica)"
