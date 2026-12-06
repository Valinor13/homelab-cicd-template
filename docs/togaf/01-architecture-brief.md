# Phases A–D: Architecture Design Brief

- **Status:** `Not Started`
- **Covers:** Phase A (Vision) + Phase B (Business) + Phase C (Data & Application) + Phase D (Technology & Security)

---

## 1. Architecture Vision (Phase A)
- **Problem Statement:** What homelab or personal need does this app solve?
- **Success Metrics:** How will we know v0.1.0 succeeded?
- **MVP Scope (In):**
  - ...
- **Non-Goals (Deferred):**
  - ...

```mermaid
flowchart LR
    User["User / Client"] --> App["This Application"]
    App --> Ext["External / Homelab Services"]
```

---

## 2. User Journeys & Operational Needs (Phase B)
- **Primary User Journeys:**
  1. `<Journey 1: Trigger -> Steps -> Outcome>`
  2. `<Journey 2: Trigger -> Steps -> Outcome>`
- **Access & Availability:** (e.g., LAN / Tailscale / Reverse Proxy, uptime expectation)
- **Backup Expectation:** (Stateless vs. daily volume/DB backup)

---

## 3. Data, APIs & Integrations (Phase C)
- **Core Data Entities & Storage:** (e.g., Stateless, SQLite volume, PostgreSQL, Redis)
- **Key Interfaces / Endpoints:** (`/healthz`, UI routes, REST/webhook endpoints)
- **Integrations With Other Homelab Apps:** (none / specific app APIs)

---

## 4. Technology, Containers, Branding & Security (Phase D)
- **Stack & Base Image:** (Language, framework, minimal base image — or upstream third-party image)
- **Container Topology & Ports:** (Single container vs. app + DB sidecar; exposed ports; volumes)
- **Target Architectures:** `linux/amd64,linux/arm64`
- **Native Homelabs Branding Plan (see `docs/brand-guidelines.md`):**
  - **App Origin:** `Custom Build` | `Cloned / Third-Party Homelab App`
  - **Branding Tier:** `Full Native Theme` | `Tier 1 (Mounted Logo/CSS)` | `Tier 2 (SSO/Proxy/Dashboard Portal)` | `Tier 3 (Wrapper/Fork via ADR)`
- **Security & Network Exposure Posture (managed via `security-and-secrets` skill):**
  - Non-root user, `read_only: true` (where compatible), `cap_drop: [ALL]`, `no-new-privileges:true`
  - Strict HTTP security headers (zero-`unsafe-inline` CSP, `X-Frame-Options: DENY`, `nosniff`, hidden server banner)
  - Network exposure: LAN-only / `tailscale serve` (private tailnet HTTPS + ACL tag) / reverse proxy (no `tailscale funnel` without ADR)
  - Automated security gates: Semgrep SAST + Trivy FS/Image + OWASP ZAP Baseline DAST (fails on High/Medium) + optional ZAP Full Active Scan on `test`
  - Secrets stored in GitHub Environments (`dev`, `test`, `prod`) and host `.env` only

---

## Executive Gate Sign-Off (Phases A–D)
- [ ] Vision, journeys, data/API design, and tech/security architecture approved
