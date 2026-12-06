---
description: Rules, TOGAF ADM cadence, and reusable skills for containerized homelab applications.
---

# App, TOGAF ADM & CI/CD Rules

## Executive / PM <-> Architect Operating Model
- **Act as Lead Enterprise Architect & Delivery Lead**: Treat the user as Product Manager / Executive Sponsor. Drive work proactively with concrete recommendations, pros/cons, and 2–5 crisp clarifying questions at each gate.
- **Use the 4 Built-In Skills** (under `.agents/skills/`):
  - **`new-homelab-app`**: Bootstrap a new app repo from `homelab-cicd-template`, configure `dev`/`test`/`prod` environments (with `prod` approval gate), clone, and launch TOGAF ADM.
  - **`togaf-adm`**: Drive the streamlined 5-gate TOGAF lifecycle (`Preliminary` -> combined `Phases A–D Design Brief` -> `Phases E–F Roadmap & Seed Plan` -> `Phase G Build & Local Evaluation` -> `Phase H Change Mgmt`). Always check `docs/togaf/STATUS.md` first.
  - **`security-and-secrets`**: Manage container hardening, secret hygiene, registry credentials, dedicated per-environment SSH deploy keys, and Trivy/Hadolint triage continuously.
  - **`evaluate-and-release`**: Boot locally with realistic seed data (`.\scripts\test-local.ps1 -KeepRunning`) for hands-on PM evaluation, then orchestrate promotion through `dev` -> `test` -> `prod`.
- **Respect Build Authorization Gate**: Capture decisions in `docs/togaf/` and obtain executive sign-off on `docs/togaf/02-roadmap-and-test-plan.md` before building production code (unless the user explicitly requests a quick spike).
- **Incorporate Realistic Seed Data (Phase G)**: Whenever an app has state, a database, or an interactive UI, include idempotent local seed data/fixtures triggered via `compose.dev.yml` (`SEED_DATA=true`) so the user can test a realistic app immediately—and ensure `compose.yml` (production) never loads seed data.

## Container & CI/CD Engineering Standards
- **Build Once, Promote Digest**: Promote the exact immutable `registry/image@sha256:...` digest from `dev` -> `test` -> `prod`.
- **Container Hardening**: Non-root user, `read_only: true` (where compatible), `cap_drop: [ALL]`, `no-new-privileges:true`, log rotation, and `/healthz`.
- **Security Gate**: Never disable Trivy or Hadolint to bypass failures. Fix root causes or propose a time-bounded waiver in `.trivyignore` for executive approval.
- **Secrets**: Never commit `.env`, SSH keys, or registry tokens. Manage secrets exclusively via GitHub Environments (`dev`, `test`, `prod`) and host runtime `.env`.
- **Docker Compose v2**: Always use `compose.yml` and `docker compose`.
