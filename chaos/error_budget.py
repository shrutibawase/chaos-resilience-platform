"""
Multi-Window SRE Error Budget Burn-Rate Evaluator
Implements Google SRE multi-window burn-rate thresholds (fast 1h=14.4x, medium 6h=6.0x)
and automatically suspends chaos experiments when a service's error budget is depleted.
Author: Shruti Bawase
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any


@dataclass
class ErrorBudgetStatus:
    service: str
    slo_target_pct: float
    remaining_budget_pct: float
    burn_rate_1h: float
    burn_rate_6h: float
    chaos_allowed: bool
    freeze_reasons: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "service": self.service,
            "slo_target_pct": self.slo_target_pct,
            "remaining_budget_pct": round(self.remaining_budget_pct, 2),
            "burn_rate_1h": round(self.burn_rate_1h, 2),
            "burn_rate_6h": round(self.burn_rate_6h, 2),
            "chaos_allowed": self.chaos_allowed,
            "freeze_reasons": self.freeze_reasons,
        }


class ErrorBudgetGate:
    """Gates chaos injection against live 30-day SLO error budgets and burn rates."""

    FAST_BURN_1H_THRESHOLD = 14.4
    MEDIUM_BURN_6H_THRESHOLD = 6.0

    def __init__(self, min_remaining_budget_pct: float = 20.0):
        self.min_remaining_budget_pct = min_remaining_budget_pct

    def evaluate(
        self,
        service: str,
        slo_target_pct: float = 99.9,
        observed_error_rate_30d_pct: float = 0.02,
        error_rate_1h_pct: float = 0.02,
        error_rate_6h_pct: float = 0.02,
    ) -> ErrorBudgetStatus:
        allowed_error_budget_pct = max(1e-6, 100.0 - slo_target_pct)
        consumed_pct = (observed_error_rate_30d_pct / allowed_error_budget_pct) * 100.0
        remaining_pct = max(0.0, 100.0 - consumed_pct)

        burn_1h = error_rate_1h_pct / allowed_error_budget_pct
        burn_6h = error_rate_6h_pct / allowed_error_budget_pct

        reasons: List[str] = []
        if remaining_pct < self.min_remaining_budget_pct:
            reasons.append(
                f"Remaining 30d error budget ({remaining_pct:.1f}%) is below floor ({self.min_remaining_budget_pct:.1f}%)."
            )
        if burn_1h >= self.FAST_BURN_1H_THRESHOLD:
            reasons.append(
                f"Critical 1h burn rate ({burn_1h:.1f}x) exceeds {self.FAST_BURN_1H_THRESHOLD}x SRE threshold."
            )
        if burn_6h >= self.MEDIUM_BURN_6H_THRESHOLD:
            reasons.append(
                f"Elevated 6h burn rate ({burn_6h:.1f}x) exceeds {self.MEDIUM_BURN_6H_THRESHOLD}x SRE threshold."
            )

        return ErrorBudgetStatus(
            service=service,
            slo_target_pct=slo_target_pct,
            remaining_budget_pct=round(remaining_pct, 2),
            burn_rate_1h=round(burn_1h, 2),
            burn_rate_6h=round(burn_6h, 2),
            chaos_allowed=len(reasons) == 0,
            freeze_reasons=reasons,
        )
