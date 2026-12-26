"""Unit tests for the CloudOps SRE Monitoring & Log Analysis Engine."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))

from app import create_app  # noqa: E402
from local_store import LocalFirestoreClient  # noqa: E402
from monitoring import MonitoringEngine  # noqa: E402


def _make_client(tmp_path: Path):
    db_file = tmp_path / "test_obs.db"
    db = LocalFirestoreClient(db_path=db_file)
    mon = MonitoringEngine(db_path=db_file)
    app = create_app(db_client=db, source_mode="sqlite-test", monitor=mon)
    return app.test_client(), mon


def test_structured_logs_filter_and_export(tmp_path: Path) -> None:
    client, _ = _make_client(tmp_path)

    r1 = client.post("/api/test-event", json={"type": "error"})
    assert r1.status_code == 201
    r2 = client.post("/api/test-event", json={"type": "warning"})
    assert r2.status_code == 201

    logs_resp = client.get("/api/logs?severity=ERROR")
    assert logs_resp.status_code == 200
    data = logs_resp.get_json()
    assert data["count"] >= 1
    assert all(item["severity"] == "ERROR" for item in data["logs"])

    csv_resp = client.get("/api/logs/export?format=csv")
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.headers["Content-Type"]
    assert "severity,component" in csv_resp.get_data(as_text=True)


def test_analytics_alert_firing_and_anomaly_detection(tmp_path: Path) -> None:
    client, _ = _make_client(tmp_path)

    # Trigger 500 error & slow latency spike
    client.post("/api/test-event", json={"type": "error"})
    client.post("/api/test-event", json={"type": "latency"})

    an = client.get("/api/logs/analytics?window=5")
    assert an.status_code == 200
    body = an.get_json()
    assert body["golden_signals"]["errors_5xx"] >= 1
    assert body["firing_alerts"] >= 1
    assert any(a["state"] == "FIRING" for a in body["alerts"])
    assert len(body["anomalies"]) >= 1


def test_prometheus_metrics_endpoint(tmp_path: Path) -> None:
    client, _ = _make_client(tmp_path)
    resp = client.get("/metrics")
    assert resp.status_code == 200
    text = resp.get_data(as_text=True)
    assert "cloudops_http_requests_total" in text
    assert "cloudops_system_cpu_percent" in text
    assert "cloudops_feedback_total" in text
    assert "cloudops_active_alerts" in text

