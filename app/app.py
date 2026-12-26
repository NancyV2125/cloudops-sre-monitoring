"""CloudOps SRE Monitoring, Log Analysis & Ops Platform (Flask + psutil + Prometheus).

Listens on 0.0.0.0:8080 (via Gunicorn in production on Cloud Run).
Exposes:
- GET  /                    : Professional multi-tab SRE Monitoring & Log Analysis Console
- GET  /health              : {"status": "UP"}
- GET  /stats               : Aggregate feedback counts only — never returns personal data (PII)
- GET  /metrics             : Prometheus text-format scrape endpoint (open-source standard)
- GET  /api/logs            : Searchable, filterable structured logs (?severity=&component=&q=&limit=)
- GET  /api/logs/analytics  : Golden Signals, status codes, anomalies, alert rules, host telemetry
- GET  /api/logs/export     : Downloadable JSON or CSV log export (?format=json|csv)
- POST /api/test-event      : Inject a real structured event (info/warning/error/latency) for alert testing
- POST /feedback            : Real FeedbackHandler (M2) with validation, sanitisation, IP hash, 429 & TTL
- OPTIONS /feedback         : Strict CORS preflight handler
"""

from __future__ import annotations

import json
import logging
import os
import sys
import time
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from flask import Flask, Response, g, jsonify, render_template, request

APP_DIR = Path(__file__).resolve().parent
ROOT_DIR = APP_DIR.parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))
FUNCTIONS_DIR = ROOT_DIR / "functions" / "feedback_api"
if FUNCTIONS_DIR.exists() and str(FUNCTIONS_DIR) not in sys.path:
    sys.path.insert(0, str(FUNCTIONS_DIR))

from local_store import LocalFirestoreClient  # noqa: E402
from monitoring import MonitoringEngine  # noqa: E402
import main as feedback_main  # noqa: E402

logger = logging.getLogger("cloudops_dashboard")
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(handler)
logger.setLevel(os.getenv("LOG_LEVEL", "INFO"))

APP_START_TIME = time.time()
LOCAL_DB_PATH = os.getenv("LOCAL_DB_PATH", str(ROOT_DIR / "local_data" / "cloudops_lab.db"))

DEFAULT_LOCAL_ORIGINS = [
    "http://127.0.0.1:8000",
    "http://localhost:8000",
    "http://127.0.0.1:8080",
    "http://localhost:8080",
]


