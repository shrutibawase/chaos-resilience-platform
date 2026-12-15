"""
Continuous GameDay Chaos Orchestrator
Executes multi-service chaos experiment catalogs gated by ErrorBudgetGate,
aggregates results into ResilienceScorecard grades, and formats executive reports.
Author: Shruti Bawase
"""

from datetime import datetime, timezone
from typing import Dict, Any, List, Optional

from chaos.error_budget import ErrorBudgetGate
from chaos.experiment_engine import ChaosExperimentEngine, ChaosExperimentSpec
from chaos.slo_hypothesis import TelemetryProbe
from chaos.scorecard import ResilienceScorecard


class GameDayOrchestrator:
    """Runs scheduled GameDay scenarios with Error Budget freeze enforcement."""

    def __init__(
        self,
        engine: Optional[ChaosExperimentEngine] = None,
        budget_gate: Optional[ErrorBudgetGate] = None,
    ):
        self.engine = engine or ChaosExperimentEngine()
        self.budget_gate = budget_gate or ErrorBudgetGate(min_remaining_budget_pct=20.0)

    def run_suite(self, scenarios: List[Dict[str, Any]]) -> Dict[str, Any]:
        results: List[Dict[str, Any]] = []

        for item in scenarios:
            spec_dict = item["spec"]
            spec = ChaosExperimentSpec(
                experiment_id=spec_dict["experiment_id"],
                title=spec_dict["title"],
                namespace=spec_dict["namespace"],
                workload=spec_dict["workload"],
                injector_type=spec_dict["injector_type"],
                total_replicas=int(spec_dict["total_replicas"]),
                impacted_replicas=int(spec_dict["impacted_replicas"]),
                injector_params=spec_dict.get("injector_params", {}),
                tags=spec_dict.get("tags", {}),
                allow_prod=bool(spec_dict.get("allow_prod", False)),
            )

            budget_cfg = item.get("error_budget", {})
            budget_status = self.budget_gate.evaluate(
                service=spec.workload,
                slo_target_pct=float(budget_cfg.get("slo_target_pct", 99.9)),
                observed_error_rate_30d_pct=float(budget_cfg.get("observed_30d_err_pct", 0.02)),
                error_rate_1h_pct=float(budget_cfg.get("err_1h_pct", 0.02)),
                error_rate_6h_pct=float(budget_cfg.get("err_6h_pct", 0.02)),
            )

            if not budget_status.chaos_allowed:
                results.append({
                    "experiment_id": spec.experiment_id,
                    "title": spec.title,
                    "workload": spec.workload,
                    "status": "FROZEN_ERROR_BUDGET",
                    "error_budget": budget_status.to_dict(),
                    "safety_audit": {"approved": False, "computed_blast_pct": 0.0},
                    "actions": [],
                    "aborted": True,
                })
                continue

            bp = item["baseline_probe"]
            tp = item["turbulence_probe"]
            res = self.engine.run_experiment(
                spec,
                TelemetryProbe("baseline", bp["availability_pct"], bp["p95_latency_ms"], bp["error_rate_pct"]),
                TelemetryProbe("turbulence", tp["availability_pct"], tp["p95_latency_ms"], tp["error_rate_pct"]),
            )
            res["workload"] = spec.workload
            res["error_budget"] = budget_status.to_dict()
            results.append(res)

        scorecard = ResilienceScorecard.score_results(results)
        return {
            "gameday_timestamp": datetime.now(timezone.utc).isoformat(),
            "scorecard": scorecard,
            "experiments": results,
        }
