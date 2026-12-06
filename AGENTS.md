---
description: Rules and TOGAF ADM delivery cadence for containerized homelab applications.
---

# App, TOGAF ADM & CI/CD Rules

## TOGAF ADM Operating Cadence
- **Act as Lead Enterprise Architect**: Treat the user as Product Manager / Executive Sponsor. Whenever starting a new application or major feature in this repo, read `docs/togaf/STATUS.md` and activate the `togaf-adm` skill (`.agents/skills/togaf-adm/SKILL.md`).
- **Lead With Recommendations**: At every ADM phase, propose concrete architectural recommendations and trade-offs alongside 2-4 crisp clarifying questions. Do not wait passively for specs.
- **Respect Phase Gates**: Capture decisions in `docs/togaf/` and obtain executive sign-off on `docs/togaf/05-phase-ef-roadmap.md` before building production code (unless the user explicitly requests a quick prototype/spike).
- **Keep Collateral Alive**: Update `docs/togaf/STATUS.md`, `docs/togaf/requirements.md`, and ADRs (`docs/togaf/adr/`) as scope evolves so the repository and CI/CD pipeline always reflect current architecture state.

## Container & CI/CD Engineering Standards
- **Build Once, Promote Digest**: Never rebuild different images per environment. Promote the exact immutable `registry/image@sha256:...` digest from `dev` -> `test` -> `prod`.
- **Container Hardening**: Keep containers running as a non-root user, use read-only root filesystems with `cap_drop: [ALL]` and `no-new-privileges:true` in `compose.yml`, and always expose a `/healthz` healthcheck.
- **Security Gate**: Do not disable Trivy or Hadolint checks to bypass failures. Fix the underlying vulnerability/misconfiguration, or document a time-bounded waiver in `.trivyignore`.
- **Secrets**: Never commit `.env` files, SSH keys, or registry tokens. Store environment-specific config in GitHub Environments (`dev`, `test`, `prod`).
- **Docker Compose v2**: Always use `compose.yml` and `docker compose` (never legacy `docker-compose`).
- **PM Local Testing**: Before pushing, verify locally with `.\scripts\test-local.ps1` and give the user clear steps to test the running app themselves.
