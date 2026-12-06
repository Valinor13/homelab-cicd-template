# Phase G: Implementation Governance & Local Evaluation

- **Status:** `Not Started`

## Architecture & Security Compliance Checklist
- [ ] Approved requirements in [requirements.md](./requirements.md) implemented & tested
- [ ] Seed data / local fixtures wired into `compose.dev.yml` (if applicable) and strictly disabled in `prod`
- [ ] Security review completed via `security-and-secrets` skill (non-root, hardened compose, zero committed secrets)
- [ ] Major trade-offs captured in [adr/](./adr/)

## Local Verification & PM Walkthrough Evidence
- **Automated Verification (`.\scripts\test-local.ps1`):** Pending
- **Seed Data Loaded & Verified:** Pending / N/A
- **PM Hands-On Walkthrough Completed:** Pending

## CI/CD Promotion Record
- **PR Check Run (Trivy + Hadolint + Tests):**
- **Dev Digest (`@sha256`):**
- **Test Digest (`@sha256`):**
- **Prod Release Tag, Approval & Digest:**

## Executive Gate Sign-Off (Release Authorization)
- [ ] Implementation tested by PM and approved for release promotion
