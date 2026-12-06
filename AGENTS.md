---
description: Rules for containerized homelab applications built from homelab-cicd-template.
---

# App & CI/CD Rules

- **Build Once, Promote Digest**: Never rebuild different images per environment. Promote the exact immutable `registry/image@sha256:...` digest from `dev` -> `test` -> `prod`.
- **Container Hardening**: Keep containers running as a non-root user, use read-only root filesystems with `cap_drop: [ALL]` and `no-new-privileges:true` in `compose.yml`, and always expose a `/healthz` healthcheck.
- **Security Gate**: Do not disable Trivy or Hadolint checks to bypass failures. Fix the underlying vulnerability/misconfiguration, or document a time-bounded waiver in `.trivyignore`.
- **Secrets**: Never commit `.env` files, SSH keys, or registry tokens. Store environment-specific config in GitHub Environments (`dev`, `test`, `prod`).
- **Docker Compose v2**: Always use `compose.yml` and `docker compose` (never legacy `docker-compose`).
