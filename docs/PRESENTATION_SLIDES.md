# Presentation Slides — CloudOps Portfolio Lab

Use this deck outline for PowerPoint / Google Slides / Marp (`---` separates slides).

---

## Slide 1 — Title
- **CloudOps Portfolio Lab**
- Serverless Web App + CI/CD + Monitoring + Security
- **Student:** Nancy Verma (2302616, CSE)
- **Institution:** Guru Nanak Dev Engineering College, Ludhiana
- **Course:** B.Tech TR-104 Final Project
- **Guide:** `[Guide Name]`

---

## Slide 2 — Problem Statement & Objectives
- Build a production-style serverless web application **without AWS**
- Automate infrastructure with modular Terraform & remote locked state
- Implement keyless CI/CD with canary smoke tests & automatic rollback
- Add Golden Signals monitoring, uptime checks, and ~USD 1 budget alert
- Enforce least-privilege IAM, secret management, and automated security auditing
- Prove cloud portability with an Azure Static Web Apps replica

---

## Slide 3 — Zero-AWS Technology Stack
- **CDN & Hosting:** Firebase Hosting (primary) + Azure Static Web Apps (replica)
- **Serverless API:** Cloud Run functions (2nd gen, Python 3.12)
- **Database:** Firestore (Native mode) + 180-day TTL + 429 rate limit
- **Containers:** Flask + Gunicorn on Cloud Run (`:8080`, non-root, `< 200 MB`)
- **IaC & CI/CD:** Terraform 1.6+ (GCS locked state) + GitHub Actions (OIDC/WIF)
- **Observability:** Cloud Logging, Cloud Monitoring, Uptime Checks, USD 1 Budget

---

## Slide 4 — System Architecture
- Insert diagram: `docs/diagrams/01_architecture.png`
- Highlight HTTPS-only ingress, Secret Manager salt, and zero public storage buckets

---

## Slide 5 — Modules M1, M2 & M3 (App Layer)
- **M1:** Responsive white portfolio, WCAG contrast, 375 px mobile-safe, inline validation
- **M2:** `Validator`, `FeedbackRepository`, `FeedbackHandler`, salted SHA-256 IP hash, 201/400/429/500
- **M3:** Non-root Flask container (`min=0`), `/health`, aggregate-only `/stats`, SVG trend chart

---

## Slide 6 — Modules M4 & M5 (CI/CD & IaC)
- Insert diagram: `docs/diagrams/02_cicd_flowchart.png`
- Every PR: lint (`flake8`, `hadolint`, `tflint`), `pytest`, Gitleaks, `terraform plan` comment
- On `main`: SHA-tagged image → `terraform apply` → `--no-traffic` canary → `/health` probe → traffic shift
- 5 reusable Terraform modules: `static_site`, `database`, `feedback_api`, `container_service`, `observability`

---

## Slide 7 — Modules M6, M7 & M8 (Ops, Security, Multi-Cloud)
- **M6:** Structured JSON logs, Golden Signals dashboard, 8 alerts, USD 1 budget alert
- **M7:** Separate SA per component, no Owner/Editor, `audit.py` with explicit endpoint allowlist
- **M8:** Same `frontend/` deployed to Azure Static Web Apps (Free tier)

---

## Slide 8 — Testing & Key Technical Findings
- **Local Automated Suite:** Unit tests for M2 (`A1–A8`, `429`), M3 (`/health`, `/stats`, `/`), and `audit.py`
- **Honest Constraints Discovered:**
  - Firestore IAM scopes at **database** level (not collection) → S1 tested via secondary DB
  - Firestore managed **TTL** deletes require an active billing account (recorded in ADR-003)
- Live cloud, Newman, Docker, and manual-vs-automated timing tests recorded in `docs/TEST_RESULTS.md`

---

## Slide 9 — Cost Analysis & Conclusion
- Designed to operate within GCP & Azure Always Free tiers
- Automated cleanup policy in Artifact Registry (keep 5 recent, delete > 30 days)
- Min instances = 0 for both Cloud Run function & Cloud Run dashboard
- Billing budget guard triggers at 50%, 90%, and 100% of USD 1

---

## Slide 10 — Thank You & Q&A
- Live URLs: *(insert post-deploy)*
- Repository: *(insert GitHub URL)*
- Demo ready!

