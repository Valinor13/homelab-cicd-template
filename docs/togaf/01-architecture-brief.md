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

## 4. Technology, Containers & Security (Phase D)
- **Stack & Base Image:** (Language, framework, minimal base image)
- **Container Topology & Ports:** (Single container vs. app + DB sidecar; exposed ports; volumes)
- **Target Architectures:** `linux/amd64,linux/arm64`
- **Security Posture (managed via `security-and-secrets` skill):**
  - Non-root user, `read_only: true` (where compatible), `cap_drop: [ALL]`, `no-new-privileges:true`
  - Auth model (LAN-trusted / reverse-proxy auth / app login)
  - Secrets stored in GitHub Environments (`dev`, `test`, `prod`) and host `.env` only

---

## Executive Gate Sign-Off (Phases A–D)
- [ ] Vision, journeys, data/API design, and tech/security architecture approved
