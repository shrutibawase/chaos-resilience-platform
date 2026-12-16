"""
Chaos Resilience Platform Prometheus OpenMetrics Exporter & HTTP Server
Exposes /metrics (Prometheus v0.0.4 text format), /gameday (JSON report),
and /healthz endpoints for continuous SLO resilience tracking.
Author: Shruti Bawase
"""

import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Dict, Any, Optional

from chaos.gameday_runner import GameDayOrchestrator


CATALOG_PATH = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "scenarios", "gameday_catalog.json")
)


def run_cached_gameday() -> Dict[str, Any]:
    with open(CATALOG_PATH, "r", encoding="utf-8") as f:
        scenarios = json.load(f)
    return GameDayOrchestrator().run_suite(scenarios)


def render_chaos_prometheus_metrics(report: Optional[Dict[str, Any]] = None) -> str:
    data = report or run_cached_gameday()
    sc = data["scorecard"]

    lines = [
        "# HELP chaos_resilience_score Weighted GameDay resilience score (0-100)",
        "# TYPE chaos_resilience_score gauge",
        f'chaos_resilience_score {sc["resilience_score"]}',
        "# HELP chaos_gameday_pass_rate_pct Percentage of executed experiments meeting SLOs",
        "# TYPE chaos_gameday_pass_rate_pct gauge",
        f'chaos_gameday_pass_rate_pct {sc["pass_rate_pct"]}',
        "# HELP chaos_experiments_executed_total Total experiments injected in latest GameDay sweep",
        "# TYPE chaos_experiments_executed_total gauge",
        f'chaos_experiments_executed_total {sc["executed_count"]}',
        "# HELP chaos_experiments_frozen_or_blocked_total Experiments prevented by ErrorBudget or BlastRadius guards",
        "# TYPE chaos_experiments_frozen_or_blocked_total gauge",
        f'chaos_experiments_frozen_or_blocked_total {sc["blocked_or_frozen_count"]}',
        "# HELP chaos_experiment_status Latest status per workload (1=PASSED, 0=FAILED_OR_FROZEN)",
        "# TYPE chaos_experiment_status gauge",
    ]

    for exp in data.get("experiments", []):
        val = 1 if exp.get("status") == "PASSED" else 0
        workload = exp.get("workload", "unknown")
        exp_id = exp.get("experiment_id", "unknown")
        status = exp.get("status", "UNKNOWN")
        lines.append(
            f'chaos_experiment_status{{experiment_id="{exp_id}",workload="{workload}",status="{status}"}} {val}'
        )

    return "\n".join(lines) + "\n"


def create_chaos_http_handler():
    class ChaosHTTPHandler(BaseHTTPRequestHandler):
        def _send(self, code: int, content_type: str, body: bytes):
            self.send_response(code)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path == "/healthz":
                payload = json.dumps({"status": "healthy", "service": "chaos-resilience-platform"}).encode("utf-8")
                self._send(200, "application/json", payload)
            elif self.path == "/metrics":
                prom = render_chaos_prometheus_metrics().encode("utf-8")
                self._send(200, "text/plain; version=0.0.4; charset=utf-8", prom)
            elif self.path == "/gameday":
                report = run_cached_gameday()
                self._send(200, "application/json", json.dumps(report, indent=2).encode("utf-8"))
            else:
                self._send(404, "application/json", b'{"error": "Not found"}')

        def log_message(self, format, *args):
            return

    return ChaosHTTPHandler


def serve_chaos_http(host: str = "127.0.0.1", port: int = 9108) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((host, port), create_chaos_http_handler())
