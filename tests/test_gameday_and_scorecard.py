"""
Automated Unit Test Suite for Continuous GameDay Orchestration,
Error Budget Burn-Rate Gates, Microservice SPOF Topology & Resilience Scorecards
Author: Shruti Bawase
"""

import json
import os
import unittest

from chaos.error_budget import ErrorBudgetGate
from chaos.topology_analyzer import ServiceTopologyAnalyzer
from chaos.scorecard import ResilienceScorecard
from chaos.gameday_runner import GameDayOrchestrator


CATALOG_PATH = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "chaos", "scenarios", "gameday_catalog.json")
)


class TestGameDayAndScorecard(unittest.TestCase):

    def test_error_budget_gate_fast_burn_and_depleted_budget_freeze(self):
        gate = ErrorBudgetGate(min_remaining_budget_pct=20.0)

        healthy = gate.evaluate("payments", 99.9, observed_error_rate_30d_pct=0.02, error_rate_1h_pct=0.02)
        self.assertTrue(healthy.chaos_allowed)
        self.assertAlmostEqual(healthy.remaining_budget_pct, 80.0, places=2)

        # 1h fast-burn (>=14.4x of 0.1% budget -> >=1.44%) freezes chaos
        fast_burn = gate.evaluate("checkout", 99.9, observed_error_rate_30d_pct=0.02, error_rate_1h_pct=1.60)
        self.assertFalse(fast_burn.chaos_allowed)
        self.assertGreaterEqual(fast_burn.burn_rate_1h, 14.4)

        # Depleted 30d budget (<20% remaining) freezes chaos
        depleted = gate.evaluate("legacy-api", 99.9, observed_error_rate_30d_pct=0.09)
        self.assertFalse(depleted.chaos_allowed)
        self.assertAlmostEqual(depleted.remaining_budget_pct, 10.0, places=1)

    def test_topology_analyzer_spof_and_soft_dependency_isolation(self):
        topo = ServiceTopologyAnalyzer([
            ("web-gw", "auth-svc", True),
            ("orders", "auth-svc", True),
            ("billing", "orders", True),
            ("catalog", "redis-cache", False),  # soft fallback
            ("orders", "redis-cache", False),
        ])

        auth_blast = topo.compute_cascading_impact("auth-svc")
        self.assertTrue(auth_blast["is_spof"])
        self.assertEqual(set(auth_blast["hard_impacted_consumers"]), {"web-gw", "orders", "billing"})

        redis_blast = topo.compute_cascading_impact("redis-cache")
        self.assertFalse(redis_blast["is_spof"])
        self.assertEqual(redis_blast["hard_impacted_consumers"], [])
        self.assertEqual(set(redis_blast["gracefully_degraded_consumers"]), {"catalog", "orders"})

    def test_resilience_scorecard_grading_and_zero_executed(self):
        perfect = ResilienceScorecard.score_results([
            {"status": "PASSED", "actions": [{"status": "ROLLED_BACK"}]},
            {"status": "FROZEN_ERROR_BUDGET", "actions": []},
        ])
        self.assertEqual(perfect["grade"], "A+")
        self.assertEqual(perfect["resilience_score"], 100.0)
        self.assertEqual(perfect["blocked_or_frozen_count"], 1)

        degraded = ResilienceScorecard.score_results([
            {"status": "PASSED", "actions": [{"status": "ROLLED_BACK"}]},
            {"status": "FAILED_SLO_BREACH", "actions": [{"status": "ROLLED_BACK"}]},
        ])
        self.assertEqual(degraded["pass_rate_pct"], 50.0)
        self.assertEqual(degraded["resilience_score"], 55.0)
        self.assertEqual(degraded["grade"], "D")

        empty = ResilienceScorecard.score_results([{"status": "BLOCKED_SAFETY_GUARD"}])
        self.assertEqual(empty["grade"], "N/A")

    def test_gameday_orchestrator_runs_catalog_with_freeze_gate(self):
        with open(CATALOG_PATH, "r", encoding="utf-8") as f:
            scenarios = json.load(f)

        report = GameDayOrchestrator().run_suite(scenarios)
        statuses = {e["experiment_id"]: e["status"] for e in report["experiments"]}

        self.assertEqual(statuses["GD-201"], "PASSED")
        self.assertEqual(statuses["GD-202"], "PASSED")
        self.assertEqual(statuses["GD-203"], "PASSED")
        self.assertEqual(statuses["GD-204"], "FROZEN_ERROR_BUDGET")
        self.assertEqual(report["scorecard"]["grade"], "A+")


if __name__ == "__main__":
    unittest.main()
