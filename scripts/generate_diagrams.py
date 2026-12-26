"""Generate crisp PNG diagrams for CloudOps Portfolio Lab (embedded in Final_Report.docx).

Complements the editable Mermaid sources in docs/diagrams/*.mmd.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

OUT = Path("docs/diagrams")
OUT.mkdir(parents=True, exist_ok=True)

PRIMARY = "#0f4c81"
ACCENT = "#0f766e"
BG = "#f8fafc"
LIGHT_BLUE = "#e8f0f8"
LIGHT_TEAL = "#e6fffa"
LIGHT_AMBER = "#fef3c7"
DARK = "#111827"
MUTED = "#4b5563"
BORDER = "#94a3b8"


def _box(ax, x, y, w, h, text, fc=LIGHT_BLUE, ec=PRIMARY, tc=DARK, fontsize=9, lw=1.5, bold=False):
    patch = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.02,rounding_size=0.02",
        facecolor=fc, edgecolor=ec, linewidth=lw,
    )
    ax.add_patch(patch)
    ax.text(
        x + w / 2, y + h / 2, text,
        ha="center", va="center", fontsize=fontsize,
        color=tc, fontweight="bold" if bold else "normal",
    )


def _arrow(ax, x1, y1, x2, y2, label="", color=MUTED):
    arr = FancyArrowPatch(
        (x1, y1), (x2, y2),
        arrowstyle="-|>", mutation_scale=13,
        linewidth=1.3, color=color,
    )
    ax.add_patch(arr)
    if label:
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        ax.text(mx, my + 0.022, label, ha="center", va="bottom", fontsize=7.5, color=MUTED)


def _new_fig(title: str, w=11, h=6.2):
    fig, ax = plt.subplots(figsize=(w, h), dpi=160)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    ax.text(0.5, 0.96, title, ha="center", va="top", fontsize=14, fontweight="bold", color=PRIMARY)
    return fig, ax


def make_architecture():
    fig, ax = _new_fig("CloudOps Portfolio Lab — System Architecture (Zero AWS)")
    _box(ax, 0.03, 0.42, 0.14, 0.16, "Visitor\nBrowser\n(HTTPS)", "#ffffff", DARK, bold=True)
    _box(ax, 0.25, 0.72, 0.19, 0.14, "Firebase Hosting\nCDN (M1)\nSecurity Headers", LIGHT_BLUE, PRIMARY, bold=True)
    _box(ax, 0.25, 0.50, 0.19, 0.14, "Azure Static\nWeb Apps (M8)\nMulti-Cloud Replica", LIGHT_TEAL, ACCENT, bold=True)
    _box(ax, 0.25, 0.28, 0.19, 0.14, "Cloud Run Functions\n2nd gen, Py 3.12\nPOST /feedback (M2)", LIGHT_BLUE, PRIMARY, bold=True)
    _box(ax, 0.25, 0.07, 0.19, 0.14, "Cloud Run\nOps Dashboard (M3)\nFlask :8080, min=0", LIGHT_BLUE, PRIMARY, bold=True)

    _box(ax, 0.54, 0.54, 0.19, 0.13, "Secret Manager\nIP Hash Salt\n(No secrets in Git)", LIGHT_AMBER, "#b45309", bold=True)
    _box(ax, 0.54, 0.30, 0.19, 0.16, "Firestore\nNative Mode\nfeedback + rate_limits\nTTL 180d", LIGHT_TEAL, ACCENT, bold=True)
    _box(ax, 0.54, 0.07, 0.19, 0.14, "Artifact Registry\nDocker Images\nCleanup: Keep 5", LIGHT_BLUE, PRIMARY, bold=True)

    _box(ax, 0.79, 0.62, 0.18, 0.16, "GitHub Actions\nOIDC + WIF (M4)\nZero SA Keys", "#eef2ff", "#4338ca", bold=True)
    _box(ax, 0.79, 0.36, 0.18, 0.16, "Terraform State\nGCS Bucket (M5)\nVersioned + Locked", "#eef2ff", "#4338ca", bold=True)
    _box(ax, 0.79, 0.10, 0.18, 0.18, "Cloud Logging &\nMonitoring (M6)\nDashboard, 8 Alerts\nUSD 1 Budget", LIGHT_AMBER, "#b45309", bold=True)

    _arrow(ax, 0.17, 0.53, 0.25, 0.78, "HTTPS")
    _arrow(ax, 0.17, 0.50, 0.25, 0.57, "HTTPS")
    _arrow(ax, 0.17, 0.47, 0.25, 0.35, "POST JSON")
    _arrow(ax, 0.17, 0.44, 0.25, 0.14, "GET /health")
    _arrow(ax, 0.44, 0.38, 0.54, 0.59, "salt")
    _arrow(ax, 0.44, 0.34, 0.54, 0.38, "R/W")
    _arrow(ax, 0.44, 0.16, 0.54, 0.33, "counts")
    _arrow(ax, 0.54, 0.14, 0.44, 0.14, "pull")
    _arrow(ax, 0.79, 0.66, 0.73, 0.16, "push SHA")
    _arrow(ax, 0.88, 0.62, 0.88, 0.52, "plan/apply")
    _arrow(ax, 0.73, 0.33, 0.79, 0.22, "metrics")

    fig.savefig(OUT / "01_architecture.png", bbox_inches="tight")
    plt.close(fig)


def make_cicd():
    fig, ax = _new_fig("CI/CD Pipeline Flowchart — GitHub Actions (Keyless OIDC + Canary)")
    steps = [
        (0.03, 0.70, 0.18, 0.15, "1. Push / PR\nto GitHub"),
        (0.24, 0.70, 0.18, 0.15, "2. Lint\nflake8, hadolint\ntflint"),
        (0.45, 0.70, 0.18, 0.15, "3. Unit Tests\npytest\n(M2, M3, Audit)"),
        (0.66, 0.70, 0.18, 0.15, "4. Build & Scan\nDocker (<200MB)\nGitleaks"),
    ]
    for x, y, w, h, txt in steps:
        _box(ax, x, y, w, h, txt, LIGHT_BLUE, PRIMARY, bold=True)
    _arrow(ax, 0.21, 0.775, 0.24, 0.775)
    _arrow(ax, 0.42, 0.775, 0.45, 0.775)
    _arrow(ax, 0.63, 0.775, 0.66, 0.775)

    _box(ax, 0.86, 0.70, 0.11, 0.15, "Pass?", LIGHT_AMBER, "#b45309", bold=True)
    _arrow(ax, 0.84, 0.775, 0.86, 0.775)

    _box(ax, 0.82, 0.43, 0.15, 0.14, "BLOCK\nDEPLOY\n(FR-8)", "#fee2e2", "#b91c1c", bold=True)
    _arrow(ax, 0.915, 0.70, 0.915, 0.57, "No")

    _box(ax, 0.03, 0.43, 0.26, 0.14, "PR Only:\nterraform fmt/validate/plan\nPost Plan Comment", LIGHT_TEAL, ACCENT, bold=True)
    _arrow(ax, 0.86, 0.73, 0.16, 0.57, "Yes (PR)")

    main_steps = [
        (0.03, 0.12, 0.17, 0.16, "main: Auth\nOIDC + WIF\nNo SA Keys"),
        (0.22, 0.12, 0.17, 0.16, "Push SHA Image\nArtifact Registry\n+ TF Apply"),
        (0.41, 0.12, 0.17, 0.16, "Deploy Canary\n--no-traffic\nProbe /health"),
        (0.60, 0.12, 0.17, 0.16, "Pass? Shift\n100% Traffic\n(Else Rollback)"),
        (0.79, 0.12, 0.18, 0.16, "Deploy Site\nFirebase Hosting\n& Azure SWA"),
    ]
    for x, y, w, h, txt in main_steps:
        _box(ax, x, y, w, h, txt, "#eef2ff", "#4338ca", bold=True)
    _arrow(ax, 0.20, 0.20, 0.22, 0.20)
    _arrow(ax, 0.39, 0.20, 0.41, 0.20)
    _arrow(ax, 0.58, 0.20, 0.60, 0.20)
    _arrow(ax, 0.77, 0.20, 0.79, 0.20)
    _arrow(ax, 0.68, 0.43, 0.115, 0.28, "Yes (main)")

    fig.savefig(OUT / "02_cicd_flowchart.png", bbox_inches="tight")
    plt.close(fig)


def make_simple_flow(filename: str, title: str, boxes: list, arrows: list):
    fig, ax = _new_fig(title)
    for b in boxes:
        _box(ax, *b)
    for a in arrows:
        _arrow(ax, *a)
    fig.savefig(OUT / filename, bbox_inches="tight")
    plt.close(fig)


def make_er():
    fig, ax = _new_fig("Firestore Data Model (ER Diagram) — Native Mode")
    _box(
        ax, 0.06, 0.18, 0.40, 0.66,
        "COLLECTION: feedback\n"
        "──────────────────────────\n"
        "PK  message_id : string (UUID v4)\n"
        "    name       : string (2-80 chars)\n"
        "    email      : string (validated)\n"
        "    message    : string (<=1000 chars)\n"
        "    created_at : string (UTC ISO-8601)\n"
        "    status     : NEW | READ | ARCHIVED\n"
        "    source_ip_hash : string (SHA-256)\n"
        "    ttl        : timestamp (+180 days)",
        LIGHT_BLUE, PRIMARY, fontsize=9.5,
    )
    _box(
        ax, 0.56, 0.28, 0.38, 0.46,
        "COLLECTION: rate_limits\n"
        "──────────────────────────\n"
        "PK  doc_id : {ip_hash}_{window}\n"
        "    source_ip_hash : string (SHA-256)\n"
        "    window_start   : int (epoch s)\n"
        "    count          : int (max 5/60s)\n"
        "    ttl            : timestamp (+1h)",
        LIGHT_TEAL, ACCENT, fontsize=9.5,
    )
    _arrow(ax, 0.46, 0.51, 0.56, 0.51, "throttled by\nsource_ip_hash")
    ax.text(
        0.5, 0.08,
        "Security Rules: allow read, write: if false; (All direct client access denied)",
        ha="center", va="center", fontsize=9.5, fontweight="bold", color="#b91c1c",
    )
    fig.savefig(OUT / "08_er_diagram.png", bbox_inches="tight")
    plt.close(fig)


def make_terraform():
    fig, ax = _new_fig("Terraform Module Architecture (GCS Remote State, Locked)")
    _box(ax, 0.34, 0.72, 0.32, 0.14, "Root Module: infra/main.tf\nBackend: GCS (versioned, .tflock)", "#eef2ff", "#4338ca", bold=True)
    mods = [
        (0.02, 0.36, 0.18, 0.18, "modules/\nstatic_site\n\nFirebase Project\n& Hosting Site"),
        (0.22, 0.36, 0.18, 0.18, "modules/\ndatabase\n\nFirestore Native\nTTL + Isolation DB"),
        (0.42, 0.36, 0.18, 0.18, "modules/\nfeedback_api\n\nSA + Secret Salt\n2nd Gen Function"),
        (0.62, 0.36, 0.18, 0.18, "modules/\ncontainer_service\n\nArtifact Registry\nCloud Run v2"),
        (0.82, 0.36, 0.16, 0.18, "modules/\nobservability\n\nLogs, Dashboard\n8 Alerts, Budget"),
    ]
    for x, y, w, h, txt in mods:
        _box(ax, x, y, w, h, txt, LIGHT_BLUE, PRIMARY, fontsize=8.5, bold=True)
        _arrow(ax, 0.50, 0.72, x + w / 2, y + h)
    _box(ax, 0.20, 0.08, 0.60, 0.14, "Bootstrap (Outside TF State): scripts/bootstrap.ps1 | .sh\nCreates State Bucket + GitHub OIDC Workload Identity Pool & Provider", LIGHT_AMBER, "#b45309", bold=True)
    fig.savefig(OUT / "13_terraform_modules.png", bbox_inches="tight")
    plt.close(fig)


def make_wireframes():
    fig, ax = _new_fig("UI Wireframes — Desktop (1280px) & Mobile (375px)")
    # Desktop outline
    _box(ax, 0.04, 0.08, 0.60, 0.80, "", "#ffffff", DARK, lw=1.8)
    ax.text(0.34, 0.895, "Desktop (1280 px)", ha="center", va="bottom", fontsize=10, fontweight="bold", color=PRIMARY)
    _box(ax, 0.06, 0.77, 0.56, 0.08, "Nav: Brand | Projects | Stack | Contact | Dashboard CTA", LIGHT_BLUE, PRIMARY, fontsize=8)
    _box(ax, 0.06, 0.58, 0.34, 0.16, "Hero: Title, Lead,\nExplore & Feedback CTAs", BG, BORDER, fontsize=8)
    _box(ax, 0.42, 0.58, 0.20, 0.16, "Key Signals\nPanel", LIGHT_TEAL, ACCENT, fontsize=8)
    for i in range(4):
        _box(ax, 0.06 + i * 0.142, 0.43, 0.13, 0.11, f"M{i+1}\nCard", BG, BORDER, fontsize=7.5)
        _box(ax, 0.06 + i * 0.142, 0.30, 0.13, 0.11, f"M{i+5}\nCard", BG, BORDER, fontsize=7.5)
    _box(ax, 0.06, 0.11, 0.56, 0.16, "Contact Form: Name | Email | Message | Inline Validation | Submit", BG, BORDER, fontsize=8)

    # Mobile outline
    _box(ax, 0.72, 0.08, 0.23, 0.80, "", "#ffffff", DARK, lw=1.8)
    ax.text(0.835, 0.895, "Mobile (375 px)", ha="center", va="bottom", fontsize=10, fontweight="bold", color=PRIMARY)
    _box(ax, 0.74, 0.78, 0.19, 0.07, "Brand + Menu", LIGHT_BLUE, PRIMARY, fontsize=7.5)
    _box(ax, 0.74, 0.62, 0.19, 0.13, "Hero Stacked\n+ Signals", BG, BORDER, fontsize=7.5)
    _box(ax, 0.74, 0.46, 0.19, 0.13, "Single-Col\nModule Cards", BG, BORDER, fontsize=7.5)
    _box(ax, 0.74, 0.24, 0.19, 0.19, "Full-Width\nContact Form\n+ Status Box", BG, BORDER, fontsize=7.5)
    _box(ax, 0.74, 0.11, 0.19, 0.09, "No Horizontal\nScroll", LIGHT_TEAL, ACCENT, fontsize=7.5, bold=True)

    fig.savefig(OUT / "14_wireframes.png", bbox_inches="tight")
    plt.close(fig)


def main():
    make_architecture()
    make_cicd()
    make_er()
    make_terraform()
    make_wireframes()

    make_simple_flow(
        "04_dfd_level0.png", "DFD Level 0 — Context Diagram",
        [
            (0.04, 0.42, 0.20, 0.18, "Portfolio\nVisitor", LIGHT_BLUE, PRIMARY, DARK, 10, 1.5, True),
            (0.39, 0.35, 0.22, 0.32, "0.0\nCloudOps\nPortfolio Lab", "#eef2ff", "#4338ca", DARK, 11, 2.0, True),
            (0.76, 0.56, 0.20, 0.16, "Cloud Logging &\nMonitoring", LIGHT_AMBER, "#b45309", DARK, 9, 1.5, True),
            (0.76, 0.24, 0.20, 0.16, "Operator /\nNancy Verma", LIGHT_TEAL, ACCENT, DARK, 9, 1.5, True),
        ],
        [
            (0.24, 0.55, 0.39, 0.55, "HTTPS / Feedback JSON"),
            (0.39, 0.45, 0.24, 0.45, "Pages / 201 / 400 / 429"),
            (0.61, 0.56, 0.76, 0.64, "logs & metrics"),
            (0.86, 0.56, 0.86, 0.40, "alerts"),
            (0.76, 0.32, 0.61, 0.42, "TF & audit"),
        ],
    )

    make_simple_flow(
        "05_dfd_level1.png", "DFD Level 1 — Internal Data Flows",
        [
            (0.03, 0.68, 0.18, 0.15, "1.0 Static CDN\nFirebase / Azure", LIGHT_BLUE, PRIMARY, DARK, 8.5, 1.4, True),
            (0.03, 0.40, 0.18, 0.15, "2.0 Validator\n& Sanitiser", LIGHT_BLUE, PRIMARY, DARK, 8.5, 1.4, True),
            (0.28, 0.40, 0.18, 0.15, "3.0 IP Hash &\nRate Limit Check", LIGHT_AMBER, "#b45309", DARK, 8.5, 1.4, True),
            (0.53, 0.40, 0.18, 0.15, "4.0 Persist\nFeedback Doc", LIGHT_BLUE, PRIMARY, DARK, 8.5, 1.4, True),
            (0.78, 0.40, 0.18, 0.15, "D1: feedback\nCollection", LIGHT_TEAL, ACCENT, DARK, 8.5, 1.4, True),
            (0.28, 0.14, 0.18, 0.15, "D2: rate_limits\nCollection", LIGHT_TEAL, ACCENT, DARK, 8.5, 1.4, True),
            (0.78, 0.14, 0.18, 0.15, "5.0 Aggregate\n/stats & /", LIGHT_BLUE, PRIMARY, DARK, 8.5, 1.4, True),
            (0.53, 0.68, 0.22, 0.15, "6.0 Structured Logs\n& Cloud Monitoring", LIGHT_AMBER, "#b45309", DARK, 8.5, 1.4, True),
        ],
        [
            (0.21, 0.475, 0.28, 0.475, ""),
            (0.46, 0.475, 0.53, 0.475, ""),
            (0.71, 0.475, 0.78, 0.475, ""),
            (0.37, 0.40, 0.37, 0.29, "R/W"),
            (0.87, 0.40, 0.87, 0.29, "counts"),
            (0.62, 0.55, 0.64, 0.68, "JSON"),
            (0.21, 0.755, 0.53, 0.755, "uptime"),
        ],
    )

    make_simple_flow(
        "06_class_diagram.png", "UML Class Diagram — Feedback API (M2)",
        [
            (0.05, 0.30, 0.28, 0.44, "FeedbackHandler\n──────────────────\n- repository\n- allowed_origins\n- ip_salt\n──────────────────\n+ handle(request)\n- _cors_headers(origin)\n- _extract_client_ip()", LIGHT_BLUE, PRIMARY, DARK, 8.5, 1.6, False),
            (0.38, 0.52, 0.27, 0.30, "Validator\n──────────────────\n+ sanitize_text(val)\n+ validate_payload(d)", LIGHT_TEAL, ACCENT, DARK, 8.5, 1.6, False),
            (0.38, 0.14, 0.28, 0.32, "FeedbackRepository\n──────────────────\n- db, rate_limit_max\n──────────────────\n+ check_and_increment_...\n+ save_feedback(...)", LIGHT_TEAL, ACCENT, DARK, 8.5, 1.6, False),
            (0.72, 0.19, 0.23, 0.22, "FirestoreClient\n(google-cloud-\nfirestore)", LIGHT_AMBER, "#b45309", DARK, 8.5, 1.6, True),
        ],
        [
            (0.33, 0.60, 0.38, 0.67, "uses"),
            (0.33, 0.44, 0.38, 0.30, "uses"),
            (0.66, 0.30, 0.72, 0.30, "persists"),
        ],
    )

    make_simple_flow(
        "07_sequence_diagram.png", "Sequence Diagram — Feedback Submission Flow",
        [
            (0.04, 0.78, 0.14, 0.10, "Visitor", LIGHT_BLUE, PRIMARY, DARK, 9, 1.5, True),
            (0.24, 0.78, 0.16, 0.10, "Firebase\nHosting", LIGHT_BLUE, PRIMARY, DARK, 9, 1.5, True),
            (0.46, 0.78, 0.17, 0.10, "Feedback API\n(2nd gen)", LIGHT_BLUE, PRIMARY, DARK, 9, 1.5, True),
            (0.69, 0.78, 0.13, 0.10, "Secret\nManager", LIGHT_AMBER, "#b45309", DARK, 8.5, 1.5, True),
            (0.86, 0.78, 0.11, 0.10, "Firestore", LIGHT_TEAL, ACCENT, DARK, 9, 1.5, True),
        ],
        [
            (0.11, 0.66, 0.32, 0.66, "1. GET / (HTTPS)"),
            (0.32, 0.58, 0.11, 0.58, "2. 200 HTML/CSS/JS"),
            (0.11, 0.48, 0.54, 0.48, "3. OPTIONS /feedback"),
            (0.54, 0.41, 0.11, 0.41, "4. 204 CORS headers"),
            (0.11, 0.32, 0.54, 0.32, "5. POST /feedback (JSON)"),
            (0.54, 0.25, 0.75, 0.25, "6. IP_HASH_SALT"),
            (0.54, 0.18, 0.91, 0.18, "7. rate_limits + feedback (TTL 180d)"),
            (0.54, 0.10, 0.11, 0.10, "8. 201 Created / 400 / 429 / 500"),
        ],
    )

    make_simple_flow(
        "10_state_diagram.png", "State Diagram — Feedback Record Lifecycle",
        [
            (0.06, 0.44, 0.16, 0.16, "NEW\n(Default on 201)", LIGHT_BLUE, PRIMARY, DARK, 9, 1.6, True),
            (0.34, 0.62, 0.16, 0.16, "READ\n(Reviewed)", LIGHT_TEAL, ACCENT, DARK, 9, 1.6, True),
            (0.34, 0.26, 0.16, 0.16, "ARCHIVED\n(Closed)", BG, BORDER, DARK, 9, 1.6, True),
            (0.68, 0.44, 0.22, 0.16, "EXPIRED\n(TTL +180 days\nAuto-Purged)", LIGHT_AMBER, "#b45309", DARK, 9, 1.6, True),
        ],
        [
            (0.22, 0.56, 0.34, 0.68, "review"),
            (0.22, 0.48, 0.34, 0.36, "dismiss"),
            (0.42, 0.62, 0.42, 0.42, "archive"),
            (0.50, 0.70, 0.68, 0.56, "TTL"),
            (0.50, 0.34, 0.68, 0.48, "TTL"),
        ],
    )

    print("Generated diagrams:", sorted(p.name for p in OUT.glob("*.png")))


if __name__ == "__main__":
    main()

