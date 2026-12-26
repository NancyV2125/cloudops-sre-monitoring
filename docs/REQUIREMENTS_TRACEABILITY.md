# Requirements Traceability Matrix (RTM)

Maps every functional requirement (`FR-1` to `FR-13`) and project module to exact code files, tests, and honest verification status.

| ID | Requirement | Module | Implementation Path | Test Case(s) | Status |
|---|---|---|---|---|---|
| FR-1 | Site served over HTTPS from CDN URL | M1, M8 | `frontend/`, `firebase.json`, `frontend/staticwebapp.config.json` | F1, F6 | Built — live URL check **Pending** |
| FR-2 | No direct public access to storage | M1, M5, M7 | `infra/modules/feedback_api/main.tf` (`public_access_prevention = "enforced"`), `firestore.rules` | F2, S2 | Built — live check **Pending** |
| FR-3 | Client-side form validation | M1 | `frontend/index.html`, `frontend/js/app.js` | F3, F4, F5 | Built — local browser verification **In Progress** |
| FR-4 | Server-side validation of every field | M2 | `functions/feedback_api/main.py` (`Validator`) | A2, A3, A4, A5, A6 | **Verified** (unit tests) |
| FR-5 | Valid messages stored with unique ID & timestamp | M2 | `functions/feedback_api/main.py` (`FeedbackRepository`) | A1 | **Verified** (mocked unit test) |
| FR-6 | 201, 400, 429, and 500 returned correctly | M2 | `functions/feedback_api/main.py` (`FeedbackHandler`) | A1–A8, 429 | **Verified** (unit tests) |
| FR-7 | `/health` returns service status | M3 | `app/app.py` | C1, C2, C3 | **Verified** (Flask test client) |
| FR-8 | Failed tests block deployment | M4 | `.github/workflows/ci-cd.yml` (`needs: ci_checks`) | D1 | Built — remote GitHub run **Pending** |
| FR-9 | Tagged image built & pushed on merge to main | M4 | `.github/workflows/ci-cd.yml` (`:${{ github.sha }}`) | D2, D3 | Built — remote GitHub run **Pending** |
| FR-10 | All infrastructure creatable & destroyable with Terraform | M5 | `infra/main.tf`, `infra/modules/*`, `scripts/bootstrap.*` | I1, I2, I3 | Built — `terraform` CLI run **Pending** |
| FR-11 | Function & container logs/metrics visible in Cloud Monitoring/Logging | M6 | `infra/modules/observability/main.tf`, JSON logging in M2/M3 | M1, M3 | Built — live GCP check **Pending** |
| FR-12 | Alert raised when API errors cross threshold | M6 | `infra/modules/observability/main.tf` (8 alert policies) | M2 | Built — live alert email **Pending** |
| FR-13 | Every identity has only permissions it needs | M7 | Per-component SAs in `feedback_api`/`container_service`, `scripts/audit.py` | S1, S2, S3 | Unit-tested (`audit.py`) — live IAM check **Pending** |

