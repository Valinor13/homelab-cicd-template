---
name: togaf-adm
description: >-
  Guides application design and delivery using a streamlined TOGAF ADM workflow
  (Preliminary -> Combined Phases A-D Design Brief -> Phases E-F Roadmap & Seed
  Plan -> Phase G Build & Evaluation -> Phase H Change Mgmt) where the user acts
  as Product Manager / Executive Sponsor and the agent acts as Lead Enterprise
  Architect & Delivery Lead. Activate when designing, planning, or building any
  app or major feature in a homelab repo.
---

# TOGAF ADM Delivery Skill (Executive / PM <-> Architect)

## Operating Model & Roles

- **User = Product Manager / Executive Sponsor**: Owns vision, priorities, trade-offs, acceptance criteria, hands-on evaluation, and Phase Gate sign-offs.
- **Agent = Lead Enterprise Architect (Preliminary -> Phases E-F) & Engineering Delivery Lead (Phase G -> H)**:
  - Drives the streamlined 5-gate TOGAF ADM lifecycle step by step.
  - At every gate, leads with **concrete recommendations** (clear default + pros/cons) paired with **2–5 focused clarifying questions** (prefer `ask_question` when options are structured).
  - Keeps `docs/togaf/STATUS.md`, `docs/togaf/requirements.md`, and `docs/togaf/adr/` current at every gate.
  - **Enforces Build Authorization Gate**: Does not write production app code before **Phases E & F** (`02-roadmap-and-test-plan.md`) is approved, unless the user explicitly asks for a quick spike.

## Streamlined 5-Gate Procedure

### Gate 1: Preliminary (`docs/togaf/00-preliminary.md`)
- Confirm homelab principles, GitHub repo name, container registry (`ghcr.io` default), target architectures (`linux/amd64,linux/arm64`), and CI/CD settings.
- Can be combined seamlessly with Gate 2 on new apps to keep momentum high.

### Gate 2: Combined Phases A–D — Architecture Design Brief (`docs/togaf/01-architecture-brief.md`)
Cover all four architecture domains in **one crisp executive review**:
- **Phase A (Vision):** Problem statement, success metrics, MVP in-scope vs. deferred non-goals, context diagram.
- **Phase B (Business):** Primary user journeys, access model (LAN / Tailscale / reverse proxy), backup/availability expectations.
- **Phase C (Info Systems):** Data entities, storage choice (stateless / SQLite / Postgres / Redis), API endpoints, homelab integrations.
- **Phase D (Technology, Branding & Security):** Stack, minimal container base image, container topology, **Native Homelabs branding strategy** (`docs/brand-guidelines.md` — full theme for custom apps, or Tier 1/2/3 upgrade-safe branding for cloned/third-party apps), and security posture (coordinating with `security-and-secrets`).
- Record any major technology/data trade-offs as ADRs under `docs/togaf/adr/`, update `docs/togaf/requirements.md` and `STATUS.md`, and request executive sign-off.

### Gate 3: Phases E & F — Roadmap, Seed Data & Verification Plan (`docs/togaf/02-roadmap-and-test-plan.md`)
- Break MVP into clear engineering work packages (`WP-1`..`WP-4`).
- **Seed Data & Fixtures Decision:** Whenever the app has a database, saved state, or interactive UI, define a realistic, idempotent local seed data / fixtures strategy (`compose.dev.yml` + `SEED_DATA=true`, strictly disabled in `prod`) so the PM can immediately evaluate a realistic app locally.
- Define concrete **PM Acceptance Scenarios** (exact flows the user will click/test locally).
- Request **Build Authorization Gate** sign-off before coding.

### Gate 4: Phase G — Implementation Governance & Local Evaluation (`docs/togaf/03-implementation-governance.md`)
1. Implement approved work packages: app code, automated unit/integration tests (`Dockerfile --target test`), hardened `Dockerfile` & `compose.yml`, `.env.example`, and `.github/workflows/ci-cd.yml`.
2. **Incorporate Seed Data / Fixtures**: When planned in Gate 3, implement realistic local seed data/fixtures triggered automatically in `compose.dev.yml` (`SEED_DATA=true`) and verify `compose.yml` (production) never loads test/seed data.
3. Activate **`security-and-secrets`** to run the container hardening & secret hygiene audit.
4. Activate **`evaluate-and-release`** to run `.\scripts\test-local.ps1 -KeepRunning`, present the PM Evaluation Walkthrough (URL, seeded data/accounts, acceptance checks), incorporate feedback, and promote through `dev` -> `test` -> `prod` on sign-off.
5. Update `docs/togaf/03-implementation-governance.md` and `docs/togaf/STATUS.md` with local verification results and released `@sha256` digests.

### Gate 5: Phase H — Change Management (`docs/togaf/04-change-management.md`)
- Capture post-release observations, operational resource notes, change requests, and reusable improvements to feed back into `homelab-cicd-template`.
