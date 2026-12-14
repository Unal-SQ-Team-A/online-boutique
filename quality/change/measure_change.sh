#!/usr/bin/env bash
# QS-5: mide el costo de un cambio ya hecho en el repositorio (prueba de modificación).
# Uso (desde la raíz del repo):  bash quality/change/measure_change.sh <rama-o-commit-base>
# Veredicto: PASS solo si el único componente de src/ modificado es currencyservice.
BASE_REF="${1:?uso: measure_change.sh <rama-o-commit-base>}"
FILES=$(git diff --name-only "$BASE_REF"...HEAD; git diff --name-only; git ls-files --others --exclude-standard)
FILES=$(echo "$FILES" | sort -u | grep -v '^$' | grep -v -e '^quality/' -e '^documents/' -e '^docs/')

echo "== Archivos modificados (sin quality/ ni documentos) =="; echo "$FILES"
echo; echo "== Resumen de líneas =="; git diff --shortstat "$BASE_REF"
echo; echo "== Componentes de src/ modificados =="
COMPONENTS=$(echo "$FILES" | awk -F/ '$1=="src"{print $2}' | sort -u)
echo "$COMPONENTS"
echo; echo "== Otros archivos fuera de src/ =="; echo "$FILES" | grep -v '^src/' || echo "(ninguno)"
echo; echo "== Archivos de prueba modificados =="; echo "$FILES" | grep -i -e test -e spec || echo "(ninguno)"

if [ "$COMPONENTS" = "currencyservice" ]; then echo; echo "QS-5: PASS"; exit 0; fi
echo; echo "QS-5: FAIL (se esperaba solo currencyservice)"; exit 1
