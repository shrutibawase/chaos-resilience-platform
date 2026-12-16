"""
End-to-End Integration & Packaging Security Test Suite
Exercises live HTTP /healthz, /gameday, and Prometheus /metrics endpoints
and asserts Docker & Helm Zero-Trust security hardening invariants.
Author: Shruti Bawase
"""

import os
import json
import threading
import unittest
import urllib.request

from chaos.metrics_exporter import serve_chaos_http


BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


class TestEndToEndChaosPlatform(unittest.TestCase):

    def test_live_http_gameday_and_prometheus_metrics(self):
        server = serve_chaos_http(host="127.0.0.1", port=0)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()

        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/healthz", timeout=5) as resp:
                self.assertEqual(resp.status, 200)
                health = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(health["status"], "healthy")

            with urllib.request.urlopen(f"http://127.0.0.1:{port}/gameday", timeout=5) as resp:
                self.assertEqual(resp.status, 200)
                gd = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(gd["scorecard"]["grade"], "A+")
                self.assertEqual(gd["scorecard"]["executed_count"], 3)

            with urllib.request.urlopen(f"http://127.0.0.1:{port}/metrics", timeout=5) as resp:
                self.assertEqual(resp.status, 200)
                text = resp.read().decode("utf-8")
                self.assertIn("chaos_resilience_score 100.0", text)
                self.assertIn("chaos_experiments_frozen_or_blocked_total 1", text)
                self.assertIn('chaos_experiment_status{experiment_id="GD-204",workload="fraud-scorer",status="FROZEN_ERROR_BUDGET"} 0', text)
        finally:
            server.shutdown()
            server.server_close()

    def test_dockerfile_nonroot_hardening(self):
        with open(os.path.join(BASE_DIR, "Dockerfile"), "r", encoding="utf-8") as f:
            df = f.read()
        self.assertIn("FROM python:3.13-slim AS builder", df)
        self.assertIn("USER 10001:10001", df)
        self.assertIn("EXPOSE 9108", df)
        self.assertIn("HEALTHCHECK", df)

    def test_helm_chart_zero_trust_and_cronjob(self):
        chart_dir = os.path.join(BASE_DIR, "deploy", "helm", "chaos-platform")
        with open(os.path.join(chart_dir, "Chart.yaml"), "r", encoding="utf-8") as f:
            self.assertIn("version: 1.0.0", f.read())

        with open(os.path.join(chart_dir, "values.yaml"), "r", encoding="utf-8") as f:
            vals = f.read()
            self.assertIn("runAsNonRoot: true", vals)
            self.assertIn("readOnlyRootFilesystem: true", vals)
            self.assertIn("allowPrivilegeEscalation: false", vals)

        with open(os.path.join(chart_dir, "templates", "cronjob.yaml"), "r", encoding="utf-8") as f:
            cron = f.read()
            self.assertIn("kind: CronJob", cron)
            self.assertIn('"python", "cli.py", "--gameday", "--json"', cron)


if __name__ == "__main__":
    unittest.main()
