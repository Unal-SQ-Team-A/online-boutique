#!/usr/bin/env bash
# QS-5, ensayo "después de la táctica": agregar PEN y medir el cambio.
# Requisitos: estar en test/project-delivery-4 con la táctica commiteada y
# currencyservice y frontend desplegados con ella.
# Uso: bash quality/change/qs5_despues.sh
# No usa "set -e": la suite de la entrega 3 y qs5 pueden terminar con código distinto de cero.

BASE=test/project-delivery-4
BRANCH=qs5/despues
export FRONTEND_PORT=8090 BASE_URL=http://localhost:8090

cd "$(git rev-parse --show-toplevel)" || exit 1
DC="docker compose -f system-test/docker-compose.yml"
OUT=quality/reports/qs5_despues
mkdir -p "$OUT"
exec > >(tee "$OUT/ensayo.log") 2>&1

wait_up() {
  for i in $(seq 1 90); do
    curl -sf -o /dev/null "$BASE_URL/" && return 0
    sleep 1
  done
  echo "AVISO: la tienda no respondió en 90 s"; return 1
}
count_cur() { curl -s "$BASE_URL/" | grep -c "$1"; }
timed() {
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
[ -f src/currencyservice/data/offered_currencies.json ] || { echo "ERROR: falta la táctica (offered_currencies.json)"; exit 1; }
git checkout -b "$BRANCH" || exit 1

echo "== 1. Estado base (con la táctica desplegada) =="
$DC up -d
wait_up
BASE_COUNT=$(count_cur PEN)
echo "PEN en la tienda (base): $BASE_COUNT"
T0=$(date +%s)

echo "== 2. Cambio: PEN en currencyservice (tasa y alta como ofrecida) =="
sed -i 's/"ZAR": "16.0583"/"ZAR": "16.0583",\n  "PEN": "3.8"/' src/currencyservice/data/currency_conversion.json
sed -i 's/"TRY"$/"TRY",\n  "PEN"/' src/currencyservice/data/offered_currencies.json
grep -q '"PEN"' src/currencyservice/data/currency_conversion.json || { echo "ERROR: no se agregó la tasa"; exit 1; }
grep -q '"PEN"' src/currencyservice/data/offered_currencies.json || { echo "ERROR: no se agregó el alta"; exit 1; }
git diff --stat
( cd src/currencyservice && { [ -d node_modules ] || npm ci --silent; } && npm test 2>&1 | tail -n 15 ); NPM_RC=${PIPESTATUS[0]}
timed "despliegue currencyservice" $DC up -d --build currencyservice
wait_up
C1=$(count_cur PEN)
echo "PEN en la tienda tras el cambio: $C1 (esperado > 0)"

echo "== 3. Suite de la entrega 3 =="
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

echo "== 4. Commit y veredicto =="
git add src quality
git commit -q -m "QS-5 después: agregar PEN solo en currencyservice"
BASE_BRANCH=$BASE bash quality/run_quality_tests.sh qs5 > "$OUT/qs5_veredicto.txt" 2>&1
QS5_RC=$?
cat "$OUT/qs5_veredicto.txt"
git add quality
git commit -q -m "QS-5 después: evidencia final (ensayo y veredicto)"

echo
echo "================ RESUMEN DEL ENSAYO ================"
echo "grep PEN: base=$BASE_COUNT, tras el cambio=$C1"
echo "npm test (currencyservice): rc=$NPM_RC"
echo "suite entrega 3: rc=$SUITE_RC"
echo "tiempo total: $ELAPSED s"
echo "veredicto qs5: rc=$QS5_RC"
echo "líneas de src:"; git diff --shortstat $BASE -- src
echo "archivos cambiados:"; git diff --name-only $BASE | grep -v '^quality/'
echo "archivos de prueba cambiados:"; git diff --name-only $BASE | grep -v '^quality/' | grep -i -E 'test|spec' || echo "  ninguno"
echo "Rama actual: $BRANCH"
