#!/usr/bin/env bash
# Self-contained tests for deploy/deploy.sh using a fake `docker` on PATH.
# Usage: bash scripts/test-deploy.sh
set -uo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEPLOY_SCRIPT="${REPO_ROOT}/deploy/deploy.sh"
FAILED_CASES=0

# Per-case state, set by new_case.
CASE_DIR=""
DEPLOY_DIR=""
FAKE_BIN=""
DOCKER_LOG=""
FAIL_UPS_FILE=""
EXIT_CODE=0

new_case() {
  CASE_DIR="$(mktemp -d)"
  DEPLOY_DIR="${CASE_DIR}/deploy"
  FAKE_BIN="${CASE_DIR}/bin"
  DOCKER_LOG="${CASE_DIR}/docker.log"
  FAIL_UPS_FILE="${CASE_DIR}/fail-ups"
  mkdir -p "${DEPLOY_DIR}" "${FAKE_BIN}"
  : > "${DOCKER_LOG}"
  echo 0 > "${FAIL_UPS_FILE}"
  cat > "${FAKE_BIN}/docker" <<'FAKE'
#!/usr/bin/env bash
echo "$*" >> "${FAKE_DOCKER_LOG}"
if [ "${1:-}" = "compose" ] && [ "${2:-}" = "up" ]; then
  remaining="$(cat "${FAKE_FAIL_UPS_FILE}")"
  if [ "${remaining}" -gt 0 ]; then
    echo $((remaining - 1)) > "${FAKE_FAIL_UPS_FILE}"
    exit 1
  fi
fi
exit 0
FAKE
  chmod +x "${FAKE_BIN}/docker"
}

# fail_next_ups N: the next N `compose up` calls fail.
fail_next_ups() { echo "$1" > "${FAIL_UPS_FILE}"; }

# run_deploy [VAR=value ...]: runs deploy.sh with a clean ref environment plus the given vars.
run_deploy() {
  EXIT_CODE=0
  env -u IMAGE_REF -u IMAGE_REFS_FILE \
    PATH="${FAKE_BIN}:${PATH}" FAKE_DOCKER_LOG="${DOCKER_LOG}" FAKE_FAIL_UPS_FILE="${FAIL_UPS_FILE}" \
    DEPLOY_PATH="${DEPLOY_DIR}" WAIT_TIMEOUT=5 "$@" \
    bash "${DEPLOY_SCRIPT}" > "${CASE_DIR}/out.log" 2>&1 || EXIT_CODE=$?
}

up_count() { grep -c '^compose up' "${DOCKER_LOG}" || true; }

# check <description> <condition-exit-status>
check() {
  if [ "$2" -ne 0 ]; then
    echo "  assertion failed: $1"
    CASE_OK=0
  fi
}

# expect <description> <command...>: records a failure unless the command succeeds.
expect() {
  local description="$1"
  shift
  "$@" || {
    echo "  assertion failed: ${description}"
    CASE_OK=0
  }
}

has_line() { grep -qxF -- "$2" "$1"; }
lacks_line() { ! grep -qxF -- "$2" "$1" 2>/dev/null; }

finish_case() {
  if [ "${CASE_OK}" -eq 1 ]; then
    echo "PASS $1"
  else
    echo "FAIL $1"
    sed 's/^/    | /' "${CASE_DIR}/out.log"
    FAILED_CASES=$((FAILED_CASES + 1))
  fi
  rm -rf "${CASE_DIR}"
}

begin_case() { new_case; CASE_OK=1; }

# 1
begin_case
run_deploy IMAGE_REF=reg/app@sha256:aaa APP_ENV=test APP_VERSION=1.0.0
expect "exit 0" [ "${EXIT_CODE}" -eq 0 ]
has_line "${DEPLOY_DIR}/.env" "IMAGE_REF=reg/app@sha256:aaa"; check ".env has IMAGE_REF" $?
has_line "${DEPLOY_DIR}/.env" "APP_VERSION=1.0.0"; check ".env has APP_VERSION" $?
has_line "${DEPLOY_DIR}/.deployed-image" "IMAGE_REF=reg/app@sha256:aaa"; check "state has IMAGE_REF" $?
finish_case "1 single ref first deploy"

# 2
begin_case
echo "reg/app@sha256:old" > "${DEPLOY_DIR}/.deployed-image"
fail_next_ups 1
run_deploy IMAGE_REF=reg/app@sha256:new
expect "exit 1" [ "${EXIT_CODE}" -eq 1 ]
has_line "${DEPLOY_DIR}/.env" "IMAGE_REF=reg/app@sha256:old"; check ".env restored to legacy ref" $?
expect "second up called" [ "$(up_count)" -eq 2 ]
expect "state unchanged" [ "$(cat "${DEPLOY_DIR}/.deployed-image")" = "reg/app@sha256:old" ]
finish_case "2 legacy state rollback"

