# ADR-0001: Multi-Image (Multi-Service) Support in the Reusable Pipeline

- **Status:** Proposed
- **Date:** 2026-12-06
- **Architecture Gate:** Gate 5 (Operations & Change Mgmt)
- **Deciders:** Executive Sponsor (PM) & Lead Architect

## Context
`reusable-container-cicd.yml` builds, scans, publishes and deploys exactly **one** image. A single `dockerfile` / `context`
pair feeds the build, the job emits one `image_ref`, the compose file carries one `${IMAGE_REF}` placeholder, the DAST scan
boots one container with `docker run`, and `deploy/deploy.sh` records and rolls back one digest.

Real homelab apps are often several images deployed together: an API, a web front end, a static SPA, plus stock services
(PostgreSQL, an nginx edge) and one-shot tool jobs behind compose `profiles`. Today such an app can only use the pipeline by
forking it. The motivating consumer is a workspace monorepo that builds three images (api, web, mobile-web) from one context,
fronted by a stock nginx edge whose config file is bind-mounted, with a web image whose API URL is a **build arg** (baked at
build time, so a runtime env var cannot replace it).

Constraints:
- Every existing caller pins `@v1`. Single-image callers must keep working with **no change** to their `ci-cd.yml`,
  `compose.yml` or `deploy/deploy.sh`.
- `deploy/deploy.sh` lives in each **caller's** repo (copied from the template at creation), not in this repo. Old copies stay
  in the field indefinitely.
- Build Once, Promote Digest and "nothing is pushed until the security gates pass" are existing guarantees and must hold.

## Options Considered

### 1. Input shape
1. **A JSON `images` input driving a build matrix (Recommended).** One call per app; images built in parallel; each image
   carries its own Dockerfile, context, test target, build args and platforms. Cons: matrix job outputs do not aggregate per
   leg (the last leg to finish wins), so digests must be gathered through artifacts by a collect job.
2. **Several build-only calls plus one deploy-only call.** No matrix plumbing. Cons: the caller wires digests between calls by
   hand, promotion flags are computed several times, and an atomic multi-service deploy needs a new deploy-only entry point
   anyway.

### 2. One code path or two
1. **One path: single-image is a list of one (Recommended).** When `images` is empty, the legacy inputs are normalised into a
   one-entry list with placeholder `IMAGE_REF`. Every fix lands once. Cons: matrix job names gain a suffix
   (`Build & Scan Image` becomes `Build & Scan Image (app)`), so a caller whose branch protection requires the old check name
   must update it.
2. **Parallel single and multi jobs gated on `images`.** Check names unchanged. Cons: duplicates ~400 lines of security-gate
   logic that will drift.

### 3. DAST ordering
1. **Build and scan each image → DAST the assembled stack → publish (Recommended).** Preserves "nothing is pushed until DAST
   passes". Publishing rebuilds from the per-image build cache. Cons: two build passes per image (the second mostly cached);
   scan images travel between jobs as `docker save` artifacts.
2. **Publish, then DAST the pushed digests before deploy.** Simpler. Cons: images that fail DAST still sit in the registry
   (they never deploy, but they are published).

### 4. Deploy job duplication
The three deploy jobs are near-identical. **Leave the duplication (Recommended)** and apply the same change to each, keeping
this change reviewable; consolidation is a separate change.

## Decision

**Inputs.** A new optional `images` input: a JSON array, one object per built image.

| Key | Required | Default | Meaning |
|---|---|---|---|
| `name` | yes | — | `^[a-z0-9][a-z0-9-]*$`, unique. Drives the placeholder, cache scope and artifact names. |
| `dockerfile` | no | `./Dockerfile` | |
| `context` | no | `.` | |
| `target` | no | `""` (last stage) | Build stage to publish. |
| `test_target` | no | `""` (skip) | Stage run as the containerized test, like `dockerfile_test_target`. |
| `build_args` | no | `""` | Newline-separated `KEY=VALUE`, passed to both scan and publish builds. |
| `platforms` | no | the `platforms` input | |
| `image` | no | `<owner>/<repo>-<name>` lowercased | Repository path without registry. |

When `images` is empty the legacy inputs become one entry: `name: app`, placeholder `IMAGE_REF`, image `image_name` or
`<owner>/<repo>`, `test_target: dockerfile_test_target`. Single-image behaviour is otherwise unchanged.

**Placeholders.** Each image's compose placeholder is `IMAGE_REF_<NAME>` (name upper-cased, `-` → `_`), e.g. `IMAGE_REF_API`.
The single-image placeholder stays `IMAGE_REF`. Images that are not built (postgres, nginx) and `profiles` services need
nothing: compose pulls stock images and does not start profile services on `up`. A profile job that reuses a built image
references that image's placeholder.

**Jobs.** `plan` (normalise and validate `images`, compute version and promotion flags, emit the matrix) →
`build-and-scan` (matrix: Hadolint, test target, local amd64 build, Trivy gate, save the scan image as an artifact) →
`dast` (one job: single image is `docker run` as today; multi-image is `docker compose up --wait` of the whole stack, then
ZAP against one front-door URL) → `publish` (matrix: multi-arch push with SBOM, provenance and attestation, digest written to
an artifact) → `collect` (merge digests into `IMAGE_REFS`) → deploy jobs.

**DAST target.** One URL: the front door (edge proxy or web). New inputs `dast_compose_file` (optional override merged over
`compose_file` for CI-only settings) and `dast_url` (default `http://127.0.0.1:<dast_port>`). Scanning every container is out
of scope.

**Deploy.** The deploy jobs copy an `.image-refs` file (`KEY=ref` lines) to the host and run `deploy.sh` with
`IMAGE_REFS_FILE`; single-image deploys still pass `IMAGE_REF`, so an old caller `deploy.sh` keeps working. A multi-image
deploy **fails before touching the host** if the caller's `deploy/deploy.sh` does not support `IMAGE_REFS_FILE`. A new
`deploy_files` input (newline-separated repo paths) ships extra files such as an edge config, placed under the deploy path at
their path relative to the compose file's directory.

**Atomic rollback.** `.deployed-image` becomes a set of `KEY=ref` lines (a legacy single bare ref is read as
`IMAGE_REF=<ref>`). A failed `up --wait` rolls back **every** service to the previous set, never just one.

**Versioning.** Backward compatible: proposed as `v1.1.0`, moving `v1`.

## Consequences
- **Check names change** for matrix jobs (`… (app)` suffix). Callers requiring the old names in branch protection must update.
- Per-image Buildx cache scopes (`scope=<name>`): single-image callers lose their cache once on upgrade. Without per-image
  scopes, parallel legs evict each other's cache.
- Multi-image apps must take the new `deploy/deploy.sh` from the template; the pipeline refuses to deploy with an old one.
- Multi-image DAST boots the real compose stack in CI, so the compose file must start on a runner with no host `.env`:
  required secrets need CI-safe defaults or a `dast_compose_file` override.
- The on-demand full active pen test needs a deployed test URL (`SMOKE_TEST_BASE_URL` / `APP_URL`) for multi-image apps; the
  ephemeral single-container fallback applies to single-image apps only.
- Rollback restores image digests, not the compose file: `compose.yml` and `deploy_files` are overwritten before deploy (an
  existing limitation, unchanged). A service added in the failed release keeps its new ref.
- **Two calls of this reusable workflow inside one caller run collide on artifact names** (`upload-artifact@v4` names are
  unique per run). The self-test workflows are therefore separate files, one call each.
- Self-test workflows call the workflow by local path, so changes to the template are tested on the branch itself rather than
  against the published `@v1`.
