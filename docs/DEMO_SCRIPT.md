# Demo Video Script (3–5 Minutes)

**Title:** CloudOps Portfolio Lab — Serverless Web App + CI/CD + Monitoring + Security  
**Presenter:** Nancy Verma (2302616, CSE, GNDEC Ludhiana)

| Time | Segment | Visual / Action | Narration Key Points |
|---|---|---|---|
| 0:00–0:30 | **Intro** | Show Title Slide & Architecture Diagram | Introduce project goal: zero-AWS serverless CloudOps portfolio built on GCP, Firebase Hosting, and Azure Static Web Apps with keyless CI/CD, IaC, observability, and security. |
| 0:30–1:15 | **M1 Frontend & M8 Multi-Cloud** | Open Firebase Hosting URL, resize to 375 px, then open Azure SWA URL | Highlight responsive white high-contrast layout, no horizontal scroll at 375 px, cache/security headers, and identical code running on both GCP and Azure CDNs. |
| 1:15–2:15 | **M2 Feedback API & Firestore** | Trigger inline validation, submit valid feedback, show Firestore doc | Explain server-side validation, HTML sanitisation, salted SHA-256 IP hashing (salt in Secret Manager), 429 rate limiting, 180-day TTL, and deny-all Firestore security rules. |
| 2:15–3:00 | **M3 Container Dashboard** | Open Cloud Run Dashboard `/`, `/health`, `/stats` | Show slim non-root Flask+Gunicorn image (< 200 MB), port 8080 only, `min_instance_count=0`, and aggregate-only counts with zero PII exposed. |
| 3:00–3:50 | **M4 CI/CD & M5 Terraform** | Show GitHub Actions run & PR Terraform plan comment | Walk through lint/test/build/Gitleaks, keyless OIDC + WIF auth, zero-traffic canary smoke test on `/health` before shifting traffic, and modular Terraform with versioned GCS state. |
| 3:50–4:30 | **M6 Observability & M7 Security** | Show Golden Signals dashboard, alert email, and `audit.py` output | Demonstrate structured JSON logs, 8 alert policies, USD 1 budget guard, database-level IAM scoping, and clean security audit report. |
| 4:30–4:50 | **Closing** | Show summary slide with live URLs & cost | Recap free-tier efficiency, key lessons learned (Firestore TTL billing nuance, database-level IAM), and thank the guide and evaluators. |

