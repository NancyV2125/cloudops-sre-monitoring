"""Unit tests for M3/M6 CloudOps SRE Monitoring Console."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))

from app import create_app  # noqa: E402


def _mock_stats() -> dict:
    return {
        "total_feedback": 12,
        "by_status": {"NEW": 7, "READ": 3, "ARCHIVED": 2},
        "daily_trend": [
            {"date": "2026-12-20", "count": 1},
            {"date": "2026-12-21", "count": 2},
            {"date": "2026-12-22", "count": 0},
            {"date": "2026-12-23", "count": 3},
            {"date": "2026-12-24", "count": 2},
            {"date": "2026-12-25", "count": 1},
            {"date": "2026-12-26", "count": 3},
        ],
        "data_source": "mock",
        "service": "cloudops-dashboard",
        "revision": "rev-001",
        "version": "2.0.0",
        "uptime_seconds": 42,
        "generated_at": "2026-12-26T09:00:00+00:00",
    }


def test_health_endpoint_returns_up() -> None:
    app = create_app(stats_provider=_mock_stats)
    client = app.test_client()
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.get_json() == {"status": "UP"}


def test_stats_endpoint_returns_aggregate_counts_only() -> None:
    app = create_app(stats_provider=_mock_stats)
    client = app.test_client()
    resp = client.get("/stats")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["total_feedback"] == 12
    assert data["by_status"] == {"NEW": 7, "READ": 3, "ARCHIVED": 2}
    for forbidden in ("name", "email", "message", "source_ip", "source_ip_hash"):
        assert forbidden not in data


def test_dashboard_html_renders_sre_console() -> None:
    app = create_app(stats_provider=_mock_stats)
    client = app.test_client()
    resp = client.get("/")
    assert resp.status_code == 200
    html = resp.get_data(as_text=True)
    assert "CloudOps Monitoring &amp; Log Analysis" in html
    assert "Golden Signals" in html
    assert "Log Explorer" in html
    assert "7-Day Feedback Trend" in html
    assert "<svg" in html
    assert resp.headers["X-Content-Type-Options"] == "nosniff"
    assert resp.headers["X-Frame-Options"] == "DENY"
