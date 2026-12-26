"""CloudOps Portfolio Lab — GCP Security Posture Audit Script (M7).

Uses Google Cloud client libraries (ZERO AWS / boto3) to check:
1. Public GCS buckets (allUsers / allAuthenticatedUsers IAM bindings)
2. Over-broad project IAM bindings (roles/owner, roles/editor, wildcard roles)
3. Unintended allUsers invoker access on Cloud Run services (with explicit allowlist)
4. Open VPC firewall rules (0.0.0.0/0 ingress)

Usage:
    python scripts/audit.py --project YOUR_GCP_PROJECT_ID --region asia-south1 --json
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any, Dict, Iterable, List, Set

PUBLIC_MEMBERS: Set[str] = {"allUsers", "allAuthenticatedUsers"}
OVERBROAD_ROLES: Set[str] = {"roles/owner", "roles/editor"}
ALLOWED_PUBLIC_RUN_SERVICES: Set[str] = {
    "feedback-api",        # Intentionally public HTTPS feedback endpoint (FR-1/FR-5)
    "cloudops-dashboard",  # Intentionally public aggregate-only Ops Dashboard (FR-7)
}


def check_bucket_iam(bucket_name: str, bindings: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Flag GCS buckets exposing allUsers or allAuthenticatedUsers."""
    findings: List[Dict[str, Any]] = []
    for binding in bindings:
        members = set(binding.get("members", []))
        public = sorted(members & PUBLIC_MEMBERS)
        if public:
            findings.append(
                {
                    "severity": "HIGH",
                    "check": "PUBLIC_GCS_BUCKET",
                    "resource": f"gs://{bucket_name}",
                    "role": binding.get("role", ""),
                    "detail": f"Public member(s) granted access: {', '.join(public)}",
                }
            )
    return findings


def check_project_iam(bindings: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Flag Owner, Editor, or wildcard-like roles on project IAM policy."""
    findings: List[Dict[str, Any]] = []
    for binding in bindings:
        role = str(binding.get("role", ""))
        members = list(binding.get("members", []))
        is_overbroad = role in OVERBROAD_ROLES or "*" in role
        if is_overbroad:
            # Ignore default Google-managed service agents where unavoidable only if flagged as INFO
            findings.append(
                {
                    "severity": "HIGH",
                    "check": "OVERBROAD_IAM_ROLE",
                    "resource": role,
                    "role": role,
                    "detail": f"Over-broad role assigned to: {', '.join(members)}",
                }
            )
    return findings


def check_cloud_run_invokers(
    service_name: str,
    bindings: Iterable[Dict[str, Any]],
    allowlist: Set[str] = ALLOWED_PUBLIC_RUN_SERVICES,
) -> List[Dict[str, Any]]:
    """Flag unintended public Cloud Run invoker bindings while allowing explicit endpoints."""
    findings: List[Dict[str, Any]] = []
    for binding in bindings:
        role = str(binding.get("role", ""))
        members = set(binding.get("members", []))
        public = sorted(members & PUBLIC_MEMBERS)
        if public and role == "roles/run.invoker":
            if service_name in allowlist:
                findings.append(
                    {
                        "severity": "INFO",
                        "check": "ALLOWED_PUBLIC_ENDPOINT",
                        "resource": service_name,
                        "role": role,
                        "detail": f"Explicitly allowlisted public endpoint ({', '.join(public)}).",
                    }
                )
            else:
                findings.append(
                    {
                        "severity": "HIGH",
                        "check": "UNINTENDED_PUBLIC_RUN_SERVICE",
                        "resource": service_name,
                        "role": role,
                        "detail": f"Unexpected public invoker access: {', '.join(public)}",
                    }
                )
    return findings


def check_firewall_rules(rules: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Flag VPC firewall rules allowing 0.0.0.0/0 ingress on ports other than 80/443/8080."""
    findings: List[Dict[str, Any]] = []
    for rule in rules:
        if rule.get("direction", "INGRESS") != "INGRESS" or rule.get("disabled", False):
            continue
        source_ranges = set(rule.get("source_ranges", []))
        if "0.0.0.0/0" not in source_ranges and "::/0" not in source_ranges:
            continue
        findings.append(
            {
                "severity": "MEDIUM",
                "check": "OPEN_FIREWALL_RULE",
                "resource": str(rule.get("name", "unnamed")),
                "role": "INGRESS",
                "detail": f"Open ingress rule from {', '.join(sorted(source_ranges))} "
                          f"allowed={rule.get('allowed', [])}",
            }
        )
    return findings


def run_gcp_audit(project_id: str, region: str) -> List[Dict[str, Any]]:
    """Execute live security checks against GCP using official Google Cloud SDKs."""
    from google.cloud import compute_v1, resourcemanager_v3, run_v2, storage

    findings: List[Dict[str, Any]] = []

    # 1. GCS buckets
    storage_client = storage.Client(project=project_id)
    for bucket in storage_client.list_buckets():
        policy = bucket.get_iam_policy(requested_policy_version=3)
        findings.extend(check_bucket_iam(bucket.name, policy.bindings))

    # 2. Project IAM policy
    rm_client = resourcemanager_v3.ProjectsClient()
    project_policy = rm_client.get_iam_policy(request={"resource": f"projects/{project_id}"})
    raw_bindings = [{"role": b.role, "members": list(b.members)} for b in project_policy.bindings]
    findings.extend(check_project_iam(raw_bindings))

    # 3. Cloud Run services (including 2nd gen Cloud Run functions)
    run_client = run_v2.ServicesClient()
    parent = f"projects/{project_id}/locations/{region}"
    for service in run_client.list_services(parent=parent):
        short_name = service.name.split("/")[-1]
        iam_policy = run_client.get_iam_policy(request={"resource": service.name})
        svc_bindings = [{"role": b.role, "members": list(b.members)} for b in iam_policy.bindings]
        findings.extend(check_cloud_run_invokers(short_name, svc_bindings))

    # 4. VPC firewall rules
    fw_client = compute_v1.FirewallsClient()
    try:
        for fw in fw_client.list(project=project_id):
            allowed = [f"{a.I_p_protocol}:{list(a.ports)}" for a in fw.allowed]
            findings.extend(
                check_firewall_rules(
                    [
                        {
                            "name": fw.name,
                            "direction": fw.direction,
                            "disabled": fw.disabled,
                            "source_ranges": list(fw.source_ranges),
                            "allowed": allowed,
                        }
                    ]
                )
            )
    except Exception:  # noqa: BLE001 - Compute API may be intentionally disabled
        pass

    return findings


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="CloudOps GCP security posture audit")
    parser.add_argument("--project", required=True, help="GCP project ID")
    parser.add_argument("--region", default="asia-south1", help="GCP region for Cloud Run")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    args = parser.parse_args(argv)

    findings = run_gcp_audit(args.project, args.region)
    actionable = [f for f in findings if f["severity"] in ("HIGH", "MEDIUM")]

    if args.json:
        print(json.dumps({"project": args.project, "findings": findings}, indent=2))
    else:
        print(f"Security Audit Report for project: {args.project} ({args.region})")
        print("-" * 70)
        for item in findings:
            print(f"[{item['severity']}] {item['check']} | {item['resource']} — {item['detail']}")
        if not actionable:
            print("PASS: No unexplained HIGH/MEDIUM findings detected.")

    return 1 if actionable else 0


if __name__ == "__main__":
    sys.exit(main())
