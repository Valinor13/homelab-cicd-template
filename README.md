# Native Homelabs CI/CD Pipeline Template

A reusable, security-first **GitHub Actions CI/CD template** and **GitHub Template Repository** for containerized homelab applications.

Each app lives in its own GitHub repository, inherits a hardened Docker + Compose baseline and an integrated **Best-Practice Architecture Lifecycle** (`.agents/skills/architecture-lifecycle/` + `docs/architecture/`), and calls the central reusable workflow (`reusable-container-cicd.yml`) with per-app settings for registry, image name, CPU architectures, tests, SAST/DAST security gates, and **`dev` → `test` → `prod`** promotion.

> See [docs/pipeline-architecture.md](./docs/pipeline-architecture.md) for full architecture, sequence, and governance diagrams, and [docs/brand-guidelines.md](./docs/brand-guidelines.md) for Native Homelabs branding standards.

## Pipeline Architecture

```mermaid
flowchart LR
    A["1. Quality & Lint\nTrivy FS Secret/Misconfig\nHadolint + Compose Check\nUnit Tests"] --> B["2. Build & Security Gate\nBuild Once\nTrivy Image Scan + SARIF\nMulti-Arch Push + SBOM + Attestation"]
    B -->|"develop / main / v*"| C["3. Deploy Dev\nImmutable @sha256\nHealthcheck + Rollback"]
    C -->|"main / v*"| D["4. Promote Test\nSame @sha256 Digest\nSmoke Test"]
    D -->|"v*.*.* tag or Manual Approval"| E["5. Release Prod\nSame @sha256 Digest\nGitHub Release"]
```

### Promotion Rules
| Trigger | Lint & Tests | Build & Trivy Gate | Push Image | Dev | Test | Prod |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Pull Request (`develop`/`main`) | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ |
| Push to `develop` | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ |
| Push to `main` | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ |
| Tag `v*.*.*` (e.g., `v1.0.0`) | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ (+ Release) |
| Manual (`workflow_dispatch`) | ✅ | ✅ | ✅ | Selectable (`dev`, `test`, or `prod`) | | |

---

## Creating a New App Repo From This Template

Once this template repo is published on GitHub (and marked as a Template Repository), spin up a new app repo, bootstrap its `dev`/`test`/`prod` environments, and clone it in **one command**:

```powershell
.\scripts\new-app.ps1 -AppName "my-new-app"
```

Or manually via `gh`:

```powershell
gh repo create my-new-app --template porcupinecactus/homelab-cicd-template --private --clone
cd my-new-app
```

Then open the cloned folder in **Antigravity IDE**—Antigravity automatically discovers `AGENTS.md` and the 4 reusable skills in `.agents/skills/`:

| Skill | What You Ask Antigravity | What It Handles For You |
| :--- | :--- | :--- |
| **`new-homelab-app`** | *"Start a new homelab app called X"* | Creates GitHub repo from template, sets up `dev`/`test`/`prod` (`prod` Required Reviewer on by default), clones locally, kicks off architecture review |
| **`architecture-lifecycle`** | *"Let's design this app / advance to the next gate"* | Leads with recommendations + clarifying questions across Principles → Design Brief → Roadmap & Seed Plan → Implementation & Evaluation → Operations & Change Mgmt |
| **`security-and-secrets`** | *"Audit security / onboard a deploy host / triage Trivy"* | Hardening audit, secret hygiene, dedicated ED25519 deploy keys via `gh secret set`, registry creds, and governed CVE waivers |
| **`evaluate-and-release`** | *"Let me test this locally / promote to dev, test, or prod"* | Boots locally with seed data (`test-local.ps1 -KeepRunning`) + PM test checklist, then drives Git/GitHub promotion & tracks `@sha256` digests |

> **Note:** Keep `homelab-cicd-template` **public** on a personal GitHub account so private app repos can call its reusable workflow (`workflow_call`). Never put secrets in this template repo.

