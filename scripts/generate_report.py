"""Generate docs/Final_Report.docx following GNDEC B.Tech TR-104 report structure.

100% GCP + Firebase Hosting + Azure Static Web Apps (ZERO AWS).
Uses [Guide Name] placeholder and embeds generated PNG diagrams.
Honest about Pending items (no fabricated test data or screenshots).
"""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
DIAGRAMS = ROOT / "docs" / "diagrams"
OUT_PATH = ROOT / "docs" / "Final_Report.docx"

PRIMARY = RGBColor(0x0F, 0x4C, 0x81)


def add_heading(doc: Document, text: str, level: int = 1) -> None:
    h = doc.add_heading(text, level=level)
    for run in h.runs:
        run.font.color.rgb = PRIMARY


def add_table(doc: Document, headers: list[str], rows: list[list[str]]) -> None:
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Light Grid Accent 1"
    hdr = table.rows[0].cells
    for i, text in enumerate(headers):
        hdr[i].text = text
        for p in hdr[i].paragraphs:
            for r in p.runs:
                r.bold = True
    for row in rows:
        cells = table.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = val
    doc.add_paragraph("")


def add_diagram(doc: Document, filename: str, caption: str, width_in: float = 6.2) -> None:
    path = DIAGRAMS / filename
    if path.exists():
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(str(path), width=Inches(width_in))
        cap = doc.add_paragraph(caption)
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for r in cap.runs:
            r.italic = True
            r.font.size = Pt(9.5)