def log_structured(severity: str, message: str, **fields: Any) -> None:
    """Emit a single-line JSON structured log compatible with Cloud Logging."""
    entry = {
        "severity": severity.upper(),
        "message": message,
        "component": "cloudops-dashboard",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    entry.update(fields)
    logger.info(json.dumps(entry, default=str))


def _create_db_client() -> tuple[Any, str]:
    """Return (db_client, source_mode) using Firestore in cloud or SQLite locally."""
    use_firestore = os.getenv("ENABLE_FIRESTORE", "false").lower() == "true"
    if use_firestore:
        from google.cloud import firestore  # lazy import

        database_id = os.getenv("FIRESTORE_DATABASE_ID", "(default)")
        return firestore.Client(database=database_id), "firestore"
    return LocalFirestoreClient(db_path=LOCAL_DB_PATH), "sqlite-local"


def _compute_stats(db_client: Any, source_mode: str) -> Dict[str, Any]:
    """Aggregate feedback counts only — never returns name, email, message, or IP."""
    now_utc = datetime.now(timezone.utc)
    days = [(now_utc - timedelta(days=offset)).strftime("%Y-%m-%d") for offset in range(6, -1, -1)]
    daily_counter: Counter[str] = Counter({d: 0 for d in days})
    status_counter: Counter[str] = Counter({"NEW": 0, "READ": 0, "ARCHIVED": 0})
    total = 0

    try:
        docs = db_client.collection("feedback").select(["status", "created_at"]).stream()
        for doc in docs:
            data = doc.to_dict() or {}
            total += 1
            st = str(data.get("status", "NEW")).upper()
            if st in status_counter:
                status_counter[st] += 1
            else:
                status_counter["NEW"] += 1
            created_raw = str(data.get("created_at", ""))[:10]
            if created_raw in daily_counter:
                daily_counter[created_raw] += 1
    except Exception as exc:  # noqa: BLE001
        log_structured(
            "WARNING",
            "Stats query unavailable; returning zero counts",
            error_type=type(exc).__name__,
            error=str(exc),
        )
        source_mode = f"{source_mode}-unavailable"

    return {
        "total_feedback": total,
        "by_status": {
            "NEW": status_counter["NEW"],
            "READ": status_counter["READ"],
            "ARCHIVED": status_counter["ARCHIVED"],
        },
        "daily_trend": [{"date": d, "count": daily_counter[d]} for d in days],
        "data_source": source_mode,
        "service": os.getenv("K_SERVICE", "cloudops-dashboard"),
        "revision": os.getenv("K_REVISION", "local-live"),
        "version": os.getenv("APP_VERSION", "2.0.0"),
        "uptime_seconds": int(time.time() - APP_START_TIME),
        "generated_at": now_utc.isoformat(),
    }


def _default_deployments(source_mode: str) -> List[Dict[str, str]]:
    """Return component deployment status rows for the dashboard table."""
    is_local = source_mode.startswith("sqlite")
    return [
        {
            "component": "Frontend Client (M1)",
            "platform": "Local HTTP (:8000)" if is_local else "Firebase Hosting",
            "status": "UP" if is_local else os.getenv("STATUS_FRONTEND", "Configured"),
            "version": os.getenv("APP_VERSION", "2.0.0"),
        },
        {
            "component": "Feedback API (M2)",
            "platform": "Local WSGI (/feedback)" if is_local else "Cloud Run functions (2nd gen)",
            "status": "UP",
            "version": os.getenv("API_VERSION", "1.0.0"),
        },
        {
            "component": "SRE Monitoring Console (M3/M6)",
            "platform": "Flask + psutil (:8080)" if is_local else "Cloud Run",
            "status": "UP",
            "version": os.getenv("K_REVISION", "local-live"),
        },
        {
            "component": "Telemetry & Log Store (M5/M6)",
            "platform": "SQLite WAL + Prometheus" if is_local else "Firestore + Cloud Logging",
            "status": "UP",
            "version": "TTL 180d",
        },
        {
            "component": "Multi-Cloud Replica (M8)",
            "platform": "Azure Static Web Apps",
            "status": os.getenv("STATUS_AZURE", "Configured"),
            "version": os.getenv("APP_VERSION", "2.0.0"),
        },
    ]


def _allowed_origins() -> List[str]:
    raw = os.getenv("ALLOWED_ORIGINS", "")
    parsed = [o.strip().rstrip("/") for o in raw.split(",") if o.strip()]
    return parsed if parsed else list(DEFAULT_LOCAL_ORIGINS)


def create_app(
    stats_provider: Optional[Callable[[], Dict[str, Any]]] = None,
    db_client: Optional[Any] = None,
    source_mode: Optional[str] = None,
    monitor: Optional[MonitoringEngine] = None,
) -> Flask:
    """Application factory for the CloudOps SRE Monitoring & Log Analysis Platform."""
    app = Flask(__name__)

    if db_client is None:
        active_db, active_source = _create_db_client()
    else:
        active_db = db_client
        active_source = source_mode or "custom"

    active_monitor = monitor or MonitoringEngine(db_path=LOCAL_DB_PATH)
    active_monitor.log_event(
        "INFO",
        "system",
        f"CloudOps SRE Monitoring Console initialized (source={active_source})",
    )

    rate_max = int(os.getenv("RATE_LIMIT_MAX_REQUESTS", "5"))
    rate_window = int(os.getenv("RATE_LIMIT_WINDOW_SECONDS", "60"))
    repo = feedback_main.FeedbackRepository(
        db_client=active_db,
        rate_limit_max=rate_max,
        rate_limit_window_seconds=rate_window,
    )
    fb_handler = feedback_main.FeedbackHandler(
        repository=repo,
        allowed_origins=_allowed_origins(),
    )

    provider = stats_provider or (lambda: _compute_stats(active_db, active_source))

    @app.before_request
    def _start_timer() -> None:
        g.req_start = time.perf_counter()

    @app.after_request
    def _record_and_secure(response: Any) -> Any:
        elapsed_ms = (time.perf_counter() - getattr(g, "req_start", time.perf_counter())) * 1000.0
        # Avoid feedback loop from polling endpoints filling request volume artificially
        if request.path not in ("/api/logs", "/api/logs/analytics", "/metrics", "/favicon.ico"):
            active_monitor.record_request(
                method=request.method,
                path=request.path,
                status_code=response.status_code,
                latency_ms=elapsed_ms,
            )

        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self' 'unsafe-inline'; "
            "style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
            "connect-src 'self'; frame-ancestors 'none'"
        )
        return response

    @app.get("/health")
    def health() -> Any:
        return jsonify({"status": "UP"}), 200

    @app.get("/stats")
    def stats() -> Any:
        return jsonify(provider()), 200

    @app.get("/metrics")
    def metrics() -> Response:
        fb_total = int(provider().get("total_feedback", 0))
        body = active_monitor.render_prometheus_metrics(feedback_total=fb_total)
        return Response(body, status=200, mimetype="text/plain; version=0.0.4; charset=utf-8")

    @app.get("/api/logs")
    def api_logs() -> Any:
        severity = request.args.get("severity", "")
        component = request.args.get("component", "")
        query = request.args.get("q", "")
        limit = request.args.get("limit", "100")
        try:
            limit_int = int(limit)
        except ValueError:
            limit_int = 100
        logs = active_monitor.query_logs(
            severity=severity,
            component=component,
            query=query,
            limit=limit_int,
        )
        return jsonify({"count": len(logs), "logs": logs}), 200

    @app.get("/api/logs/analytics")
    def api_logs_analytics() -> Any:
        window = request.args.get("window", "5")
        try:
            window_int = max(1, min(int(window), 60))
        except ValueError:
            window_int = 5
        return jsonify(active_monitor.get_analytics(window_minutes=window_int)), 200

    @app.get("/api/logs/export")
    def api_logs_export() -> Response:
        fmt = request.args.get("format", "json").lower()
        severity = request.args.get("severity", "")
        content, mimetype = active_monitor.export_logs(fmt=fmt, severity=severity)
        ext = "csv" if fmt == "csv" else "json"
        return Response(
            content,
            status=200,
            mimetype=mimetype,
            headers={"Content-Disposition": f'attachment; filename="cloudops-logs.{ext}"'},
        )

    @app.post("/api/test-event")
    def api_test_event() -> Any:
        payload = request.get_json(silent=True) or {}
        event_type = str(payload.get("type", "info")).lower()
        if event_type == "error":
            active_monitor.record_request("POST", "/simulated-error", 500, 320.5)
            log_id = active_monitor.log_event(
                "ERROR", "simulator", "Simulated HTTP 500 backend failure for alert verification",
                path="/simulated-error", method="POST", status_code=500, latency_ms=320.5,
            )
        elif event_type == "latency":
            active_monitor.record_request("GET", "/simulated-slow", 200, 1280.4)
            log_id = active_monitor.log_event(
                "WARNING", "simulator", "Simulated slow query latency spike (1280.4 ms)",
                path="/simulated-slow", method="GET", status_code=200, latency_ms=1280.4,
            )
        elif event_type == "warning":
            log_id = active_monitor.log_event(
                "WARNING", "simulator", "Simulated elevated memory threshold warning",
                path="/api/logs/analytics", method="GET", status_code=200, latency_ms=42.1,
            )
        else:
            log_id = active_monitor.log_event(
                "INFO", "simulator", "Simulated routine health audit event",
                path="/health", method="GET", status_code=200, latency_ms=4.2,
            )
        return jsonify({"ok": True, "log_id": log_id, "type": event_type}), 201

    @app.route("/feedback", methods=["POST", "OPTIONS"])
    def feedback() -> Response:
        body, status, headers = fb_handler.handle(request)
        return Response(body, status=status, headers=headers)

    @app.get("/")
    def dashboard() -> str:
        stats_data = provider()
        analytics = active_monitor.get_analytics(window_minutes=5)
        deployments = _default_deployments(str(stats_data.get("data_source", active_source)))
        trend = stats_data.get("daily_trend", [])
        max_count = max([int(p.get("count", 0)) for p in trend] + [1])
        return render_template(
            "dashboard.html",
            stats=stats_data,
            analytics=analytics,
            deployments=deployments,
            trend=trend,
            max_count=max_count,
        )

    return app


app = create_app()

if __name__ == "__main__":
    port = int(os.getenv("PORT", "8080"))
    app.run(host="0.0.0.0", port=port, debug=False)
