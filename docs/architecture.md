# Homelab CI/CD & TOGAF Delivery Architecture

This document illustrates how `homelab-cicd-template` works, how individual application repositories connect to the central reusable pipeline, how security and supply-chain controls operate, and how the **TOGAF ADM** architecture workflow governs each app from concept to production.

---

## 1. Repository & System Topology (Hybrid Template + Reusable Workflow)

Each application lives in its own independent GitHub repository created from `homelab-cicd-template`. Every app repository configures its own inputs (`app_name`, `registry`, `platforms`, tests, and environment deploy targets) while delegating execution to the versioned reusable workflow (`@v1`).

```mermaid
flowchart TB
    subgraph TemplateRepo["Central Template Repo (Public): porcupinecactus/homelab-cicd-template"]
        RW["Reusable Workflow\nreusable-container-cicd.yml @v1"]
        TPL["Starter Template Files\nDockerfile, compose.yml, deploy.sh\n.agents/skills/togaf-adm, docs/togaf/"]
    end

    subgraph AppA["App Repo A (Private): porcupinecactus/app-a"]
        WF_A[".github/workflows/ci-cd.yml\nregistry: ghcr.io\nplatforms: amd64,arm64"]
        TOGAF_A["docs/togaf/ Collateral\nVision -> Tech -> Governance"]
        CODE_A["App Code + Dockerfile + compose.yml"]
    end

    subgraph AppB["App Repo B (Private): porcupinecactus/app-b"]
        WF_B[".github/workflows/ci-cd.yml\nregistry: docker.io\nplatforms: amd64"]
        TOGAF_B["docs/togaf/ Collateral"]
        CODE_B["App Code + Dockerfile + compose.yml"]
    end

    subgraph Registries["Container Registries"]
        GHCR["GitHub Container Registry\nghcr.io"]
        DHUB["Docker Hub / Self-Hosted\ndocker.io or LAN Registry"]
    end

    subgraph Homelab["Homelab Docker Hosts (SSH + Compose)"]
        DEV["DEV Environment\nAuto on develop / main"]
        TEST["TEST Environment\nAuto on main / v* tags"]
        PROD["PROD Environment\nv*.*.* tag + Approval Gate"]
    end

    TPL -.->|"gh repo create --template"| AppA
    TPL -.->|"gh repo create --template"| AppB
    WF_A -->|"workflow_call @v1"| RW
    WF_B -->|"workflow_call @v1"| RW
    RW -->|"Push Immutable @sha256 + SBOM"| GHCR
    RW -->|"Push Immutable @sha256"| DHUB
    GHCR --> DEV
    GHCR --> TEST
    GHCR --> PROD
    DHUB --> DEV
```

---

## 2. End-to-End CI/CD Pipeline Stages (`dev` -> `test` -> `prod`)

The pipeline enforces a **Build Once, Scan Before Push, Promote Immutable Digest** model. The exact same `registry/image@sha256:...` artifact validated in `dev` and `test` is promoted to `prod`—never rebuilt per environment.

```mermaid
flowchart LR
    Trigger["Git Event\nPR / develop / main / v*.*.* / Manual"] --> S1

    subgraph S1["Stage 1: Quality, Governance & Tests"]
        direction TB
        G1["TOGAF ADM Status Check\ndocs/togaf/STATUS.md -> Summary"]
        G2["Trivy FS Scan\nSecrets + IaC/Dockerfile Misconfig"]
        G3["Hadolint\nDockerfile Best Practices"]
        G4["Compose Validation\ndocker compose config -q"]
        G5["Unit Tests\nDockerfile --target test + test_command"]
        G1 --> G2 --> G3 --> G4 --> G5
    end

    S1 --> S2

    subgraph S2["Stage 2: Build Once & Security Gate"]
        direction TB
        B1["Build Local linux/amd64\nwith Buildx + GHA Cache"]
        B2["Trivy Image Scan\nSARIF -> GitHub Security Tab\nGate: Fail on HIGH/CRITICAL"]
        B3["Multi-Arch Build & Push\nlinux/amd64 + linux/arm64\nOCI SBOM + SLSA Provenance"]
        B4["Sigstore Attestation\nactions/attest-build-provenance"]
        B1 --> B2
        B2 -->|"PR Only: Stop (Dry Run)"| PRDone["PR Check Passed"]
        B2 -->|"Branch / Tag: Gate Passed"| B3 --> B4
    end

    S2 -->|"develop / main / v*"| S3

    subgraph S3["Stage 3: Deploy DEV"]
        D1["SSH + deploy.sh\nPull exact @sha256\ndocker compose up --wait"]
        D2["Healthcheck / Smoke Test\nAuto-Rollback on Failure"]
        D1 --> D2
    end

    S3 -->|"main / v*"| S4

    subgraph S4["Stage 4: Promote TEST"]
        T1["SSH + deploy.sh\nSame @sha256 Digest\ndocker compose up --wait"]
        T2["Healthcheck / Smoke Test\nAuto-Rollback on Failure"]
        T1 --> T2
    end

    S4 -->|"v*.*.* Tag or Manual Approval"| S5

    subgraph S5["Stage 5: Release PROD"]
        P0["GitHub Environment Gate\nRequired Reviewer Approval"]
        P1["SSH + deploy.sh\nSame @sha256 Digest\ndocker compose up --wait"]
        P2["Smoke Test + Auto-Rollback\nPublish GitHub Release Notes"]
        P0 --> P1 --> P2
    end
```

