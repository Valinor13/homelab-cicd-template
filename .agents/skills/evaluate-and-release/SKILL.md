---
name: evaluate-and-release
description: >-
  Runs local verification with seed data so the user can test an application
  hands-on, captures evaluation feedback, and orchestrates Git/GitHub promotion
  through dev (develop), test (main), and prod (v*.*.* tag + approval gate).
  Use when an app is ready for PM testing or release promotion.
---

# Evaluate & Release Skill (Local PM Walkthrough -> dev -> test -> prod)

Handle all Docker build/run commands, Git branching/tagging, and GitHub Actions monitoring so the user can focus on testing the running app and deciding when to promote it.

## Part A: Local PM Evaluation Walkthrough

1. **Run One-Command Verification (Keep Live for Hands-On Testing)**:
   - Execute `.\scripts\test-local.ps1 -KeepRunning` (requires `BypassSandbox: true` on Windows so Docker Desktop is reachable from both tests and the user's browser).
   - Confirm:
     - Architecture governance collateral (`docs/architecture/STATUS.md`, `requirements.md`) present
     - `compose.yml` valid
     - Containerized unit tests (`--target test`) passed
     - Hardened container reached `Healthy` and `/healthz` returned `200 OK`
     - Local seed data / fixtures loaded (when applicable)
2. **Present the PM Evaluation Card**:
   Give the user a concise, actionable test card:
   - **Live URL:** `http://localhost:<port>` (and `/healthz`)
   - **Seeded Sample Data / Test Accounts:** What realistic data is pre-loaded for them to try
   - **Acceptance Checks (from `docs/architecture/02-roadmap-and-test-plan.md`):** 3–5 concrete things to click/verify
   - Ask: *"Test it out and tell me what needs tweaking—or say **'promote to dev'** (or **'promote to test'** / **'release vX.Y.Z'**) when you're ready to ship!"*
3. **Iterate or Clean Up**:
   - If the user requests changes, apply them, re-run `.\scripts\test-local.ps1 -KeepRunning`, and re-verify.
   - Once approved, stop the local container (`docker compose -f compose.yml -f compose.dev.yml down`) unless the user wants to keep it running.

## Part B: Controlled Promotion (`dev` -> `test` -> `prod`)

Always run a quick **`security-and-secrets`** pre-flight check (clean `git status`, no `.env` staged, `docs/architecture/STATUS.md` updated) before pushing.

### Promote to `dev` (`develop` branch)
1. Ensure branch `develop` exists (`git checkout -B develop`), commit approved changes cleanly, and push (`git push -u origin develop`).
2. Watch the GitHub Actions run (`gh run list --limit 3` / `gh run watch`) and report back:
   - Stage 1 (Architecture Governance + Trivy FS + Semgrep SAST + Hadolint + Unit Tests)
   - Stage 2 (Trivy Image Gate + Multi-Arch Push + SBOM/Attestation + `@sha256` digest)
   - Stage 3 (`dev` deploy status or clean skip note if host not wired yet)

### Promote to `test` (`main` branch)
1. Open a Pull Request from `develop` -> `main` (`gh pr create --base main --head develop --fill`) so PR checks run cleanly, or merge into `main` once the user approves.
2. Monitor the `main` workflow run and report the promoted `@sha256` digest and `test` deploy status.

### Release to `prod` (`v*.*.*` tag + GitHub Pro Approval Gate)
1. Confirm the semver version with the user (e.g., `v0.1.0` or `v1.0.0`).
2. Create and push an annotated tag on `main`:
   ```powershell
   git checkout main
   git pull origin main
   git tag -a v0.1.0 -m "Release v0.1.0"
   git push origin v0.1.0
   ```
3. Fetch the triggered workflow run URL (`gh run list --limit 1 --json url`) and notify the user:
   - *"Pipeline is running—once `dev` and `test` pass, open `<run-url>` and click **Review deployments -> Approve and deploy** for `prod`."*
4. After release completes, update `docs/architecture/03-implementation-governance.md` and `docs/architecture/STATUS.md` with the final release tag and immutable `@sha256` digest.
