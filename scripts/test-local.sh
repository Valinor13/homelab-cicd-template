#!/usr/bin/env bash
set -euo pipefail

# Cross-platform (macOS / Linux / WSL) local verification script.
# Usage:
#   ./scripts/test-local.sh
#   ./scripts/test-local.sh --keep-running
#   PORT=9090 ./scripts/test-local.sh --keep-running

PORT="${PORT:-8080}"
HEALTH_PATH="${HEALTH_PATH:-/healthz}"
KEEP_RUNNING="false"

for arg in "$@"; do
  case "$arg" in
    --keep-running|-k)
      KEEP_RUNNING="true"
      ;;
  esac
done

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
cd "${REPO_ROOT}"

cleanup_on_error() {
  echo "LOCAL TEST FAILED" >&2
  docker compose -f compose.yml -f compose.dev.yml logs --tail=30 >&2 || true
  docker compose -f compose.yml -f compose.dev.yml down >/dev/null 2>&1 || true
  exit 1
}
trap cleanup_on_error ERR

echo "=== 1/4: Checking architecture governance collateral ==="
for file in "docs/architecture/STATUS.md" "docs/architecture/requirements.md"; do
  if [ ! -f "$file" ]; then
    echo "Missing required architecture collateral file: $file" >&2
    exit 1
  fi
done
echo "  OK: Architecture STATUS.md and requirements.md present."

echo ""
echo "=== 2/4: Validating Docker Compose config ==="
docker compose -f compose.yml config -q
echo "  OK: compose.yml is valid."

echo ""
echo "=== 3/4: Running containerized unit tests (--target test) ==="
docker build --target test .
echo "  OK: Containerized unit tests passed."

echo ""
echo "=== 4/4: Starting hardened container and probing ${HEALTH_PATH} ==="
SHORT_SHA="$(git rev-parse --short HEAD 2>/dev/null || echo 'local-dev')"
EVAL_TIME="$(date -u '+%Y-%m-%d %H:%M UTC')"

export APP_PORT="${PORT}"
export SEC_BUILD_SHA="${SHORT_SHA}"
export SEC_EVAL_TIMESTAMP="${EVAL_TIME}"
export SEC_ARCH_STATE="pass"
export SEC_ARCH_STATUS="STATUS.md & requirements.md verified locally"
export SEC_TESTS_STATE="pass"
export SEC_TESTS_STATUS="Compose valid + Docker --target test passed"

docker compose -f compose.yml -f compose.dev.yml up -d --build --wait

URL="http://127.0.0.1:${PORT}${HEALTH_PATH}"
RESPONSE="$(curl -fsS "$URL")"
echo "  OK: ${URL} returned:"
echo "  ${RESPONSE}"

if [ "$KEEP_RUNNING" = "true" ]; then
  echo ""
  echo "App is running for your hands-on testing at: http://localhost:${PORT}"
  echo "Stop it anytime with: docker compose -f compose.yml -f compose.dev.yml down"
else
  echo ""
  echo "Cleaning up test container..."
  docker compose -f compose.yml -f compose.dev.yml down
  echo "=== ALL LOCAL CHECKS PASSED ==="
fi
