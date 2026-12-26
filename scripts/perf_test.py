"""Performance benchmark script for CloudOps Portfolio Lab.

Measures TTFB / total latency against live or local URLs and writes JSON results.
Run once endpoints are live:
    python scripts/perf_test.py \
      --site https://YOUR_SITE.web.app \
      --health https://YOUR_DASHBOARD.a.run.app/health \
      --runs 10 --out docs/perf_results.json
"""

from __future__ import annotations

import argparse
import json
import statistics
import time
import urllib.request
from pathlib import Path
from typing import Dict, List


def probe_url(url: str, runs: int) -> Dict[str, object]:
    latencies_ms: List[float] = []
    statuses: List[int] = []
    for _ in range(runs):
        start = time.perf_counter()
        with urllib.request.urlopen(url, timeout=15) as resp:
            resp.read()
            elapsed = (time.perf_counter() - start) * 1000.0
            latencies_ms.append(round(elapsed, 2))
            statuses.append(resp.status)
    sorted_vals = sorted(latencies_ms)
    p95_idx = max(0, int(0.95 * len(sorted_vals)) - 1)
    return {
        "url": url,
        "runs": runs,
        "statuses": statuses,
        "samples_ms": latencies_ms,
        "min_ms": min(latencies_ms),
        "avg_ms": round(statistics.mean(latencies_ms), 2),
        "p95_ms": sorted_vals[p95_idx],
        "max_ms": max(latencies_ms),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Benchmark live or local HTTP endpoints")
    parser.add_argument("--site", required=True, help="Portfolio site URL")
    parser.add_argument("--health", required=True, help="Dashboard /health URL")
    parser.add_argument("--runs", type=int, default=10, help="Number of requests per URL")
    parser.add_argument("--out", default="docs/perf_results.json", help="Output JSON path")
    args = parser.parse_args()

    results = {
        "generated_at_epoch": int(time.time()),
        "site": probe_url(args.site, args.runs),
        "dashboard_health": probe_url(args.health, args.runs),
    }
    Path(args.out).write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(json.dumps(results, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