# 3
begin_case
printf 'IMAGE_REF_API=reg/api@sha256:a1\nIMAGE_REF_WEB=reg/web@sha256:w1\n' > "${CASE_DIR}/refs"
run_deploy IMAGE_REFS_FILE="${CASE_DIR}/refs"
expect "exit 0" [ "${EXIT_CODE}" -eq 0 ]
has_line "${DEPLOY_DIR}/.env" "IMAGE_REF_API=reg/api@sha256:a1"; check ".env api" $?
has_line "${DEPLOY_DIR}/.env" "IMAGE_REF_WEB=reg/web@sha256:w1"; check ".env web" $?
has_line "${DEPLOY_DIR}/.deployed-image" "IMAGE_REF_API=reg/api@sha256:a1"; check "state api" $?
has_line "${DEPLOY_DIR}/.deployed-image" "IMAGE_REF_WEB=reg/web@sha256:w1"; check "state web" $?
finish_case "3 refs file success"

# 4
begin_case
printf 'IMAGE_REF_API=reg/api@sha256:a1\nIMAGE_REF_WEB=reg/web@sha256:w1\n' > "${DEPLOY_DIR}/.deployed-image"
printf 'IMAGE_REF_API=reg/api@sha256:a2\nIMAGE_REF_WEB=reg/web@sha256:w2\n' > "${CASE_DIR}/refs"
fail_next_ups 1
run_deploy IMAGE_REFS_FILE="${CASE_DIR}/refs"
expect "exit 1" [ "${EXIT_CODE}" -eq 1 ]
has_line "${DEPLOY_DIR}/.env" "IMAGE_REF_API=reg/api@sha256:a1"; check "api rolled back" $?
has_line "${DEPLOY_DIR}/.env" "IMAGE_REF_WEB=reg/web@sha256:w1"; check "web rolled back" $?
has_line "${DEPLOY_DIR}/.deployed-image" "IMAGE_REF_API=reg/api@sha256:a1"; check "state unchanged" $?
expect "second up called" [ "$(up_count)" -eq 2 ]
finish_case "4 refs file atomic rollback"

# 5
begin_case
printf 'IMAGE_REF_API=reg/api@sha256:a1\nFOO=bar\n' > "${CASE_DIR}/refs"
run_deploy IMAGE_REFS_FILE="${CASE_DIR}/refs"
expect "exit 2" [ "${EXIT_CODE}" -eq 2 ]
expect ".env absent" [ ! -e "${DEPLOY_DIR}/.env" ]
expect "docker never called" [ ! -s "${DOCKER_LOG}" ]
expect "line number reported" grep -q "line 2" "${CASE_DIR}/out.log"
finish_case "5 invalid line rejected"

# 6
begin_case
run_deploy
expect "nonzero exit" [ "${EXIT_CODE}" -ne 0 ]
expect "docker never called" [ ! -s "${DOCKER_LOG}" ]
finish_case "6 neither variable set"

# 7
begin_case
printf 'IMAGE_REF_API=reg/api@sha256:a1\n' > "${CASE_DIR}/refs"
run_deploy IMAGE_REFS_FILE="${CASE_DIR}/refs" IMAGE_REF=reg/app@sha256:single
expect "exit 0" [ "${EXIT_CODE}" -eq 0 ]
has_line "${DEPLOY_DIR}/.env" "IMAGE_REF_API=reg/api@sha256:a1"; check ".env has file key" $?
lacks_line "${DEPLOY_DIR}/.env" "IMAGE_REF=reg/app@sha256:single"; check ".env lacks IMAGE_REF value" $?
finish_case "7 file wins over IMAGE_REF"

# 8
begin_case
printf 'IMAGE_REF_API=reg/api@sha256:a1\n' > "${DEPLOY_DIR}/.deployed-image"
printf 'IMAGE_REF_API=reg/api@sha256:a2\nIMAGE_REF_NEW=reg/new@sha256:n1\n' > "${CASE_DIR}/refs"
fail_next_ups 1
run_deploy IMAGE_REFS_FILE="${CASE_DIR}/refs"
expect "exit 1" [ "${EXIT_CODE}" -eq 1 ]
has_line "${DEPLOY_DIR}/.env" "IMAGE_REF_API=reg/api@sha256:a1"; check "api restored" $?
has_line "${DEPLOY_DIR}/.env" "IMAGE_REF_NEW=reg/new@sha256:n1"; check "new key keeps new value" $?
finish_case "8 new key survives rollback"

# 9
begin_case
fail_next_ups 1
run_deploy IMAGE_REF=reg/app@sha256:aaa
expect "exit 1" [ "${EXIT_CODE}" -eq 1 ]
expect "only one up" [ "$(up_count)" -eq 1 ]
expect "no state file" [ ! -e "${DEPLOY_DIR}/.deployed-image" ]
finish_case "9 failure without previous state"

if [ "${FAILED_CASES}" -ne 0 ]; then
  echo "${FAILED_CASES} case(s) failed"
  exit 1
fi
echo "all cases passed"
