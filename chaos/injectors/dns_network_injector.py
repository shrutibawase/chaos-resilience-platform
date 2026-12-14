"""
DNS Blackhole & Network Packet-Loss Fault Injectors
Validates application retry/backoff logic, circuit breakers, and degraded-mode fallbacks
during CoreDNS NXDOMAIN failures or lossy L4 network links.
Author: Shruti Bawase
"""

from datetime import datetime, timezone
from typing import Dict, Any, List

from chaos.injectors.base import BaseFaultInjector, InjectionAction


class DNSBlackholeInjector(BaseFaultInjector):
    """Simulates CoreDNS NXDOMAIN / SERVFAIL errors for specified downstream hostnames."""

    injector_name = "dns_blackhole"

    def inject(self, namespace: str, workload: str, params: Dict[str, Any]) -> InjectionAction:
        patterns: List[str] = list(params.get("patterns") or ["stripe.api.external", "redis-cache.internal"])
        action_mode = str(params.get("dns_action", "error"))  # "error" (SERVFAIL/NXDOMAIN) or "random"
        return InjectionAction(
            injector_type=self.injector_name,
            target_namespace=namespace,
            target_workload=workload,
            parameters={"patterns": patterns, "dns_action": action_mode},
            status="INJECTED",
            timestamp=datetime.now(timezone.utc).isoformat(),
        )

    def rollback(self, action: InjectionAction) -> InjectionAction:
        return InjectionAction(
            injector_type=action.injector_type,
            target_namespace=action.target_namespace,
            target_workload=action.target_workload,
            parameters={"patterns": [], "dns_rules_restored": True},
            status="ROLLED_BACK",
            timestamp=datetime.now(timezone.utc).isoformat(),
        )


class PacketLossInjector(BaseFaultInjector):
    """Simulates bounded egress TCP/UDP packet loss & corruption via tc-netem."""

    injector_name = "packet_loss"
    MAX_SAFE_LOSS_PCT = 50.0

    def inject(self, namespace: str, workload: str, params: Dict[str, Any]) -> InjectionAction:
        loss_pct = min(self.MAX_SAFE_LOSS_PCT, max(1.0, float(params.get("loss_pct", 15.0))))
        corrupt_pct = min(10.0, max(0.0, float(params.get("corrupt_pct", 0.0))))
        return InjectionAction(
            injector_type=self.injector_name,
            target_namespace=namespace,
            target_workload=workload,
            parameters={"loss_pct": round(loss_pct, 2), "corrupt_pct": round(corrupt_pct, 2)},
            status="INJECTED",
            timestamp=datetime.now(timezone.utc).isoformat(),
        )

    def rollback(self, action: InjectionAction) -> InjectionAction:
        return InjectionAction(
            injector_type=action.injector_type,
            target_namespace=action.target_namespace,
            target_workload=action.target_workload,
            parameters={"loss_pct": 0.0, "corrupt_pct": 0.0, "netem_rule_flushed": True},
            status="ROLLED_BACK",
            timestamp=datetime.now(timezone.utc).isoformat(),
        )
