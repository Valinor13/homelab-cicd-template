# Requirements Management (Traceability Matrix)

Updated continuously across all best-practice architecture gates.

| ID | Category | Requirement | Priority | Source Gate | Status | Verification Method |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| `REQ-001` | Operational | Application runs as a non-root container and exposes `/healthz` | Must | Gate 1 | `Baseline` | Docker healthcheck + `test-local.ps1` / `.sh` |
| `REQ-002` | Security | Zero `HIGH`/`CRITICAL` unwaived CVEs, clean SAST/DAST, and zero committed secrets | Must | Gate 1 | `Baseline` | CI Trivy + Semgrep + OWASP ZAP Gates |
| `REQ-003` | Delivery | Exact immutable image digest promotes `dev` -> `test` -> `prod` | Must | Gate 1 | `Baseline` | GitHub Actions `reusable-container-cicd.yml` |
| `REQ-004` | Functional | `<Add first app requirement during Gate 2 Design Brief>` | Must | Gate 2 | `Pending` | Unit / Smoke Test |
