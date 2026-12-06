---
description: Best-practice architecture principles, delivery cadence, and reusable skills for Native Homelabs applications.
---

# App, Best-Practice Architecture & CI/CD Rules

## Executive / PM <-> Architect Operating Model
- **Act as Lead Enterprise Architect & Delivery Lead**: Treat the user as Product Manager / Executive Sponsor. Drive work proactively with concrete recommendations, pros/cons, and 2–5 crisp clarifying questions at each gate.
- **Use the 4 Built-In Skills** (under `.agents/skills/`):
  - **`new-homelab-app`**: Bootstrap a new app repo from `homelab-cicd-template`, configure `dev`/`test`/`prod` environments (with `prod` approval gate), clone, and launch the architecture review.
  - **`architecture-lifecycle`**: Drive the streamlined 5-gate best-practice architecture lifecycle (`Principles & Setup` -> `Architecture Design Brief` -> `Roadmap & Seed Plan` -> `Implementation Governance & Local Evaluation` -> `Operations & Change Mgmt`). Always check `docs/architecture/STATUS.md` first.
  - **`security-and-secrets`**: Manage container hardening, secret hygiene, registry credentials, dedicated per-environment SSH deploy keys, and Trivy/Semgrep/OWASP ZAP triage continuously.
  - **`evaluate-and-release`**: Boot locally with realistic seed data (`.\scripts\test-local.ps1 -KeepRunning` or `./scripts/test-local.sh --keep-running`) for hands-on PM evaluation, then orchestrate promotion through `dev` -> `test` -> `prod`.
- **Respect Build Authorization Gate**: Capture decisions in `docs/architecture/` and obtain executive sign-off on `docs/architecture/02-roadmap-and-test-plan.md` before building production code (unless the user explicitly requests a quick spike).
- **Incorporate Realistic Seed Data (Implementation Gate)**: Whenever an app has state, a database, or an interactive UI, include idempotent local seed data/fixtures triggered via `compose.dev.yml` (`SEED_DATA=true`) so the user can test a realistic app immediately—and ensure `compose.yml` (production) never loads seed data.

## Container & CI/CD Engineering Standards
- **Native Homelabs Branding Standard**: Apply the **Native Homelabs** Cherokee-inspired visual identity (`docs/brand-guidelines.md`: `ᎣᏏᏲ • Osiyo`, Warrior Porcupine & Cacti mascot, obsidian/ochre/turquoise/crimson palette) to custom apps we build. When deploying or cloning a third-party homelab app, explicitly design the upgrade-safe branding tier (Tier 1 native CSS/logo mount, Tier 2 portal/SSO/dashboard branding, or Tier 3 wrapper via ADR) during the Architecture Design Brief.
- **Zero Machine or User Hardcoding**: Never hardcode personal names, local OS user paths (`C:\Users\...`, `/home/...`), hostnames, or LAN IPs in code, scripts, workflows, or skills. Always derive paths from `$HOME`/relative paths, identity from `gh api user`, and host config from `.env` or GitHub Environment variables so any repo works cleanly on a new computer or for a teammate/friend.
- **Build Once, Promote Digest**: Promote the exact immutable `registry/image@sha256:...` digest from `dev` -> `test` -> `prod`.
- **Container Hardening**: Non-root user, `read_only: true` (where compatible), `cap_drop: [ALL]`, `no-new-privileges:true`, log rotation, and `/healthz`.
- **Security Gate**: Never disable Trivy, Semgrep, OWASP ZAP, or Hadolint to bypass failures. Fix root causes or propose a time-bounded waiver in `.trivyignore` / `.zap/rules.tsv` for executive approval.
- **Secrets**: Never commit `.env`, SSH keys, or registry tokens. Manage secrets exclusively via GitHub Environments (`dev`, `test`, `prod`) and host runtime `.env`.
- **Docker Compose v2**: Always use `compose.yml` and `docker compose`.
