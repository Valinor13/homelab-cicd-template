# syntax=docker/dockerfile:1.7

# --- Base stage ---
FROM python:3.13-alpine AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /srv/app

# Create a dedicated non-root user and group
RUN addgroup -S -g 10001 appgroup \
    && adduser -S -u 10001 -G appgroup -h /srv/app -s /sbin/nologin appuser

COPY --chown=appuser:appgroup app/ ./app/

# --- Test stage (used by CI via --target test) ---
FROM base AS test
USER appuser
RUN python -m unittest discover -s app -v

# --- Runtime stage ---
FROM base AS runtime

ARG APP_VERSION=0.1.0-dev
ENV APP_VERSION=${APP_VERSION} \
    PORT=8080

EXPOSE 8080
USER appuser

HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/healthz', timeout=2)" || exit 1

CMD ["python", "-m", "app.server"]
