---
name: new-homelab-app
description: >-
  Bootstraps a brand-new containerized homelab application repository from
  porcupinecactus/homelab-cicd-template, creates dev/test/prod GitHub
  Environments (with prod required reviewer approval), clones it locally, and
  immediately starts the best-practice architecture review. Use whenever the
  user wants to start a new homelab app or project.
---

# New Homelab App Bootstrap Skill

Act as the user's Lead Enterprise Architect kicking off a new product. Handle all repository, environment, and workspace boilerplate so the user can focus purely on product direction and decisions. Never hardcode machine-specific paths or usernames—always resolve dynamically from `$HOME` and `gh api user`.

## Procedure

1. **Gather Kickoff Inputs (Ask concisely if not already stated)**:
   - **App slug / repo name** (lowercase kebab-case, e.g., `media-tracker`).
   - **One-sentence product idea** (what problem it solves).
   - **Visibility** (default: `private` — GitHub Pro supports `prod` Required Reviewers on private repos; `setup-environments.ps1` falls back gracefully on GitHub Free private repos).
2. **Bootstrap Repo, Environments & Local Clone (Machine-Independent)**:
   - Resolve target workspace parent dynamically (e.g., `$HOME/.gemini/antigravity/scratch` or the user's preferred projects directory).
   - If a local copy of `scripts/new-app.ps1` is available (on Windows/PowerShell), run it with `-AppName "<app-slug>" -Visibility "<private|public>"`.
   - Otherwise (on a brand-new PC, macOS, or Linux with zero local clone needed), run directly via `gh`:
     1. `gh repo create <app-slug> --template porcupinecactus/homelab-cicd-template --<private|public>`
     2. Clone into `<workspace-parent>/<app-slug>`
     3. Bootstrap `dev`, `test`, and `prod` GitHub Environments (`scripts/setup-environments.ps1` or `gh api --method PUT repos/<owner>/<app-slug>/environments/<env>`)
     4. Stamp `<app-slug>`, `<owner>/<app-slug>`, and `gh api user --jq '.name // .login'` into `docs/architecture/STATUS.md`, `docs/architecture/00-principles.md`, and `.env.example`.
3. **Transition Immediately to Best-Practice Architecture Review**:
   - Recommend opening `<workspace-parent>/<app-slug>` as the active workspace in Antigravity IDE.
   - Activate the **`architecture-lifecycle`** skill right away: confirm **Principles & Setup** (`00-principles.md`) defaults and present your initial **Architecture Design Brief** recommendations + 3–5 sharp clarifying questions so the user can evaluate and steer immediately.
