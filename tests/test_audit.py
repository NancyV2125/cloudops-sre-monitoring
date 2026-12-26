"""Unit tests for M7 GCP security audit logic (scripts/audit.py)."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import audit  # noqa: E402


def test_flags_public_gcs_bucket() -> None:
    findings = audit.check_bucket_iam(
        "demo-public-bucket",
        [{"role": "roles/storage.objectViewer", "members": ["allUsers"]}],
    )
    assert len(findings) == 1
    assert findings[0]["severity"] == "HIGH"
    assert findings[0]["check"] == "PUBLIC_GCS_BUCKET"


def test_private_gcs_bucket_clean() -> None:
    findings = audit.check_bucket_iam(
        "demo-private-bucket",
        [{"role": "roles/storage.objectViewer", "members": ["serviceAccount:sa@proj.iam.gserviceaccount.com"]}],
    )
    assert findings == []


def test_flags_overbroad_project_iam_roles() -> None:
    findings = audit.check_project_iam(
        [
            {"role": "roles/owner", "members": ["user:a@example.com"]},
            {"role": "roles/editor", "members": ["serviceAccount:bad@proj.iam.gserviceaccount.com"]},
            {"role": "roles/datastore.viewer", "members": ["serviceAccount:good@proj.iam.gserviceaccount.com"]},
        ]
    )
    assert len(findings) == 2
    assert all(f["check"] == "OVERBROAD_IAM_ROLE" for f in findings)


def test_cloud_run_invoker_allowlist() -> None:
    allowed = audit.check_cloud_run_invokers(
        "feedback-api",
        [{"role": "roles/run.invoker", "members": ["allUsers"]}],
    )
    assert len(allowed) == 1
    assert allowed[0]["severity"] == "INFO"
    assert allowed[0]["check"] == "ALLOWED_PUBLIC_ENDPOINT"

    unexpected = audit.check_cloud_run_invokers(
        "internal-admin-svc",
        [{"role": "roles/run.invoker", "members": ["allUsers"]}],
    )
    assert len(unexpected) == 1
    assert unexpected[0]["severity"] == "HIGH"
    assert unexpected[0]["check"] == "UNINTENDED_PUBLIC_RUN_SERVICE"


def test_flags_open_firewall_rule() -> None:
    findings = audit.check_firewall_rules(
        [
            {
                "name": "allow-ssh-world",
                "direction": "INGRESS",
                "disabled": False,
                "source_ranges": ["0.0.0.0/0"],
                "allowed": ["tcp:['22']"],
            }
        ]
    )
    assert len(findings) == 1
    assert findings[0]["check"] == "OPEN_FIREWALL_RULE"

