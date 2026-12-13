"""
Steady-State SLO Hypothesis Validator
Captures baseline vs. live fault-injection telemetry (availability %, P95 latency,
and HTTP 5xx error rate) to objectively pass or fail chaos experiments.
Author: Shruti Bawase
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional


@dataclass
class SLOThreshold:
    min_availability_pct: float = 99.5
    max_p95_latency_ms: float = 250.0
    max_error_rate_pct: float = 0.5


@dataclass
class TelemetryProbe:
    phase: str  # "baseline", "turbulence", "recovery"
    availability_pct: float
    p95_latency_ms: float
    error_rate_pct: float

    def to_dict(self) -> Dict[str, Any]:
        return {
            "phase": self.phase,
            "availability_pct": round(self.availability_pct, 3),
            "p95_latency_ms": round(self.p95_latency_ms, 2),
            "error_rate_pct": round(self.error_rate_pct, 3),
        }


@dataclass
class HypothesisVerdict:
    passed: bool
    phase: str
    breaches: List[str] = field(default_factory=list)
    probe: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "passed": self.passed,
            "phase": self.phase,
            "breaches": self.breaches,
            "probe": self.probe,
        }


class SteadyStateHypothesisValidator:
    """Evaluates whether system telemetry stays inside declared SLO boundaries."""

    def __init__(self, threshold: SLOThreshold = SLOThreshold()):
        self.threshold = threshold

    def evaluate(self, probe: TelemetryProbe) -> HypothesisVerdict:
        breaches: List[str] = []

        if probe.availability_pct < self.threshold.min_availability_pct:
            breaches.append(
                f"Availability {probe.availability_pct:.2f}% fell below SLO floor {self.threshold.min_availability_pct:.2f}%"
            )
        if probe.p95_latency_ms > self.threshold.max_p95_latency_ms:
            breaches.append(
                f"P95 latency {probe.p95_latency_ms:.1f}ms exceeded SLO cap {self.threshold.max_p95_latency_ms:.1f}ms"
            )
        if probe.error_rate_pct > self.threshold.max_error_rate_pct:
            breaches.append(
                f"HTTP 5xx error rate {probe.error_rate_pct:.2f}% exceeded SLO cap {self.threshold.max_error_rate_pct:.2f}%"
            )

        return HypothesisVerdict(
            passed=len(breaches) == 0,
            phase=probe.phase,
            breaches=breaches,
            probe=probe.to_dict(),
        )