### Customize Your App Pipeline
Edit `.github/workflows/ci-cd.yml` in the new app repo:
- **`registry`**: Defaults to `ghcr.io` (zero extra secrets needed). Override per app to `docker.io` or a self-hosted registry (and set `REGISTRY_USERNAME` / `REGISTRY_PASSWORD` secrets).
- **`image_name`**: Defaults to `<owner>/<repo>` in lowercase. Set explicitly if you want a custom image path.
- **`platforms`**: Defaults to `linux/amd64,linux/arm64` (x86 servers + Raspberry Pi/ARM). Set `linux/amd64` for faster single-arch builds.
- **`dockerfile_test_target` / `test_command`**: Runs your `Dockerfile`'s `test` stage and/or any custom shell test command.
- **`images`, `deploy_files`, `dast_compose_file`, `dast_url`**: For apps that ship several images, see [Multi-image apps](#multi-image-apps).

---

## Setting Up `dev`, `test`, and `prod` Environments

Bootstrap the three GitHub Environments on any new app repo:

```powershell
.\scripts\setup-environments.ps1 -Repo "porcupinecactus/my-new-app" -RequireProdApproval
```

Each environment (`dev`, `test`, `prod`) stays safely **skipped** during CI until you configure its target Docker host:

| Scope | Key | Kind | Example |
| :--- | :--- | :--- | :--- |
| Environment (`dev`/`test`/`prod`) | `DEPLOY_HOST` | Variable or Secret | `192.168.1.50` or `dev.homelab.local` |
| Environment (`dev`/`test`/`prod`) | `DEPLOY_USER` | Variable or Secret | `deploy` |
| Environment (`dev`/`test`/`prod`) | `DEPLOY_PATH` | Variable or Secret | `/opt/homelab/dev/my-new-app` |
| Environment (`dev`/`test`/`prod`) | `DEPLOY_PORT` | Variable (optional) | `22` |
| Environment (`dev`/`test`/`prod`) | `SSH_PRIVATE_KEY` | Secret | Dedicated deploy ED25519 private key |
| Environment (`dev`/`test`/`prod`) | `SSH_KNOWN_HOSTS` | Variable (optional) | Output of `ssh-keyscan <host>` |
| Environment (`dev`/`test`/`prod`) | `APP_URL` / `SMOKE_TEST_BASE_URL` | Variable (optional) | `https://dev.myapp.homelab.local` |
| Repo (only if not `ghcr.io`) | `REGISTRY_USERNAME` / `REGISTRY_PASSWORD` | Secret | Docker Hub or self-hosted registry creds |

During deployment, `deploy/deploy.sh` pulls the exact immutable `image@sha256:...` digests, runs `docker compose up -d --remove-orphans --wait`, and **automatically rolls back** if a container fails its healthcheck: all services roll back to the previous digest set.

> **Single-image callers: re-copy `deploy/deploy.sh` from this template.** Before the multi-image change, rollback was a no-op: the pipeline passed `IMAGE_REF` in the script's environment, and `docker compose` gives the environment precedence over `.env`, so the rollback re-applied the failing ref. The fixed script unsets every `IMAGE_REF*` variable before calling compose. The workflow cannot repair an old copy of the script, and your `ci-cd.yml` and `compose.yml` need no change. See [ADR-0001](./docs/architecture/adr/0001-multi-image-pipeline.md#decision).

`deploy.sh` details worth knowing:
- Refs are limited to `[A-Za-z0-9._/:@-]` (they reach `sed` and `.env`); anything else exits 2 before any change is made.
- `.deployed-image` records the deployed set. A single-image app keeps the bare ref it always had; multi-image apps get `KEY=ref` lines. An invalid state file prints a `WARNING` and **disables rollback for that deploy**; the deploy itself continues.
- Tested by the `Deploy Script Tests` workflow (`.github/workflows/deploy-script-tests.yml`, runs `scripts/test-deploy.sh` with GNU and busybox `sed`).

---

## Multi-image apps

An app that ships several images (API, web front end, ...) passes a JSON array in the `images` input. The pipeline builds and scans each image in parallel, runs DAST against the assembled stack, publishes every image, and deploys all digests together with one atomic rollback. Design and rationale: [ADR-0001](./docs/architecture/adr/0001-multi-image-pipeline.md). A runnable app: [`examples/multi-image/`](./examples/multi-image/README.md).

When `images` is empty (the default) the pipeline runs in single-image mode, driven by `dockerfile`, `context`, `platforms`, `image_name` and `dockerfile_test_target`, with the compose placeholder `IMAGE_REF`.

**`images` entry keys** (all values are strings):

| Key | Required | Default | Meaning |
| :--- | :---: | :--- | :--- |
| `name` | yes | | `^[a-z0-9][a-z0-9-]*$`, unique. Drives the compose placeholder, cache scope and artifact names |
| `dockerfile` | | `./Dockerfile` | |
| `context` | | `.` | |
| `target` | | last stage | Build stage to publish |
| `test_target` | | skip | Stage run as the containerized test |
| `build_args` | | none | Newline-separated `KEY=VALUE`, used for both the scan and publish builds |
| `platforms` | | the `platforms` input | |
| `image` | | `<owner>/<repo>-<name>` lowercased | Repository path without registry |

**Other inputs**

| Input | Meaning |
| :--- | :--- |
| `deploy_files` | Newline-separated repo paths (for example an edge proxy config) shipped to the host at their path relative to the `compose_file` directory. Must be relative, inside that directory, and contain no `..` |
| `dast_compose_file` | Compose override merged over `compose_file` when the whole stack boots for DAST (CI-only settings such as dummy secrets). Multi-image only |
| `dast_url` | URL ZAP scans, the front door of the stack. Default `http://127.0.0.1:<dast_port>`. Multi-image only |

**Compose placeholders.** Each image is referenced from `compose.yml` as `IMAGE_REF_<NAME>`: the name upper-cased with `-` replaced by `_` (`api` becomes `${IMAGE_REF_API}`). Stock images (PostgreSQL, nginx) and `profiles` services need no placeholder.

**Requirements and behaviour**
- **Take the new `deploy/deploy.sh`.** A multi-image deploy fails before touching the host if the repo's `deploy/deploy.sh` has no `IMAGE_REFS_FILE` support.
- **DAST boots the real stack in CI**, so `compose_file` (or `dast_compose_file`) must start on a runner with no host `.env`. The on-demand full pen test needs a deployed test URL (`SMOKE_TEST_BASE_URL` / `APP_URL`).
- **Check names.** Per-image jobs are new: `Build & Scan Image (<name>)`, `Publish Image (<name>)`, `DAST (OWASP ZAP Baseline)`, `Collect Image Digests`. The aggregate job `Build, Scan & Publish Image` keeps the v1 name and runs on PRs too. **Only that aggregate check is safe to mark as required** in branch protection: the per-image `Publish Image (<name>)` legs are skipped on pull requests, so a required check with that name never reports and blocks the merge.
- **Run-level limits.** Two calls of the reusable workflow in one caller run collide on artifact names, so use one call per workflow file. Buildx cache scopes are per image, so single-image callers lose their cache once on upgrade, and the Trivy SARIF category is now `trivy-<name>`.

**Known limits**
- Matrix legs fail fast: if one publish leg fails, mutable tags (`latest`, branch) may already have moved for other images. Digests are unaffected and nothing deploys.
- The `IMAGE_REFS_FILE` support check on the caller's `deploy.sh` is a plain `grep`, so a comment mentioning it satisfies it.
- Bracketed IPv6 registry hosts are rejected.
- Rollback restores image digests, not `compose.yml` or `deploy_files`, and a service added in the failed release keeps its new ref.
- In the example app, the edge proxy's own errors on `/api/` carry no security headers.

Self-tests: `.github/workflows/self-test-single.yml` and `.github/workflows/self-test-multi.yml` call the workflow by local path, one call per file.

---

## Testing Locally With Docker Desktop

Run the one-command PM/Executive verification script (checks architecture governance docs, validates Compose, runs containerized unit tests, boots the hardened app, and probes `/healthz`):

```powershell
# Windows — Automated pass/fail check (cleans up automatically)
.\scripts\test-local.ps1

# Windows — Keep container running at http://localhost:8080 for hands-on testing
.\scripts\test-local.ps1 -KeepRunning
```

On macOS, Linux, or WSL:

```bash
./scripts/test-local.sh
./scripts/test-local.sh --keep-running
```

Or run Docker Compose commands directly:

```powershell
# Run unit tests inside the Docker test stage
docker build --target test .

# Build and run the app locally on http://localhost:8080
docker compose -f compose.yml -f compose.dev.yml up --build

# Check health endpoint (in another terminal)
Invoke-RestMethod http://localhost:8080/healthz

# Stop and clean up
docker compose -f compose.yml -f compose.dev.yml down
```
