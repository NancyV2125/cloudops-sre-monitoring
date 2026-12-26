# CloudOps Portfolio Lab — Implementation Plan

**Student:** Nancy Verma (2302616, CSE, GNDEC Ludhiana)  
**Course:** B.Tech TR-104 Final Project  
**Guide:** `[Guide Name]`  
**Stack:** Google Cloud Platform (GCP) + Firebase Hosting + Azure Static Web Apps (ZERO AWS)

---

## Phase Overview

1. **Phase 0 — Planning & Decisions**
   - Inspect workspace and local toolchain.
   - Verify current official GCP/Terraform/Azure documentation.
   - Record architecture decisions in `docs/DECISIONS.md`.
2. **Phase 1 — M1: Static Front-End (`frontend/`)**
   - Responsive, accessible HTML5/CSS3/JS portfolio site (white background, high contrast, no horizontal scroll at 375 px).
   - Navigation bar, hero, project cards, contact form with inline validation and success/error states.
   - Firebase Hosting config (`firebase.json`, `.firebaserc` template) with sensible cache and security headers.
   - Azure Static Web Apps config (`frontend/staticwebapp.config.json`).
3. **Phase 2 — M2: Feedback API (`functions/feedback_api/`)**
   - Cloud Run functions (2nd gen), Python 3.12, HTTPS trigger.
   - Routes: `POST /feedback` and `OPTIONS /feedback` (strict CORS allowlist).
   - Classes: `Validator`, `FeedbackRepository`, `FeedbackHandler`.
   - Validation: name (2–80 chars), email (RFC-style regex), message (1–1000 chars), HTML/script sanitisation.
   - Firestore `feedback` collection schema: `message_id` (UUID v4, doc ID), `name`, `email`, `message`, `created_at` (UTC ISO-8601), `status` (`NEW`), `source_ip_hash` (salted SHA-256 via Secret Manager), `ttl` (+180 days UTC timestamp).
   - Per-IP-hash rate limit in Firestore returning HTTP `429`.
   - Responses: `201`, `400` (including malformed JSON), `429`, `500`.
   - Firestore security rules denying all direct client access (`firestore.rules`).
4. **Phase 3 — M3: Container App (`app/`)**
   - Flask app served by Gunicorn on `0.0.0.0:8080`.
   - Routes: `/` (HTML dashboard with status cards, deployment table, SVG/Chart trend chart), `GET /health` (`{"status":"UP"}`), `GET /stats` (aggregate counts only, zero PII).
   - Slim non-root `Dockerfile` (`python:3.12-slim`), target image size < 200 MB.
   - `.dockerignore`.
5. **Phase 4 — M5: Infrastructure as Code (`infra/`) & Bootstrap (`scripts/`)**
   - Root Terraform module (`>= 1.6.0`, GCS backend with built-in locking, `hashicorp/google ~> 8.12`).
   - Reusable modules:
     - `infra/modules/static_site`
     - `infra/modules/database` (Firestore Native mode, TTL field policy, optional second database for S1 isolation test)
     - `infra/modules/feedback_api` (Cloud Run functions 2nd gen, Secret Manager salt, least-privilege SA, max instances)
     - `infra/modules/container_service` (Artifact Registry with cleanup policy, Cloud Run service min=0, port 8080, ingress/invoker, least-privilege SA)
     - `infra/modules/observability` (structured log retention, dashboard JSON, alert policies, uptime check, email notification channel, ~USD 1 billing budget)
   - One-time bootstrap script `scripts/bootstrap.sh` (+ `scripts/bootstrap.ps1`) for GCS state bucket (versioned) and GitHub OIDC Workload Identity Federation.
6. **Phase 5 — M4: CI/CD (`.github/workflows/`) & M7: Security Audit (`scripts/audit.py`)**
   - `.github/workflows/ci-cd.yml`: lint (`flake8`, `hadolint`, `tflint`), pytest, Docker build, secret scan (Gitleaks), PR `terraform fmt/validate/plan` comment, main-only commit-SHA image push, `terraform apply`, deploy function/container/site, zero-traffic canary smoke test on `/health` before shifting traffic.
   - `.github/workflows/azure-static-web-apps.yml`: deploy `frontend/` to Azure Static Web Apps (Free tier).
   - `scripts/audit.py`: Python audit using Google Cloud client libraries checking public GCS buckets, over-broad IAM bindings (Owner/Editor/wildcards), unintended `allUsers` invokers (explicit allowlist for intentional public endpoints), and open firewall rules.
   - `docs/MULTICLOUD_COMPARISON.md`: Firebase Hosting vs Azure Static Web Apps.
7. **Phase 6 — Testing & Verification (`tests/`, `scripts/`)**
   - Unit tests (`pytest`) for M2 (`Validator`, `FeedbackRepository`, `FeedbackHandler`, rate limit 429, CORS, DB failure 500), M3 (`/health`, `/stats`, `/` no PII), and `audit.py` logic.
   - Postman collection + environment (`tests/postman/`).
   - Performance benchmark scripts (`scripts/perf_test.py` and `scripts/plot_perf.py`).
   - Browser verification of local M1 front-end (desktop & 375 px) and local M3 dashboard.
   - Record real results and honest "Pending" items in `docs/TEST_RESULTS.md`.
8. **Phase 7 — Documentation, Diagrams, Report & Deliverables (`docs/`)**
   - Mermaid diagram sources (`docs/diagrams/*.mmd`) + rendered PNG images (`docs/diagrams/*.png`).
   - `docs/Final_Report.docx` in GNDEC B.Tech TR-104 format (rewritten 100% for GCP/Firebase/Azure, `[Guide Name]` placeholder).
   - `docs/REQUIREMENTS_TRACEABILITY.md` mapping every objective and FR-1..FR-13.
   - `docs/SCREENSHOT_CHECKLIST.md`, `docs/DEMO_SCRIPT.md`, `docs/PRESENTATION_SLIDES.md`.
   - `docs/SETUP_FROM_ZERO.md` with exact copy-paste and click-by-click steps for actions needing the user.
   - Root `README.md`.

---

## Execution Constraints & Honesty Policy

- **No AWS** anywhere (zero `boto3`, CloudFormation, S3, DynamoDB, Lambda, ECR, App Runner, IAM AWS policies, AWS WAF).
- **No fabricated data**: only results actually executed on this machine are marked Pass/Fail. Cloud-live tests, Docker builds, Terraform remote applies, Newman CLI runs, and manual deploy timings are marked **Pending** until executed with user accounts/tools.
- **No secrets in repo**: `.env.example` only; salts and tokens live in Secret Manager / GitHub Secrets.

