#!/usr/bin/env bash
set -euo pipefail

# Idempotent Docker Compose deployment with atomic rollback on failed healthcheck.
#
# Required env vars:
#   DEPLOY_PATH       Directory holding the compose project, .env and .deployed-image.
#   IMAGE_REFS_FILE   Path to a file of KEY=ref lines (KEY is IMAGE_REF or IMAGE_REF_<NAME>), or
#   IMAGE_REF         A single image ref, treated as a set of one line: IMAGE_REF=<value>.
#                     One of the two is required. If both are set, IMAGE_REFS_FILE wins.
# Optional env vars: APP_ENV (default dev), APP_VERSION (default unknown), WAIT_TIMEOUT (default 60),
#   DEPLOY_FILES_SHA  Hash of the shipped deploy files. When non-empty it must match ^[0-9a-f]{64}$
#                     (otherwise exit 2 before any change). When valid it is upserted into .env next
#                     to APP_ENV and APP_VERSION so a manual `docker compose up` on the host sees the
#                     same value. When empty or unset, .env is left untouched. It is NOT rolled back.
#
# Every non-blank line of the set must match ^IMAGE_REF(_[A-Z0-9_]+)?=[A-Za-z0-9._/:@-]+$ and the
# set must not be empty; otherwise the script exits 2 before touching .env or calling docker.
#
# State: ${DEPLOY_PATH}/.deployed-image holds the last healthy set as KEY=ref lines, except that a
# set of exactly one IMAGE_REF key is written as the bare ref (the legacy format an old deploy.sh
# can still read). A state file with a single non-blank line containing no "=" is read as
# IMAGE_REF=<line>.
#
# On success the whole new set is written to the state file. On failure every key of the
# previous set is restored in .env and `up` runs again (keys only in the new set keep their new
# value), the state file is left untouched, and the script exits 1.
#
# The previous set is validated like the new one. If the state file is invalid, the script prints a
# WARNING, ignores it, and deploys with rollback disabled (it never exits for this reason).
#
# Compose project name: compose ranks a COMPOSE_PROJECT_NAME in .env above the compose file's
# top-level name:, and renaming a running project orphans its containers and collides on their
# published ports. So the script sets COMPOSE_PROJECT_NAME only on a first deploy (no state file),
# when .env has no COMPOSE_PROJECT_NAME= line and ${DEPLOY_PATH}/compose.yml has no top-level name:
# line. The value is <basename of DEPLOY_PATH>-<APP_ENV>, lowercased, with every character outside
# [a-z0-9_-] replaced by "-". When a state file exists and .env has no COMPOSE_PROJECT_NAME, the
# script only logs a NOTICE: an existing deployment is never renamed.
#
# The script unsets IMAGE_REFS_FILE and every IMAGE_REF* variable from its own environment before
# calling docker: compose gives shell variables precedence over .env, so a leaked IMAGE_REF* would
# make the rollback `up` re-apply the failing ref.

IMAGE_REFS_FILE="${IMAGE_REFS_FILE:-}"
IMAGE_REF="${IMAGE_REF:-}"
DEPLOY_PATH="${DEPLOY_PATH:?DEPLOY_PATH is required}"
APP_ENV="${APP_ENV:-dev}"
APP_VERSION="${APP_VERSION:-unknown}"
WAIT_TIMEOUT="${WAIT_TIMEOUT:-60}"
DEPLOY_FILES_SHA="${DEPLOY_FILES_SHA:-}"

REF_LINE_PATTERN='^IMAGE_REF(_[A-Z0-9_]+)?=[A-Za-z0-9._/:@-]+$'
BLANK_LINE_PATTERN='^[[:space:]]*$'

# Reads KEY=ref lines from stdin, validates each, prints the non-blank lines to stdout.
# Exits 2 (via the caller) with the offending line number on stderr when a line is invalid.
validate_ref_lines() {
  local line line_number=0
  while IFS= read -r line || [ -n "${line}" ]; do
    line_number=$((line_number + 1))
    if [[ "${line}" =~ ${BLANK_LINE_PATTERN} ]]; then
      continue
    fi
    if ! [[ "${line}" =~ ${REF_LINE_PATTERN} ]]; then
      echo "[deploy:${APP_ENV}] ERROR: invalid image ref at line ${line_number}: expected IMAGE_REF[_NAME]=<ref> with a ref made only of A-Za-z0-9._/:@-, got: ${line}" >&2
      return 2
    fi
    printf '%s\n' "${line}"
  done
}

if [ -n "${IMAGE_REFS_FILE}" ]; then
  if [ ! -f "${IMAGE_REFS_FILE}" ]; then
    echo "[deploy:${APP_ENV}] ERROR: IMAGE_REFS_FILE is not a file: ${IMAGE_REFS_FILE}" >&2
    exit 2
  fi
  NEW_SET="$(validate_ref_lines < "${IMAGE_REFS_FILE}")" || exit 2
elif [ -n "${IMAGE_REF}" ]; then
  NEW_SET="$(printf 'IMAGE_REF=%s\n' "${IMAGE_REF}" | validate_ref_lines)" || exit 2
else
  echo "[deploy:${APP_ENV}] ERROR: set IMAGE_REFS_FILE or IMAGE_REF" >&2
  exit 2
fi

if [ -z "${NEW_SET}" ]; then
  echo "[deploy:${APP_ENV}] ERROR: the image set is empty" >&2
  exit 2
