#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RUN_MUTATIONS="${1:-}"

echo "=========================================================="
echo " Online Boutique - Integration Test Suite (Delivery 2)"
echo "=========================================================="

docker info --format "{{.ServerVersion}}" >/dev/null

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
  if (cd "${SCRIPT_DIR}/s3_contract/consumer" && MUTATE_INTERFACE_DRIFT=1 go test -v -run TestEXP_MUT_01_InterfaceDriftExperiment ./...); then
    echo "ERROR: EXP-MUT-01 was not detected" >&2
    exit 1
  fi
  echo "   [KILLED] EXP-MUT-01 detected."

  echo "-> EXP-MUT-02 (Data Boundary)..."
  if (cd "${SCRIPT_DIR}/s3_contract/consumer" && MUTATE_DATA_BOUNDARY=1 go test -v -run TestEXP_MUT_02_DataBoundaryExperiment ./...); then
    echo "ERROR: EXP-MUT-02 was not detected" >&2
    exit 1
  fi
  echo "   [KILLED] EXP-MUT-02 detected."

  echo "-> EXP-MUT-03 (Timeout Mismatch)..."
  if (cd "${SCRIPT_DIR}/s2_checkout_shipping" && MUTATE_TIMEOUT_MISMATCH=1 go test -v -run TestEXP_MUT_03_TimeoutMismatchExperiment ./...); then
    echo "ERROR: EXP-MUT-03 was not detected" >&2
    exit 1
  fi
  echo "   [KILLED] EXP-MUT-03 detected."
fi

echo ""
echo "ALL INTEGRATION SUITES PASSED SUCCESSFULLY."
