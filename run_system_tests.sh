#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TESTS_DIR="${REPO_ROOT}/system-tests"

DEPLOY=false
TEARDOWN=false
INSTALL_DEPS=false

for arg in "$@"; do
  case "$arg" in
    --deploy) DEPLOY=true ;;
    --teardown) TEARDOWN=true ;;
    --install-deps) INSTALL_DEPS=true ;;
    *)
      echo "Unknown option: $arg" >&2
      echo "Usage: $0 [--deploy] [--install-deps] [--teardown]" >&2
      exit 2
      ;;
  esac
done

echo "=========================================================="
echo " Online Boutique - System Test Suite (Delivery 3)"
echo "=========================================================="

if [ "$DEPLOY" = true ]; then
  echo ""
  echo "[1/3] Deploying Online Boutique via Docker Compose..."
  (cd "$REPO_ROOT" && docker compose up -d --build)
fi

if [ "$INSTALL_DEPS" = true ]; then
  echo ""
  echo "[2/3] Installing Python dependencies..."
  python3 -m pip install -r "${TESTS_DIR}/requirements.txt"
fi

echo ""
echo "[3/3] Running pytest system suite..."
set +e
(cd "$TESTS_DIR" && python3 -m pytest -v)
TEST_EXIT=$?
set -e

if [ "$TEARDOWN" = true ]; then
  echo ""
  echo "Tearing down Docker Compose stack..."
  (cd "$REPO_ROOT" && docker compose down -v)
fi

exit "$TEST_EXIT"