fi

if [ -n "${DEPLOY_FILES_SHA}" ] && ! [[ "${DEPLOY_FILES_SHA}" =~ ^[0-9a-f]{64}$ ]]; then
  echo "[deploy:${APP_ENV}] ERROR: DEPLOY_FILES_SHA must be 64 lowercase hex characters, got: ${DEPLOY_FILES_SHA}" >&2
  exit 2
fi

cd "${DEPLOY_PATH}"

STATE_FILE="${DEPLOY_PATH}/.deployed-image"
ENV_FILE="${DEPLOY_PATH}/.env"
PREVIOUS_SET=""

if [ -f "${STATE_FILE}" ]; then
  PREVIOUS_SET="$(grep -v -E "${BLANK_LINE_PATTERN}" "${STATE_FILE}" || true)"
  if [ -n "${PREVIOUS_SET}" ] && [[ "${PREVIOUS_SET}" != *=* ]] && [[ "${PREVIOUS_SET}" != *$'\n'* ]]; then
    PREVIOUS_SET="IMAGE_REF=${PREVIOUS_SET}"
  fi
  if [ -n "${PREVIOUS_SET}" ] && ! PREVIOUS_SET="$(printf '%s\n' "${PREVIOUS_SET}" | validate_ref_lines 2>/dev/null)"; then
    echo "[deploy:${APP_ENV}] WARNING: ignoring invalid state file ${STATE_FILE}; rollback is disabled for this deploy" >&2
    PREVIOUS_SET=""
  fi
fi

# Removes IMAGE_REFS_FILE and every IMAGE_REF* variable from the environment so `.env` alone decides.
unset_ref_variables() {
  local name
  unset IMAGE_REFS_FILE
  for name in ${!IMAGE_REF@}; do
    unset "${name}"
  done
}

upsert_env() {
  local key="$1"
  local val="$2"
  touch "${ENV_FILE}"
  if grep -q "^${key}=" "${ENV_FILE}"; then
    sed -i.bak "s|^${key}=.*|${key}=${val}|" "${ENV_FILE}"
    rm -f "${ENV_FILE}.bak"
  else
    printf '%s=%s\n' "${key}" "${val}" >> "${ENV_FILE}"
  fi
}

upsert_env_set() {
  local ref_set="$1" line
  while IFS= read -r line; do
    upsert_env "${line%%=*}" "${line#*=}"
  done <<< "${ref_set}"
}

sorted_lines() {
  printf '%s\n' "$1" | sort
}

echo "[deploy:${APP_ENV}] Target images:"
printf '  %s\n' "${NEW_SET}"
if [ -n "${PREVIOUS_SET}" ]; then
  echo "[deploy:${APP_ENV}] Previous images:"
  printf '  %s\n' "${PREVIOUS_SET}"
fi

# Prints the compose project name derived from the directory name and the environment.
derive_project_name() {
  printf '%s-%s' "$(basename "${DEPLOY_PATH}")" "${APP_ENV}" | tr '[:upper:]' '[:lower:]' | sed 's/[^a-z0-9_-]/-/g'
}

if ! grep -q '^COMPOSE_PROJECT_NAME=' "${ENV_FILE}" 2>/dev/null \
  && ! grep -qE '^name:' "${DEPLOY_PATH}/compose.yml" 2>/dev/null; then
  if [ -f "${STATE_FILE}" ]; then
    echo "[deploy:${APP_ENV}] NOTICE: the compose project name follows the directory name; environments sharing a host should set COMPOSE_PROJECT_NAME in .env (a running stack keeps its current name until that is done)"
  else
    PROJECT_NAME="$(derive_project_name)"
    upsert_env "COMPOSE_PROJECT_NAME" "${PROJECT_NAME}"
    echo "[deploy:${APP_ENV}] Compose project name set to ${PROJECT_NAME}"
  fi
fi

upsert_env_set "${NEW_SET}"
upsert_env "APP_ENV" "${APP_ENV}"
upsert_env "APP_VERSION" "${APP_VERSION}"
if [ -n "${DEPLOY_FILES_SHA}" ]; then
  upsert_env "DEPLOY_FILES_SHA" "${DEPLOY_FILES_SHA}"
fi

unset_ref_variables

docker compose pull

if docker compose up -d --remove-orphans --wait --wait-timeout "${WAIT_TIMEOUT}"; then
  if [[ "${NEW_SET}" == IMAGE_REF=* ]] && [[ "${NEW_SET}" != *$'\n'* ]]; then
    printf '%s\n' "${NEW_SET#IMAGE_REF=}" > "${STATE_FILE}"
  else
    printf '%s\n' "${NEW_SET}" > "${STATE_FILE}"
  fi
  echo "[deploy:${APP_ENV}] Deployment healthy and active."
  exit 0
fi

echo "[deploy:${APP_ENV}] ERROR: Deployment failed healthcheck!" >&2
docker compose logs --tail=50 >&2 || true

if [ -n "${PREVIOUS_SET}" ] && [ "$(sorted_lines "${PREVIOUS_SET}")" != "$(sorted_lines "${NEW_SET}")" ]; then
  echo "[deploy:${APP_ENV}] Rolling back to previous images" >&2
  upsert_env_set "${PREVIOUS_SET}"
  docker compose up -d --remove-orphans --wait --wait-timeout "${WAIT_TIMEOUT}" || true
fi

exit 1
