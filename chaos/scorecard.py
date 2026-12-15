"""
Enterprise Service Resilience Scorecard & Grader
Computes deterministic 0-100 resilience scores and letter grades (A+ through F)
from GameDay experiment results, SLO pass ratios, and zero-incident blast isolation.
Author: Shruti Bawase
"""

from typing import List, Dict, Any


class ResilienceScorecard:
    """Calculates quantitative resilience scores across chaos experiment runs."""

    @staticmethod
    def assign_grade(score: float) -> str:
        if score >= 95.0:
            return "A+"
        if score >= 88.0:
            return "A"
        if score >= 78.0:
            return "B"
        if score >= 65.0:
            return "C"
        if score >= 50.0:
            return "D"
        return "F"

    @classmethod
    def score_results(cls, experiment_results: List[Dict[str, Any]]) -> Dict[str, Any]:
        # Only score experiments that actually ran injection (exclude pre-flight blocks)
        executed = [
            r for r in experiment_results
            if r.get("status") in {"PASSED", "FAILED_SLO_BREACH"}
        ]
        blocked = [
            r for r in experiment_results
            if r.get("status") in {"BLOCKED_SAFETY_GUARD", "ABORTED_UNHEALTHY_BASELINE", "FROZEN_ERROR_BUDGET"}
        ]

        if not executed:
            return {
                "executed_count": 0,
                "blocked_or_frozen_count": len(blocked),
                "passed_count": 0,
                "failed_count": 0,
                "pass_rate_pct": 0.0,
                "resilience_score": 0.0,
                "grade": "N/A",
            }

        passed = sum(1 for r in executed if r["status"] == "PASSED")
        failed = len(executed) - passed
        pass_rate_pct = (passed / len(executed)) * 100.0

        # Bonus up to 10 points when 100% of rollbacks succeeded cleanly
        clean_rollbacks = sum(
            1 for r in executed
            if r.get("actions") and r["actions"][-1].get("status") == "ROLLED_BACK"
        )
        rollback_bonus = (clean_rollbacks / len(executed)) * 10.0

        # Weighted score: 90% SLO resilience pass rate + 10% verified rollback hygiene
        raw_score = (pass_rate_pct * 0.90) + rollback_bonus
        score = round(min(100.0, max(0.0, raw_score)), 2)

        return {
            "executed_count": len(executed),
            "blocked_or_frozen_count": len(blocked),
            "passed_count": passed,
            "failed_count": failed,
            "pass_rate_pct": round(pass_rate_pct, 2),
            "resilience_score": score,
            "grade": cls.assign_grade(score),
        }
