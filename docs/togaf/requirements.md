# Requirements Management (Traceability Matrix)

Updated continuously across all TOGAF ADM phases.

| ID | Category | Requirement | Priority | Source Phase | Status | Verification Method |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| `REQ-001` | Operational | Application runs as a non-root container and exposes `/healthz` | Must | Preliminary | `Baseline` | Docker healthcheck + `test-local.ps1` |
| `REQ-002` | Security | Zero `HIGH`/`CRITICAL` unwaived CVEs and zero committed secrets | Must | Preliminary | `Baseline` | CI Trivy FS + Image Scan Gate |
| `REQ-003` | Delivery | Exact immutable image digest promotes `dev` -> `test` -> `prod` | Must | Preliminary | `Baseline` | GitHub Actions `reusable-container-cicd.yml` |
| `REQ-004` | Functional | `<Add first app requirement during Phase A>` | Must | Phase A | `Pending` | Unit / Smoke Test |
