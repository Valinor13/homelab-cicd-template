# Gate 1: Architecture Principles & Baseline Setup

- **Status:** `Not Started`
- **Owner:** Executive Sponsor & Lead Architect

## Architecture Principles
1. **Container-First Portability**: Runs locally on Windows Docker Desktop and deploys cleanly to Linux homelab hosts (`amd64` / `arm64`).
2. **Secure by Default**: Non-root runtime, read-only root filesystem, least-privilege capabilities, zero secrets in Git, Trivy + Hadolint security gates.
3. **Build Once, Promote Digest**: Immutable `@sha256` promotion across `dev` -> `test` -> `prod`.
4. **Loose Coupling**: One GitHub repo per app; integrate across homelab services via explicit APIs, queues, or Docker networks.
5. **Zero Machine or User Hardcoding**: Never hardcode local OS paths, personal names, hostnames, or LAN IPs into source, scripts, or docs—every repo must build and run cleanly on a brand-new machine or for another developer.

## Repository & Pipeline Configuration
- **GitHub Repo:** `<owner>/<repo>`
- **Container Registry:** `ghcr.io` *(or custom override)*
- **Target Platforms:** `linux/amd64,linux/arm64`
- **Environments Enabled:** `dev`, `test`, `prod`

## Sign-Off
- [ ] Principles & baseline repo config approved by Executive Sponsor
