#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RUN_MUTATIONS="${1:-}"

echo "=========================================================="
echo " Online Boutique - Integration Test Suite (Delivery 2)"
echo "=========================================================="

docker info --format "{{.ServerVersion}}" >/dev/null

expect_mutation_failure() {
  local name="$1"
  local directory="$2"
  local environment="$3"
  local test_name="$4"
  local output

  if output="$(cd "${directory}" && env "${environment}=1" go test -v -run "${test_name}" ./... 2>&1)"; then
    printf '%s\n' "${output}"
    echo "ERROR: ${name} was not detected" >&2
    exit 1
  fi

  printf '%s\n' "${output}"
  if ! grep -Fq -- "--- FAIL: ${test_name}" <<<"${output}"; then
    echo "ERROR: ${name} failed for a reason other than the expected test assertion" >&2
    exit 1
  fi
  echo "   [KILLED] ${name} detected."
}

echo ""
echo "[1/4] S1: cartservice (.NET) <-> Redis (Testcontainers)"
dotnet test "${SCRIPT_DIR}/s1_cart_redis/s1_cart_redis.csproj" --verbosity normal

echo ""
echo "[2/4] S2: checkoutservice (Go) <-> shippingservice (Go)"
(cd "${SCRIPT_DIR}/s2_checkout_shipping" && go test -v ./...)

echo ""
echo "[3/4] S3: Consumer-Driven Contract (frontend <-> recommendationservice)"
(cd "${SCRIPT_DIR}/s3_contract/consumer" && go test -v ./...)
python3 -m pytest -v "${SCRIPT_DIR}/s3_contract/provider/test_recommendation_provider_contract.py"

echo ""
echo "[4/4] S4: Business Flow (frontend -> cartservice -> Redis)"
(cd "${SCRIPT_DIR}/s4_flow" && go test -v ./...)

if [[ "${RUN_MUTATIONS}" == "--run-mutation-experiments" ]]; then
  echo ""
  echo "=========================================================="
  echo " Running Section 3.5 Controlled Mutation Experiments"
  echo "=========================================================="

  echo "-> EXP-MUT-01 (Interface Drift)..."
  expect_mutation_failure "EXP-MUT-01" \
    "${SCRIPT_DIR}/s3_contract/consumer" \
    MUTATE_INTERFACE_DRIFT \
    TestEXP_MUT_01_InterfaceDriftExperiment

  echo "-> EXP-MUT-02 (Duplicate Data)..."
  expect_mutation_failure "EXP-MUT-02" \
    "${SCRIPT_DIR}/s3_contract/consumer" \
    MUTATE_DUPLICATE_RECOMMENDATION \
    TestEXP_MUT_02_DuplicateDataExperiment

  echo "-> EXP-MUT-03 (Timeout Mismatch)..."
  expect_mutation_failure "EXP-MUT-03" \
    "${SCRIPT_DIR}/s2_checkout_shipping" \
    MUTATE_TIMEOUT_MISMATCH \
    TestEXP_MUT_03_TimeoutMismatchExperiment
fi

echo ""
echo "ALL INTEGRATION SUITES PASSED SUCCESSFULLY."
