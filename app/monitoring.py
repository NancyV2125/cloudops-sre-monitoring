"""CloudOps SRE Monitoring & Log Analysis Engine.

Provides real-time observability backed by SQLite + open-source `psutil`:
- Persistent structured log storage (`structured_logs` table)
- HTTP request telemetry (`request_metrics` table)
- Golden Signals calculation: Traffic (req/min), Error Rate (%), Latency (p50/p95/p99),
  and Saturation (CPU %, Memory %, Disk %)
- Live Alert Rule Evaluator aligned with Terraform M6 alert policies
- Simple anomaly detection (latency spikes & error bursts)
- Prometheus text-format exposition exporter (`/metrics`)
- Log search, filtering, and JSON/CSV export
"""

from __future__ import annotations

import csv
import io
import json
import os
import platform
import sqlite3
import threading
import time
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    import psutil
except ImportError:  # pragma: no cover
    psutil = None  # type: ignore

SEVERITY_LEVELS = ("INFO", "WARNING", "ERROR", "CRITICAL")


def _percentile(values: List[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, int(round((pct / 100.0) * (len(ordered) - 1)))))
    return round(ordered[idx], 2)


class MonitoringEngine:
    """Thread-safe telemetry collector, log analyzer, and alert evaluator."""

    def __init__(self, db_path: str | Path = "local_data/cloudops_lab.db") -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self.start_time = time.time()
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=10)
        conn.execute("PRAGMA journal_mode=WAL;")
        return conn

    def _init_schema(self) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS structured_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    component TEXT NOT NULL,
                    message TEXT NOT NULL,
                    path TEXT,
                    method TEXT,
                    status_code INTEGER,
                    latency_ms REAL,
                    metadata TEXT
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS request_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    epoch REAL NOT NULL,
                    method TEXT NOT NULL,
                    path TEXT NOT NULL,
                    status_code INTEGER NOT NULL,
                    latency_ms REAL NOT NULL
                )
                """
            )
            conn.commit()

    def log_event(
        self,
        severity: str,
        component: str,
        message: str,
        path: Optional[str] = None,
        method: Optional[str] = None,
        status_code: Optional[int] = None,
        latency_ms: Optional[float] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> int:
        sev = severity.upper() if severity.upper() in SEVERITY_LEVELS else "INFO"
        ts = datetime.now(timezone.utc).isoformat()
        meta_json = json.dumps(metadata or {})
        with self._lock, self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO structured_logs
                    (timestamp, severity, component, message, path, method, status_code, latency_ms, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (ts, sev, component, message, path, method, status_code, latency_ms, meta_json),
            )
            conn.commit()
            return int(cur.lastrowid or 0)

    def record_request(
        self,
        method: str,
        path: str,
        status_code: int,
        latency_ms: float,
    ) -> None:
        now = time.time()
        ts = datetime.now(timezone.utc).isoformat()
        rounded = round(float(latency_ms), 2)
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO request_metrics (timestamp, epoch, method, path, status_code, latency_ms)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (ts, now, method, path, int(status_code), rounded),
            )
            conn.commit()

        # Automatically log notable or API requests without noisy polling logs
        if status_code >= 500:
            self.log_event(
                "ERROR", "http-gateway", f"{method} {path} failed with HTTP {status_code}",
                path=path, method=method, status_code=status_code, latency_ms=rounded,
            )
        elif status_code == 429:
            self.log_event(
                "WARNING", "rate-limiter", f"Rate limit triggered (HTTP 429) on {path}",
                path=path, method=method, status_code=status_code, latency_ms=rounded,
            )
        elif status_code >= 400:
            self.log_event(
                "WARNING", "http-gateway", f"{method} {path} returned client error HTTP {status_code}",
                path=path, method=method, status_code=status_code, latency_ms=rounded,
            )
        elif path in ("/feedback", "/api/test-event") or rounded > 200:
            sev = "WARNING" if rounded > 200 else "INFO"
            self.log_event(
                sev, "feedback-api" if path == "/feedback" else "http-gateway",
                f"{method} {path} completed in {rounded} ms (HTTP {status_code})",
                path=path, method=method, status_code=status_code, latency_ms=rounded,
            )

    def get_system_metrics(self) -> Dict[str, Any]:
        """Collect live OS/process metrics via psutil."""
        uptime_s = int(time.time() - self.start_time)
        base = {
            "hostname": platform.node(),
            "os": f"{platform.system()} {platform.release()}",
            "python_version": platform.python_version(),
            "pid": os.getpid(),
            "uptime_seconds": uptime_s,
            "cpu_percent": 0.0,
            "memory_percent": 0.0,
            "memory_used_mb": 0.0,
            "memory_total_mb": 0.0,
            "disk_percent": 0.0,
            "process_rss_mb": 0.0,
        }
        if psutil is None:
            return base
        try:
            vm = psutil.virtual_memory()
            disk = psutil.disk_usage(str(self.db_path.anchor or "/"))
            proc = psutil.Process(os.getpid())
            base.update(
                {
                    "cpu_percent": round(float(psutil.cpu_percent(interval=None)), 1),
                    "memory_percent": round(float(vm.percent), 1),
                    "memory_used_mb": round(vm.used / (1024 * 1024), 1),
                    "memory_total_mb": round(vm.total / (1024 * 1024), 1),
                    "disk_percent": round(float(disk.percent), 1),
                    "process_rss_mb": round(proc.memory_info().rss / (1024 * 1024), 2),
                }
            )
        except Exception:  # noqa: BLE001
            pass
        return base

    def query_logs(
        self,
        severity: str = "",
        component: str = "",
        query: str = "",
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        limit = max(1, min(int(limit), 500))
        clauses: List[str] = []
        params: List[Any] = []
        if severity and severity.upper() in SEVERITY_LEVELS:
            clauses.append("severity = ?")
            params.append(severity.upper())
        if component:
            clauses.append("component = ?")
            params.append(component)
        if query:
            clauses.append("(message LIKE ? OR path LIKE ? OR metadata LIKE ?)")
            like = f"%{query}%"
            params.extend([like, like, like])
        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = f"""
            SELECT id, timestamp, severity, component, message, path, method, status_code, latency_ms, metadata
            FROM structured_logs
            {where_sql}
            ORDER BY id DESC
            LIMIT ?
        """
        params.append(limit)
        with self._lock, self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()
        results: List[Dict[str, Any]] = []
        for row in rows:
            results.append(
                {
                    "id": row[0],
                    "timestamp": row[1],
                    "severity": row[2],
                    "component": row[3],
                    "message": row[4],
                    "path": row[5],
                    "method": row[6],
                    "status_code": row[7],
                    "latency_ms": row[8],
                    "metadata": json.loads(row[9] or "{}"),
                }
            )
        return results

    def export_logs(self, fmt: str = "json", severity: str = "", limit: int = 500) -> tuple[str, str]:
        logs = self.query_logs(severity=severity, limit=limit)
        if fmt.lower() == "csv":
            buf = io.StringIO()
            writer = csv.writer(buf)
            writer.writerow(["id", "timestamp", "severity", "component", "method", "path",
                             "status_code", "latency_ms", "message"])
            for item in logs:
                writer.writerow([
                    item["id"], item["timestamp"], item["severity"], item["component"],
                    item["method"] or "", item["path"] or "",
                    item["status_code"] if item["status_code"] is not None else "",
                    item["latency_ms"] if item["latency_ms"] is not None else "",
                    item["message"],
                ])
            return buf.getvalue(), "text/csv; charset=utf-8"
        return json.dumps({"count": len(logs), "logs": logs}, indent=2), "application/json; charset=utf-8"

    def get_analytics(self, window_minutes: int = 5) -> Dict[str, Any]:
        """Compute Golden Signals, log distribution, anomalies, and alert rules."""
        now_epoch = time.time()
        window_start = now_epoch - (window_minutes * 60)

        with self._lock, self._connect() as conn:
            req_rows = conn.execute(
                "SELECT timestamp, epoch, method, path, status_code, latency_ms "
                "FROM request_metrics WHERE epoch >= ? ORDER BY id DESC LIMIT 2000",
                (window_start,),
            ).fetchall()
            all_req_total = int(conn.execute("SELECT COUNT(*) FROM request_metrics").fetchone()[0])
            log_sev_rows = conn.execute(
                "SELECT severity, COUNT(*) FROM structured_logs GROUP BY severity"
            ).fetchall()
            recent_errors_5m = int(
                conn.execute(
                    "SELECT COUNT(*) FROM structured_logs WHERE severity IN ('ERROR','CRITICAL') "
                    "AND timestamp >= ?",
                    ((datetime.now(timezone.utc) - timedelta(minutes=5)).isoformat(),),
                ).fetchone()[0]
            )
            recent_429_5m = int(
                conn.execute(
                    "SELECT COUNT(*) FROM structured_logs WHERE status_code = 429 AND timestamp >= ?",
                    ((datetime.now(timezone.utc) - timedelta(minutes=5)).isoformat(),),
                ).fetchone()[0]
            )

        latencies = [float(r[5]) for r in req_rows]
        status_classes: Counter[str] = Counter({"2xx": 0, "4xx": 0, "5xx": 0})
        endpoint_counts: Counter[str] = Counter()
        for r in req_rows:
            code = int(r[4])
            if 200 <= code < 300:
                status_classes["2xx"] += 1
            elif 400 <= code < 500:
                status_classes["4xx"] += 1
            elif code >= 500:
                status_classes["5xx"] += 1
            endpoint_counts[str(r[3])] += 1

        req_count = len(req_rows)
        err_count = status_classes["4xx"] + status_classes["5xx"]
        err_5xx = status_classes["5xx"]
        error_rate = round((err_count / req_count) * 100.0, 2) if req_count else 0.0
        traffic_rpm = round(req_count / max(1, window_minutes), 2)
        avg_lat = round(sum(latencies) / len(latencies), 2) if latencies else 0.0
        p50 = _percentile(latencies, 50)
        p95 = _percentile(latencies, 95)
        p99 = _percentile(latencies, 99)

        sys_metrics = self.get_system_metrics()

        # Severity breakdown
        sev_counts = {s: 0 for s in SEVERITY_LEVELS}
        for sev, cnt in log_sev_rows:
            if sev in sev_counts:
                sev_counts[sev] = int(cnt)

        # Anomaly detection
        anomalies: List[Dict[str, str]] = []
        if err_5xx > 0 or recent_errors_5m > 0:
            anomalies.append(
                {
                    "level": "CRITICAL",
                    "title": "Server Error Activity Detected",
                    "detail": f"{err_5xx} HTTP 5xx and {recent_errors_5m} ERROR/CRITICAL log(s) in last 5m.",
                }
            )
        if p95 > 250 and req_count >= 3:
            anomalies.append(
                {
                    "level": "WARNING",
                    "title": "Elevated Latency Spike",
                    "detail": f"p95 latency reached {p95} ms (avg {avg_lat} ms).",
                }
            )
        if recent_429_5m >= 2:
            anomalies.append(
                {
                    "level": "WARNING",
                    "title": "Rate Limit Burst",
                    "detail": f"{recent_429_5m} HTTP 429 throttled requests in last 5m.",
                }
            )

        # Live Alert Rule Evaluator (mirrors M6 Terraform alert policies)
        alert_rules = [
            {
                "id": "ALT-01",
                "name": "API Errors >= 3 in 5m",
                "threshold": ">= 3 errors",
                "current": str(err_count + recent_errors_5m),
                "state": "FIRING" if (err_count + recent_errors_5m) >= 3 else "OK",
            },
            {
                "id": "ALT-02",
                "name": "API Any 5xx in 5m",
                "threshold": "> 0 5xx",
                "current": str(err_5xx),
                "state": "FIRING" if err_5xx > 0 else "OK",
            },
            {
                "id": "ALT-03",
                "name": "Latency p95 > 1000 ms",
                "threshold": "> 1000 ms",
                "current": f"{p95} ms",
                "state": "FIRING" if p95 > 1000 else "OK",
            },
            {
                "id": "ALT-04",
                "name": "CPU Utilization > 80%",
                "threshold": "> 80%",
                "current": f"{sys_metrics['cpu_percent']}%",
                "state": "FIRING" if sys_metrics["cpu_percent"] > 80 else "OK",
            },
            {
                "id": "ALT-05",
                "name": "Memory Utilization > 85%",
                "threshold": "> 85%",
                "current": f"{sys_metrics['memory_percent']}%",
                "state": "FIRING" if sys_metrics["memory_percent"] > 85 else "OK",
            },
            {
                "id": "ALT-06",
                "name": "Rate Limit Burst (429)",
                "threshold": ">= 2 in 5m",
                "current": str(recent_429_5m),
                "state": "FIRING" if recent_429_5m >= 2 else "OK",
            },
        ]
        firing_count = sum(1 for a in alert_rules if a["state"] == "FIRING")

        # Latency series (oldest -> newest, up to 24 recent points for crisp SVG sparkline)
        recent_series = [
            {
                "ts": r[0][11:19],
                "path": r[3],
                "status": int(r[4]),
                "latency_ms": float(r[5]),
            }
            for r in reversed(req_rows[:24])
        ]

        return {
            "window_minutes": window_minutes,
            "golden_signals": {
                "traffic_rpm": traffic_rpm,
                "requests_in_window": req_count,
                "requests_total": all_req_total,
                "error_rate_percent": error_rate,
                "errors_5xx": err_5xx,
                "errors_4xx": status_classes["4xx"],
                "latency_avg_ms": avg_lat,
                "latency_p50_ms": p50,
                "latency_p95_ms": p95,
                "latency_p99_ms": p99,
                "cpu_percent": sys_metrics["cpu_percent"],
                "memory_percent": sys_metrics["memory_percent"],
                "disk_percent": sys_metrics["disk_percent"],
            },
            "status_classes": dict(status_classes),
            "severity_counts": sev_counts,
            "top_endpoints": [
                {"path": path, "count": cnt} for path, cnt in endpoint_counts.most_common(6)
            ],
            "latency_series": recent_series,
            "anomalies": anomalies,
            "alerts": alert_rules,
            "firing_alerts": firing_count,
            "system": sys_metrics,
        }

    def render_prometheus_metrics(self, feedback_total: int = 0) -> str:
        """Render Prometheus exposition text format (open-source scraping standard)."""
        analytics = self.get_analytics(window_minutes=5)
        gs = analytics["golden_signals"]
        sev = analytics["severity_counts"]
        lines = [
            "# HELP cloudops_http_requests_total Total HTTP requests recorded.",
            "# TYPE cloudops_http_requests_total counter",
            f"cloudops_http_requests_total {gs['requests_total']}",
            "# HELP cloudops_http_errors_5xx_5m HTTP 5xx errors in the last 5 minutes.",
            "# TYPE cloudops_http_errors_5xx_5m gauge",
            f"cloudops_http_errors_5xx_5m {gs['errors_5xx']}",
            "# HELP cloudops_http_latency_p95_ms 95th percentile HTTP latency in ms.",
            "# TYPE cloudops_http_latency_p95_ms gauge",
            f"cloudops_http_latency_p95_ms {gs['latency_p95_ms']}",
            "# HELP cloudops_system_cpu_percent Host CPU utilization percent.",
            "# TYPE cloudops_system_cpu_percent gauge",
            f"cloudops_system_cpu_percent {gs['cpu_percent']}",
            "# HELP cloudops_system_memory_percent Host memory utilization percent.",
            "# TYPE cloudops_system_memory_percent gauge",
            f"cloudops_system_memory_percent {gs['memory_percent']}",
            "# HELP cloudops_feedback_total Total feedback documents stored.",
            "# TYPE cloudops_feedback_total gauge",
            f"cloudops_feedback_total {feedback_total}",
            "# HELP cloudops_active_alerts Number of currently firing alert rules.",
            "# TYPE cloudops_active_alerts gauge",
            f"cloudops_active_alerts {analytics['firing_alerts']}",
            "# HELP cloudops_logs_total Structured log count by severity.",
            "# TYPE cloudops_logs_total counter",
        ]
        for level, count in sev.items():
            lines.append(f'cloudops_logs_total{{severity="{level}"}} {count}')
        return "\n".join(lines) + "\n"

