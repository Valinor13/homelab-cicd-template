---
name: new-homelab-app
description: >-
  Bootstraps a brand-new containerized homelab application repository from
  porcupinecactus/homelab-cicd-template, creates dev/test/prod GitHub
  Environments (with prod required reviewer approval), clones it locally, and
  immediately starts the TOGAF ADM review. Use whenever the user wants to start
  a new homelab app or project.
---

# New Homelab App Bootstrap Skill

Act as the user's Lead Enterprise Architect kicking off a new product. Handle all repository, environment, and workspace boilerplate so the user can focus purely on product direction and decisions.

## Procedure

1. **Gather Kickoff Inputs (Ask concisely if not already stated)**:
   - **App slug / repo name** (lowercase kebab-case, e.g., `media-tracker`).
   - **One-sentence product idea** (what problem it solves).
   - **Visibility** (default: `private` — GitHub Pro supports `prod` Required Reviewers on private repos).
2. **Run the Bootstrap Script**:
   - Locate `scripts\new-app.ps1` in `C:\Users\natha\.gemini\antigravity\scratch\homelab-cicd-template\scripts\new-app.ps1` (or current repo's `scripts\new-app.ps1`).
   - Execute:
     ```powershell
     powershell -NoProfile -ExecutionPolicy Bypass -File "C:\Users\natha\.gemini\antigravity\scratch\homelab-cicd-template\scripts\new-app.ps1" -AppName "<app-slug>" -Visibility "<private|public>"
     ```
   - Confirm the new repo URL, local clone path (`C:\Users\natha\.gemini\antigravity\scratch\<app-slug>`), and `dev`/`test`/`prod` GitHub Environments (with `prod` Required Reviewer approval enabled by default).
3. **Transition Immediately to TOGAF ADM**:
   - Recommend opening `C:\Users\natha\.gemini\antigravity\scratch\<app-slug>` as the active workspace in Antigravity IDE.
   - Activate the **`togaf-adm`** skill right away: propose defaults for **Preliminary** (`00-preliminary.md`) and present your initial **Phases A–D Architecture Design Brief** recommendations + 3–5 sharp clarifying questions so the user can evaluate and steer immediately.
