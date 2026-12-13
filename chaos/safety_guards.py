"""
Blast-Radius Policy Enforcer & Emergency Abort Circuit Breaker
Guarantees chaos experiments never impact control-plane namespaces,
exceed blast-radius percentage caps, or run during deployment freezes.
Author: Shruti Bawase
"""

from dataclasses import dataclass, field
from typing import Dict, Any, List, Set


PROTECTED_NAMESPACES: Set[str] = {
    "kube-system",
    "kube-public",
    "kube-node-lease",
    "argocd",
    "kyverno",
    "cert-manager",
}


class BlastRadiusViolationError(Exception):
    """Raised when a chaos experiment violates safety guardrails."""


@dataclass
class SafetyAuditResult:
    approved: bool
    reasons: List[str] = field(default_factory=list)
    computed_blast_pct: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "approved": self.approved,
            "reasons": self.reasons,
            "computed_blast_pct": self.computed_blast_pct,
        }


class BlastRadiusGuard:
    """Validates pre-flight chaos target safety and evaluates emergency circuit aborts."""

    def __init__(self, max_blast_radius_pct: float = 25.0, freeze_active: bool = False):
        self.max_blast_radius_pct = max_blast_radius_pct
        self.freeze_active = freeze_active

    def validate_target(
        self,
        namespace: str,
        total_replicas: int,
        impacted_replicas: int,
        tags: Dict[str, str] = None,
        allow_prod: bool = False
    ) -> SafetyAuditResult:
        reasons: List[str] = []
        tags = tags or {}

        if self.freeze_active:
            reasons.append("Global deployment/change freeze is active; chaos experiments suspended.")

        if namespace.lower() in PROTECTED_NAMESPACES:
            reasons.append(f"Namespace '{namespace}' is a protected platform/control-plane namespace.")

        if str(tags.get("ChaosExempt", "")).lower() == "true":
            reasons.append("Target workload carries ChaosExempt=true protection tag.")

        env = str(tags.get("Environment", "staging")).lower()
        if env in {"prod", "production"} and not allow_prod:
            reasons.append("Target is tagged Environment=prod without explicit allow_prod=True sign-off.")

        if total_replicas <= 0:
            reasons.append("Total replica count must be > 0 to evaluate blast radius safely.")
            blast_pct = 100.0
        else:
            blast_pct = round((impacted_replicas / total_replicas) * 100.0, 2)
            if blast_pct > self.max_blast_radius_pct:
                reasons.append(
                    f"Blast radius {blast_pct:.1f}% ({impacted_replicas}/{total_replicas} pods) "
                    f"exceeds safety ceiling ({self.max_blast_radius_pct:.1f}%)."
                )

        return SafetyAuditResult(
            approved=len(reasons) == 0,
            reasons=reasons,
            computed_blast_pct=blast_pct,
        )
