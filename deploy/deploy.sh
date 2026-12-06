#!/usr/bin/env bash
set -euo pipefail

# Idempotent Docker Compose deployment with automatic rollback on failed healthcheck.
# Required env vars: IMAGE_REF, DEPLOY_PATH
# Optional env vars: APP_ENV, APP_VERSION, WAIT_TIMEOUT

DEPLOY_PATH="${DEPLOY_PATH:?DEPLOY_PATH is required}"
IMAGE_REF="${IMAGE_REF:?IMAGE_REF is required}"
APP_ENV="${APP_ENV:-dev}"
APP_VERSION="${APP_VERSION:-unknown}"
WAIT_TIMEOUT="${WAIT_TIMEOUT:-60}"

cd "${DEPLOY_PATH}"

STATE_FILE="${DEPLOY_PATH}/.deployed-image"
ENV_FILE="${DEPLOY_PATH}/.env"
PREVIOUS_IMAGE=""

if [ -f "${STATE_FILE}" ]; then
  PREVIOUS_IMAGE="$(cat "${STATE_FILE}")"
fi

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

echo "[deploy:${APP_ENV}] Target image: ${IMAGE_REF}"
[ -n "${PREVIOUS_IMAGE}" ] && echo "[deploy:${APP_ENV}] Previous image: ${PREVIOUS_IMAGE}"

upsert_env "IMAGE_REF" "${IMAGE_REF}"
upsert_env "APP_ENV" "${APP_ENV}"
upsert_env "APP_VERSION" "${APP_VERSION}"

docker compose pull

if docker compose up -d --remove-orphans --wait --wait-timeout "${WAIT_TIMEOUT}"; then
  printf '%s\n' "${IMAGE_REF}" > "${STATE_FILE}"
  echo "[deploy:${APP_ENV}] Deployment healthy and active."
  exit 0
fi

echo "[deploy:${APP_ENV}] ERROR: Deployment failed healthcheck!" >&2
docker compose logs --tail=50 >&2 || true

if [ -n "${PREVIOUS_IMAGE}" ] && [ "${PREVIOUS_IMAGE}" != "${IMAGE_REF}" ]; then
  echo "[deploy:${APP_ENV}] Rolling back to previous image: ${PREVIOUS_IMAGE}" >&2
  upsert_env "IMAGE_REF" "${PREVIOUS_IMAGE}"
  docker compose up -d --remove-orphans --wait --wait-timeout "${WAIT_TIMEOUT}" || true
fi

exit 1