def build_report() -> None:
    doc = Document()

    # -------------------- Title Page --------------------
    t = doc.add_paragraph()
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = t.add_run("\n\nGURU NANAK DEV ENGINEERING COLLEGE, LUDHIANA\n")
    r.bold = True
    r.font.size = Pt(15)
    r.font.color.rgb = PRIMARY

    sub = doc.add_paragraph()
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub.add_run("Department of Computer Science & Engineering\n\n\n").font.size = Pt(12)

    proj = doc.add_paragraph()
    proj.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rp = proj.add_run("CLOUDOPS PORTFOLIO LAB\nServerless Web App + CI/CD + Monitoring + Security\n")
    rp.bold = True
    rp.font.size = Pt(19)
    rp.font.color.rgb = PRIMARY

    course = doc.add_paragraph()
    course.alignment = WD_ALIGN_PARAGRAPH.CENTER
    course.add_run("\nB.Tech Final Training Report (TR-104)\n\n\n").font.size = Pt(13)

    meta = doc.add_paragraph()
    meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
    meta.add_run(
        "Submitted By:\n"
        "Nancy Verma\n"
        "University Roll No.: 2302616\n"
        "B.Tech (Computer Science & Engineering)\n\n"
        "Submitted To:\n"
        "[Guide Name]\n"
        "Department of CSE, GNDEC Ludhiana\n\n"
        "December 2026"
    ).font.size = Pt(11.5)

    doc.add_page_break()

    # -------------------- Certificate & Declaration --------------------
    add_heading(doc, "Certificate", 1)
    doc.add_paragraph(
        "This is to certify that the project report entitled \"CloudOps Portfolio Lab: Serverless Web App + "
        "CI/CD + Monitoring + Security\" submitted by Nancy Verma (University Roll No. 2302616) in partial "
        "fulfillment of the requirements for the award of Bachelor of Technology in Computer Science and "
        "Engineering (TR-104) at Guru Nanak Dev Engineering College, Ludhiana is a bonafide record of work "
        "carried out under my supervision."
    )
    doc.add_paragraph("\n\nGuide Signature: ______________________    [Guide Name]")

    add_heading(doc, "Declaration", 1)
    doc.add_paragraph(
        "I hereby declare that this project report is my original work and uses exclusively Google Cloud "
        "Platform, Firebase Hosting, and Microsoft Azure Static Web Apps (with zero AWS dependencies). "
        "All test results reported as PASS were genuinely executed; items awaiting live cloud accounts or "
        "external CLI tools are transparently marked as Pending."
    )

    add_heading(doc, "Abstract", 1)
    doc.add_paragraph(
        "CloudOps Portfolio Lab demonstrates an end-to-end modern cloud engineering architecture designed to "
        "operate within free-tier quotas while adhering to production reliability and security standards. "
        "The system combines a Firebase Hosting CDN portfolio site (with an Azure Static Web Apps multi-cloud "
        "replica), a Python 3.12 Cloud Run functions (2nd gen) Feedback API backed by Firestore Native mode "
        "with per-IP-hash rate limiting and 180-day TTL policy, a slim non-root Flask Ops Dashboard on Cloud Run, "
        "keyless GitHub Actions CI/CD using Workload Identity Federation with zero-traffic canary smoke tests, "
        "modular Terraform Infrastructure as Code with a versioned GCS state backend, Golden Signals observability "
        "with 8 alert policies and a USD 1 billing budget guard, and a Python security posture audit script."
    )

    doc.add_page_break()

    # -------------------- Chapter 1: Introduction --------------------
    add_heading(doc, "1. Introduction", 1)
    doc.add_paragraph(
        "Modern web applications require not only responsive front-end interfaces and reliable backend APIs, "
        "but also automated infrastructure provisioning, continuous delivery with safe rollback, structured "
        "observability, and least-privilege security controls. CloudOps Portfolio Lab brings these practices "
        "together in a cohesive TR-104 final project built entirely on Google Cloud Platform (GCP), Firebase "
        "Hosting, and Microsoft Azure Static Web Apps."
    )
    add_heading(doc, "1.1 Project Objectives", 2)
    for item in [
        "Deliver a responsive, high-contrast HTTPS portfolio hosted on Firebase Hosting and replicated to Azure Static Web Apps.",
        "Build a validated, sanitised serverless Feedback API on Cloud Run functions (2nd gen, Python 3.12) with Firestore storage and HTTP 429 rate limiting.",
        "Containerise a non-root Flask Ops Dashboard (< 200 MB) on Cloud Run exposing /health and PII-free /stats.",
        "Automate linting, testing, secret scanning, Terraform planning, and canary deployments via GitHub Actions with OIDC/WIF.",
        "Provision and destroy all infrastructure cleanly using modular Terraform backed by a versioned, locked GCS bucket.",
        "Implement structured logging, Golden Signals monitoring, uptime checks, alert policies, and a USD 1 budget alert.",
        "Audit cloud posture automatically using Google Cloud Python SDKs (scripts/audit.py).",
    ]:
        doc.add_paragraph(item, style="List Bullet")

    # -------------------- Chapter 2: System Requirements --------------------
    add_heading(doc, "2. System Requirements", 1)
    add_table(
        doc,
        ["Layer", "Technology / Service", "Key Constraints & Free-Tier Notes"],
        [
            ["Static CDN (Primary)", "Firebase Hosting", "HTTPS, zero public buckets, custom cache/security headers"],
            ["Multi-Cloud Replica", "Azure Static Web Apps (Free)", "Same frontend/ deployed via GitHub Actions"],
            ["Serverless API", "Cloud Run functions (2nd gen), Python 3.12", "max_instance_count=3, min=0, HTTPS trigger"],
            ["Database & Rate Limit", "Firestore (Native mode)", "1 GiB free, 50k reads/day; managed TTL requires billing (ADR-003)"],
            ["Container App", "Cloud Run + Artifact Registry", "Non-root UID 10001, port 8080, cleanup keep 5"],
            ["IaC & State", "Terraform >= 1.6.0, hashicorp/google ~> 8.12", "GCS versioned remote state with native .tflock locking"],
            ["CI/CD", "GitHub Actions + OIDC / WIF", "Zero stored GCP service account keys"],
            ["Observability", "Cloud Logging & Monitoring", "30-day log retention, 8 alerts, USD 1 budget guard"],
            ["Security Audit", "Python scripts/audit.py", "Uses Google Cloud SDKs; zero AWS / boto3"],
        ],
    )

    # -------------------- Chapter 3: Requirement Analysis --------------------
    add_heading(doc, "3. Requirement Analysis (8 Modules & SDLC)", 1)
    doc.add_paragraph(
        "The project follows an iterative-incremental SDLC across eight cohesive modules (M1–M8). "
        "Each increment produces runnable, linted, and testable artifacts verified before advancing."
    )
    add_table(
        doc,
        ["Module", "Scope", "Status"],
        [
            ["M1 Static Front-End", "Accessible HTML5/CSS3/JS portfolio, inline validation, 375 px responsive", "Complete (code built)"],
            ["M2 Feedback API", "Validator, FeedbackRepository, FeedbackHandler, CORS, 429, TTL, deny-all rules", "Complete + unit-tested"],
            ["M3 Container App", "Flask + Gunicorn slim non-root Docker image, /, /health, /stats (no PII)", "Complete + unit-tested"],
            ["M4 CI/CD Pipeline", "GitHub Actions lint/test/build/Gitleaks, PR TF plan, OIDC canary deploy", "Complete (remote run Pending)"],
            ["M5 IaC (Terraform)", "Root + 5 reusable modules + bootstrap scripts (sh/ps1)", "Complete (CLI apply Pending)"],
            ["M6 Observability", "Structured JSON logs, Golden Signals dashboard, 8 alerts, USD 1 budget", "Complete (live check Pending)"],
            ["M7 Security", "Per-component SAs, Secret Manager salt, scripts/audit.py", "Complete + unit-tested"],
            ["M8 Multi-Cloud", "Azure Static Web Apps workflow + comparison doc", "Complete (live deploy Pending)"],
        ],
    )

    # -------------------- Chapter 4: Software Design --------------------
    add_heading(doc, "4. Software Design & Diagrams", 1)
    add_diagram(doc, "01_architecture.png", "Figure 4.1: System Architecture (GCP + Firebase + Azure Static Web Apps)")
    add_diagram(doc, "02_cicd_flowchart.png", "Figure 4.2: CI/CD Pipeline Flowchart with Zero-Traffic Canary Smoke Test")
    add_diagram(doc, "04_dfd_level0.png", "Figure 4.3: DFD Level 0 (Context Diagram)")
    add_diagram(doc, "05_dfd_level1.png", "Figure 4.4: DFD Level 1 (Internal Data Flows)")
    add_diagram(doc, "06_class_diagram.png", "Figure 4.5: UML Class Diagram — Feedback API (M2)")
    add_diagram(doc, "07_sequence_diagram.png", "Figure 4.6: Sequence Diagram — Feedback Submission")
    add_diagram(doc, "08_er_diagram.png", "Figure 4.7: Firestore Data Model (ER Diagram)")
    add_diagram(doc, "10_state_diagram.png", "Figure 4.8: State Diagram — Feedback Document Lifecycle")
    add_diagram(doc, "13_terraform_modules.png", "Figure 4.9: Terraform Module Architecture")
    add_diagram(doc, "14_wireframes.png", "Figure 4.10: Desktop (1280 px) and Mobile (375 px) UI Wireframes")

    add_heading(doc, "4.1 Key Architectural Decisions & Constraints", 2)
    doc.add_paragraph(
        "Firestore IAM permissions apply at the database level rather than per collection; therefore S1 "
        "isolation testing uses a secondary database (portfolio-isolation-test) provisioned by the database "
        "module. Additionally, official Firestore documentation confirms that managed TTL deletes do not "
        "include free usage and require an active billing account, so enable_ttl_policy is exposed as an "
        "explicit boolean Terraform variable defaulting to false (documented in docs/DECISIONS.md ADR-003)."
    )

    # -------------------- Chapter 5: Testing --------------------
    add_heading(doc, "5. Testing & Verification", 1)
    doc.add_paragraph(
        "Automated local checks executed on Python 3.12.10 passed cleanly: flake8 reported zero issues "
        "(exit code 0), and pytest passed all 18 unit tests in 1.70s covering M2 Feedback API (A1–A8, "
        "429 rate limit, name bounds), M3 Ops Dashboard (/health, aggregate-only /stats, / HTML + headers), "
        "and M7 security audit logic (public buckets, broad IAM, Cloud Run allowlist, open firewall rules)."
    )
    add_table(
        doc,
        ["Suite", "Scope", "Result"],
        [
            ["flake8", "app/, functions/, scripts/audit.py, tests/", "PASS (0 errors)"],
            ["pytest (M2 API)", "A1–A8 + 429 rate limit + Validator bounds", "PASS (10/10)"],
            ["pytest (M3 Dashboard)", "/health, /stats (no PII), / HTML + headers", "PASS (3/3)"],
            ["pytest (M7 Audit)", "GCS bucket, IAM roles, Run allowlist, firewall", "PASS (5/5)"],
            ["Live GCP/Azure/Docker/TF", "F1–F6, C1, D1–D4, I1–I3, M1–M3, live S1–S3", "Pending (see docs/TEST_RESULTS.md)"],
        ],
    )

    # -------------------- Chapter 6: Performance & Cost --------------------
    add_heading(doc, "6. Performance & Cost Analysis", 1)
    doc.add_paragraph(
        "Performance benchmark scripts are ready in scripts/perf_test.py. Live latency, cold start, "
        "pipeline duration, and manual-versus-automated deployment timings are marked Pending until live "
        "GCP/Azure deployments are completed. Cost is constrained via min_instance_count=0 on both "
        "Cloud Run and Cloud Run functions, Artifact Registry cleanup policies (keep 5 recent, delete > 30 days), "
        "30-day log retention, and a USD 1 Cloud Billing budget alert."
    )

    # -------------------- Chapter 7: Output Screens --------------------
    add_heading(doc, "7. Output Screens", 1)
    doc.add_paragraph(
        "Screenshots of live deployments are Pending. Use docs/SCREENSHOT_CHECKLIST.md (items S-01 to S-18) "
        "to capture and insert the final screenshots after completing docs/SETUP_FROM_ZERO.md."
    )

    # -------------------- Chapter 8: References --------------------
    add_heading(doc, "8. References", 1)
    for ref in [
        "Google Cloud Run Functions (2nd gen) Documentation — https://cloud.google.com/functions/docs",
        "Google Cloud Firestore Quotas, Limits & TTL Policies — https://cloud.google.com/firestore/quotas",
        "Terraform Google Provider & GCS Backend Documentation — https://registry.terraform.io/providers/hashicorp/google/latest",
        "Firebase Hosting Configuration & Headers — https://firebase.google.com/docs/hosting",
        "Azure Static Web Apps GitHub Actions Deployment — https://learn.microsoft.com/azure/static-web-apps/",
    ]:
        doc.add_paragraph(ref, style="List Bullet")

    doc.save(str(OUT_PATH))
    print(f"Saved report to {OUT_PATH}")


if __name__ == "__main__":
    build_report()

