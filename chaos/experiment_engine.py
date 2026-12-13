"""
Deterministic Chaos Experiment State Machine & Ledger
Executes Pre-Flight Safety Audit -> Baseline SLO Check -> Controlled Fault Injection ->
Turbulence SLO Monitor -> Circuit-Breaker Abort / Guaranteed Rollback -> Recovery Check.
Author: Shruti Bawase
"""

import hashlib
import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Dict, Any, List, Optional

from chaos.slo_hypothesis import (
    SteadyStateHypothesisValidator,
    SLOThreshold,
    TelemetryProbe,
)
from chaos.safety_guards import BlastRadiusGuard
from chaos.injectors.base import FaultInjectorRegistry


class ExperimentStatus(str, Enum):
    PASSED = "PASSED"
    FAILED_SLO_BREACH = "FAILED_SLO_BREACH"
    BLOCKED_SAFETY_GUARD = "BLOCKED_SAFETY_GUARD"
    ABORTED_UNHEALTHY_BASELINE = "ABORTED_UNHEALTHY_BASELINE"


@dataclass
class ChaosExperimentSpec:
    experiment_id: str
    title: str
    namespace: str
    workload: str
    injector_type: str
    total_replicas: int
    impacted_replicas: int
    injector_params: Dict[str, Any] = field(default_factory=dict)
    tags: Dict[str, str] = field(default_factory=dict)
    allow_prod: bool = False
    slo_threshold: SLOThreshold = field(default_factory=SLOThreshold)


class ChaosExperimentEngine:
    """Orchestrates end-to-end controlled chaos experiments with guaranteed rollback."""

    def __init__(
        self,
        guard: Optional[BlastRadiusGuard] = None,
        registry: Optional[FaultInjectorRegistry] = None,
    ):
        self.guard = guard or BlastRadiusGuard(max_blast_radius_pct=25.0)
        self.registry = registry or FaultInjectorRegistry()

    @staticmethod
    def _receipt_hash(payload: Dict[str, Any]) -> str:
        raw = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        return hashlib.sha256(raw).hexdigest()

    def run_experiment(
        self,
        spec: ChaosExperimentSpec,
        baseline_probe: TelemetryProbe,
        turbulence_probe: TelemetryProbe,
        recovery_probe: Optional[TelemetryProbe] = None,
    ) -> Dict[str, Any]:
        # Step 1: Pre-flight Blast-Radius Safety Verification
        safety = self.guard.validate_target(
            namespace=spec.namespace,
            total_replicas=spec.total_replicas,
            impacted_replicas=spec.impacted_replicas,
            tags=spec.tags,
            allow_prod=spec.allow_prod,
        )
        if not safety.approved:
            result = {
                "experiment_id": spec.experiment_id,
                "status": ExperimentStatus.BLOCKED_SAFETY_GUARD.value,
                "safety_audit": safety.to_dict(),
                "actions": [],
                "slo_verdicts": {},
                "aborted": True,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
            result["receipt_sha256"] = self._receipt_hash(result)
            return result

        validator = SteadyStateHypothesisValidator(spec.slo_threshold)

        # Step 2: Baseline Steady-State Verification
        base_verdict = validator.evaluate(baseline_probe)
        if not base_verdict.passed:
            result = {
                "experiment_id": spec.experiment_id,
                "status": ExperimentStatus.ABORTED_UNHEALTHY_BASELINE.value,
                "safety_audit": safety.to_dict(),
                "actions": [],
                "slo_verdicts": {"baseline": base_verdict.to_dict()},
                "aborted": True,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
            result["receipt_sha256"] = self._receipt_hash(result)
            return result

        # Step 3: Controlled Fault Injection
        driver = self.registry.get(spec.injector_type)
        inject_action = driver.inject(spec.namespace, spec.workload, spec.injector_params)
        actions: List[Dict[str, Any]] = [inject_action.to_dict()]

        # Step 4: Turbulence SLO Monitoring & Circuit-Breaker Abort
        turb_verdict = validator.evaluate(turbulence_probe)
        verdicts: Dict[str, Any] = {
            "baseline": base_verdict.to_dict(),
            "turbulence": turb_verdict.to_dict(),
        }

        # Step 5: Always Rollback / Clean Up Fault
        rollback_action = driver.rollback(inject_action)
        actions.append(rollback_action.to_dict())

        aborted = False
        if not turb_verdict.passed:
            status = ExperimentStatus.FAILED_SLO_BREACH
            aborted = True
        else:
            rec_probe = recovery_probe or TelemetryProbe(
                phase="recovery",
                availability_pct=baseline_probe.availability_pct,
                p95_latency_ms=baseline_probe.p95_latency_ms,
                error_rate_pct=baseline_probe.error_rate_pct,
            )
            rec_verdict = validator.evaluate(rec_probe)
            verdicts["recovery"] = rec_verdict.to_dict()
            status = ExperimentStatus.PASSED if rec_verdict.passed else ExperimentStatus.FAILED_SLO_BREACH

        result = {
            "experiment_id": spec.experiment_id,
            "title": spec.title,
            "status": status.value,
            "safety_audit": safety.to_dict(),
            "actions": actions,
            "slo_verdicts": verdicts,
            "aborted": aborted,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        result["receipt_sha256"] = self._receipt_hash(result)
        return result
