# syntax=docker/dockerfile:1.7

# --- Base stage ---
FROM python:3.13-alpine AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /srv/app

# Patch Alpine OS packages and create a dedicated non-root user and group
RUN apk upgrade --no-cache \
    && addgroup -S -g 10001 appgroup \
    && adduser -S -u 10001 -G appgroup -h /srv/app -s /sbin/nologin appuser

COPY --chown=appuser:appgroup app/ ./app/

# --- Test stage (used by CI via --target test) ---
FROM base AS test
USER appuser
RUN python -m unittest discover -s app -v

# --- Runtime stage ---
FROM base AS runtime

# Remove unused packaging tooling (pip/ensurepip/setuptools) to minimize CVE surface in runtime
RUN rm -rf /usr/local/lib/python*/site-packages/pip* \
           /usr/local/lib/python*/site-packages/setuptools* \
           /usr/local/lib/python*/site-packages/wheel* \
           /usr/local/lib/python*/ensurepip \
           /usr/local/bin/pip*

ARG APP_VERSION=0.1.0-dev
ARG SEC_BUILD_SHA=local-dev
ARG SEC_EVAL_TIMESTAMP=local-runtime
ARG SEC_TESTS_STATE=info
ARG SEC_TESTS_STATUS="Verified on build (--target test)"
ARG SEC_TOGAF_STATE=info
ARG SEC_TOGAF_STATUS="STATUS.md & requirements.md present"
ARG SEC_SAST_STATE=pending
ARG SEC_SAST_STATUS="CI Gate (Semgrep OWASP Top 10 on push/PR)"
ARG SEC_TRIVY_STATE=pending
ARG SEC_TRIVY_STATUS="CI Gate (0 Critical / 0 High policy)"
ARG SEC_ZAP_STATE=pending
ARG SEC_ZAP_STATUS="CI Gate (OWASP ZAP fails on High/Medium)"

ENV APP_VERSION=${APP_VERSION} \
    SEC_BUILD_SHA=${SEC_BUILD_SHA} \
    SEC_EVAL_TIMESTAMP=${SEC_EVAL_TIMESTAMP} \
    SEC_TESTS_STATE=${SEC_TESTS_STATE} \
    SEC_TESTS_STATUS=${SEC_TESTS_STATUS} \
    SEC_TOGAF_STATE=${SEC_TOGAF_STATE} \
    SEC_TOGAF_STATUS=${SEC_TOGAF_STATUS} \
    SEC_SAST_STATE=${SEC_SAST_STATE} \
    SEC_SAST_STATUS=${SEC_SAST_STATUS} \
    SEC_TRIVY_STATE=${SEC_TRIVY_STATE} \
    SEC_TRIVY_STATUS=${SEC_TRIVY_STATUS} \
    SEC_ZAP_STATE=${SEC_ZAP_STATE} \
    SEC_ZAP_STATUS=${SEC_ZAP_STATUS} \
    PORT=8080

EXPOSE 8080
USER appuser

HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/healthz', timeout=2)"]

CMD ["python", "-m", "app.server"]
