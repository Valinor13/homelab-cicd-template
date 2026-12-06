---
name: security-and-secrets
description: >-
  Manages security hardening, secret hygiene, container registry credentials,
  per-environment SSH deploy keys, and Trivy/Hadolint CVE triage for homelab
  app repos. Use automatically before Phase G handoff, when wiring new deploy
  hosts or registries, or whenever the user asks to review security or manage
  secrets.
---

# Security & Secrets Management Skill

Own the security posture continuously as we build and ship—so the user never has to handle raw keys, guess hardening flags, or leave secrets in files.

## Core Security Guardrails (Always Enforce)
- **Never commit secrets**: `.env`, private SSH keys, API tokens, passwords, and certs must never enter Git, Docker build contexts (`.dockerignore`), or hardcoded strings.
- **Never disable security gates**: Do not turn off Trivy or Hadolint to get a green build. Fix root causes first; use time-bounded waivers in `.trivyignore` only with executive sign-off.
- **Least privilege everywhere**: Non-root container user, `read_only: true` (with explicit `tmpfs`/volumes for writable dirs), `cap_drop: [ALL]`, `security_opt: [no-new-privileges:true]`, minimal base images, and scoped per-environment deploy keys.

## Workflow 1: Pre-Handoff Hardening & Secret Audit (Phase G)
Run this checklist before handing an app over for PM evaluation or pushing to GitHub:
1. **Secret Hygiene**: Scan staged/working files for hardcoded secrets, verify `.env` is gitignored, and confirm `.env.example` contains only safe placeholders.
2. **Dockerfile Hardening**: Verify multi-stage build, non-root `USER`, minimal base image, explicit `HEALTHCHECK`, pinned versions for stateful dependencies, and `.dockerignore` excluding `.env`, `.git`, `docs/`, `scripts/`.
3. **Compose Hardening**: Verify `compose.yml` sets `read_only: true` (or documents why a writable path is needed), `cap_drop: [ALL]`, `no-new-privileges:true`, log rotation (`max-size: 10m`, `max-file: 3`), and that **seed data is strictly isolated to `compose.dev.yml`** (never enabled in `compose.yml`).
4. Report a concise **Security Readiness Summary** (`Pass` / `Action Needed`) to the user.

## Workflow 2: Configure Custom Container Registry (Optional)
- Default `ghcr.io` uses GitHub's ephemeral `GITHUB_TOKEN`—**zero secrets required**.
- If an app overrides `registry` in `.github/workflows/ci-cd.yml` (e.g., `docker.io` or a LAN registry):
  1. Instruct the user to create a least-privilege push-only access token in their registry.
  2. Store credentials directly via GitHub CLI without writing them to disk:
     ```powershell
     gh secret set REGISTRY_USERNAME --repo <owner>/<repo>
     gh secret set REGISTRY_PASSWORD --repo <owner>/<repo>
     ```

## Workflow 3: Onboard a Homelab Deploy Host (`dev` / `test` / `prod`)
When the user is ready to connect an environment to a Linux Docker host:
1. Ensure the `dev`, `test`, and `prod` GitHub Environments exist (run `scripts/setup-environments.ps1 -Repo <owner>/<repo>` — enables `prod` Required Reviewer approval by default for GitHub Pro).
2. Generate a dedicated ED25519 deploy keypair in a temporary directory (`ssh-keygen -t ed25519 -N "" -C "gha-<app>-<env>" -f "<temp>\deploy_key"`).
3. Upload the private key straight to the GitHub Environment (`Get-Content "<temp>\deploy_key" -Raw | gh secret set SSH_PRIVATE_KEY --repo <owner>/<repo> --env <env>`).
4. **Immediately delete the temporary private key file** from disk after confirming upload; hand the user only the single `.pub` line to add to the homelab host's `~/.ssh/authorized_keys`.
5. Set environment variables (`DEPLOY_HOST`, `DEPLOY_USER`, `DEPLOY_PATH`, optional `DEPLOY_PORT`, `APP_URL`, and `SSH_KNOWN_HOSTS` from `ssh-keyscan`) via `gh variable set --repo <owner>/<repo> --env <env>`.

## Workflow 4: Trivy / Hadolint Failure Triage
When CI flags a vulnerability or lint error:
1. Inspect the failing GitHub Actions run (`gh run view <id> --log-failed`).
2. **Preferred fix**: Upgrade the base image tag, OS package, or app dependency and re-test locally.
3. **If no upstream fix exists** (and risk is acceptable for homelab context): Draft a time-bounded entry for `.trivyignore`:
   ```text
   CVE-YYYY-NNNNN exp:YYYY-MM-DD  # Upstream fix pending; mitigated by <control>
   ```
   Present the CVE severity, exposure, mitigation, and expiry date to the user for executive approval before committing.