---

## 3. Deployment & Automatic Rollback Sequence

Every environment (`dev`, `test`, `prod`) uses the same idempotent `deploy/deploy.sh` handshake over SSH so failed deployments recover automatically and block promotion to the next stage.

```mermaid
sequenceDiagram
    participant GHA as GitHub Actions Runner
    participant Reg as Container Registry
    participant Host as Homelab Docker Host (SSH)
    participant App as App Container

    GHA->>Host: Copy compose.yml & deploy/deploy.sh via SCP
    GHA->>Host: docker login (ephemeral token via stdin)
    GHA->>Host: Run deploy.sh (IMAGE_REF=@sha256, APP_ENV)
    Host->>Host: Save current .deployed-image as PREVIOUS_IMAGE
    Host->>Host: Update .env (preserving app secrets)
    Host->>Reg: docker compose pull (exact immutable @sha256)
    Host->>App: docker compose up -d --remove-orphans --wait
    alt Container reaches Healthy within timeout
        App-->>Host: /healthz -> 200 OK
        Host->>Host: Record new IMAGE_REF in .deployed-image
        Host-->>GHA: Exit 0 (Healthy)
        GHA->>App: Optional external HTTP smoke test
        GHA-->>GHA: Write Step Summary & unlock next stage
    else Container crashes or stays Unhealthy
        App-->>Host: Healthcheck timeout / non-zero
        Host->>Host: Restore PREVIOUS_IMAGE in .env
        Host->>App: Rollback: docker compose up -d --wait
        Host-->>GHA: Exit 1 (Failed + Rolled Back)
        GHA-->>GHA: Halt promotion to next environment
    end
```

---

## 4. TOGAF ADM Operating Model (Executive / PM <-> Architect <-> Engineering)

Every app created from this template follows an interactive **TOGAF ADM** lifecycle where you act as **Product Manager / Executive Sponsor** and Antigravity operates as your **Lead Enterprise Architect** (and coordinates implementation), leaving traceable documentation in `docs/togaf/` at every phase gate.

```mermaid
flowchart TD
    RM(("Requirements Management\ndocs/togaf/requirements.md\nUpdated Continuously"))

    P0["Preliminary Phase\n00-preliminary.md\nPrinciples & Repo Setup"] --> PA
    PA["Phase A: Architecture Vision\n01-phase-a-vision.md\nGoals, Scope, Stakeholders"] --> PB
    PB["Phase B: Business Architecture\n02-phase-b-business.md\nUser Journeys & Capabilities"] --> PC
    PC["Phase C: Info Systems Architecture\n03-phase-c-info-systems.md\nData Model, APIs, Integrations"] --> PD
    PD["Phase D: Technology Architecture\n04-phase-d-technology.md\nStack, Docker, Security, Network"] --> PEF
    PEF["Phases E & F: Roadmap & Plan\n05-phase-ef-roadmap.md\nMVP Scope, Work Packages, Test Plan"] --> PG
    PG["Phase G: Implementation Governance\n06-phase-g-implementation.md\nBuild, Local Test, ADRs, CI/CD"] --> PH
    PH["Phase H: Change Management\n07-phase-h-change-mgmt.md\nOps Feedback & Next Iteration"] -.->|"Next Cycle"| PA

    RM -.-> PA
    RM -.-> PB
    RM -.-> PC
    RM -.-> PD
    RM -.-> PEF
    RM -.-> PG
    RM -.-> PH

    PG -->|"Push / Tag"| Pipe["CI/CD Pipeline\ndev -> test -> prod"]
```
