# CloudOps Portfolio Lab

**B.Tech TR-104 Final Project** — Nancy Verma (2302616, CSE, GNDEC Ludhiana)  
**Serverless Web App + CI/CD + Monitoring + Security** (100% GCP + Firebase + Azure Static Web Apps — **Zero AWS**)

---

## Live URLs (Update After Deploy)
- **Portfolio Site (Firebase Hosting):** `Pending deployment`
- **Feedback API (Cloud Run functions 2nd gen):** `Pending deployment`
- **Ops Dashboard (Cloud Run):** `Pending deployment`
- **Multi-Cloud Replica (Azure Static Web Apps):** `Pending deployment`

---

## Repository Structure
```text
├── frontend/                   # M1 Static HTML5/CSS3/JS portfolio + Azure SWA config
├── functions/feedback_api/     # M2 Python 3.12 2nd gen Cloud Run function
├── app/                        # M3 Flask + Gunicorn non-root Docker dashboard (:8080)
├── infra/                      # M5 Terraform (>=1.6) root + 5 reusable modules
│   └── modules/
│       ├── static_site/
│       ├── database/
│       ├── feedback_api/
│       ├── container_service/
│       └── observability/
├── scripts/                    # Bootstrap scripts (sh/ps1), audit.py, perf_test.py
├── tests/                      # pytest unit tests + Postman/Newman collection
├── .github/workflows/          # M4 GCP CI/CD (OIDC + canary) + M8 Azure SWA workflow
├── docs/                       # Final_Report.docx, diagrams, ADRs, RTM, test results
├── firebase.json               # Firebase Hosting headers & cache config
├── firestore.rules             # Deny-all direct client access rules
└── firestore.indexes.json      # Composite index + TTL field overrides
```

---

## Quick Start (Local Development & Testing)
```powershell
# 1. Install dev dependencies
pip install pytest flake8 flask python-docx matplotlib pillow

# 2. Run linter & unit tests
flake8 app/ functions/ scripts/audit.py tests/ --max-line-length=120
pytest tests/ -v

# 3. Preview static portfolio locally (M1)
python -m http.server 8000 --directory frontend

# 4. Run Ops Dashboard locally (M3)
python app/app.py
# Open http://127.0.0.1:8080  (/health, /stats)
```

---

## Cloud Deployment, Destroy & Troubleshooting
See [docs/SETUP_FROM_ZERO.md](docs/SETUP_FROM_ZERO.md) for exact click-by-click and copy-paste instructions:
1. Create GCP project & enable billing (with USD 1 budget alert).
2. Run `scripts/bootstrap.ps1` (or `bootstrap.sh`) to create the versioned GCS state bucket and GitHub OIDC Workload Identity Federation.
3. Add GitHub Actions repository variables & secrets.
4. Run `terraform init` / `terraform apply`.
5. Update `frontend/js/config.js` with live URLs and push to `main`.

### Safe Destroy & Recreate
The GCS state bucket lives outside Terraform state so `terraform destroy` will not wipe state history. Export any needed Firestore documents before running `terraform destroy`, then run `terraform apply` to recreate.

### Common Troubleshooting
- **CORS error on contact form:** Ensure both Firebase Hosting and Azure SWA origins are listed in `ALLOWED_ORIGINS` (Terraform var `allowed_origins`).
- **Firestore TTL policy error on Spark plan:** Keep `enable_ttl_policy = false` unless billing is enabled (see [docs/DECISIONS.md](docs/DECISIONS.md) ADR-003).
- **Dashboard shows 0 counts locally:** Expected when `ENABLE_FIRESTORE` is `false` (default local mode).
- **Audit script flags Compute API disabled:** Safe to ignore; `audit.py` gracefully handles disabled Compute Engine API.

---

## Documentation
- [Implementation Plan](docs/IMPLEMENTATION_PLAN.md)
- [Architectural Decisions (ADR)](docs/DECISIONS.md)
- [Requirements Traceability Matrix](docs/REQUIREMENTS_TRACEABILITY.md)
- [Test Results](docs/TEST_RESULTS.md)
- [Multi-Cloud Comparison (Firebase vs Azure SWA)](docs/MULTICLOUD_COMPARISON.md)
- [Setup From Zero](docs/SETUP_FROM_ZERO.md)
- [Screenshot Checklist](docs/SCREENSHOT_CHECKLIST.md)
- [Demo Video Script](docs/DEMO_SCRIPT.md)
- [Presentation Slides](docs/PRESENTATION_SLIDES.md)
- [Final Report (DOCX)](docs/Final_Report.docx)

