"""
Multi-AZ Zone Drain & Failover Fault Injector
Simulates single Availability Zone outage via node cordon + graceful eviction
to validate TopologySpreadConstraints and cross-AZ high availability.
Author: Shruti Bawase
"""

from datetime import datetime, timezone
from typing import Dict, Any

from chaos.injectors.base import BaseFaultInjector, InjectionAction


class AvailabilityZoneDrainInjector(BaseFaultInjector):
    """Cordons and drains worker nodes in a single availability zone with guaranteed uncordon rollback."""

    injector_name = "az_drain"

    def inject(self, namespace: str, workload: str, params: Dict[str, Any]) -> InjectionAction:
        zone = str(params.get("target_zone", "eastus2-1"))
        grace_period_sec = max(5, int(params.get("grace_period_seconds", 30)))
        return InjectionAction(
            injector_type=self.injector_name,
            target_namespace=namespace,
            target_workload=workload,
            parameters={
                "target_zone": zone,
                "grace_period_seconds": grace_period_sec,
                "cordoned": True,
                "ignore_daemonsets": True,
            },
            status="INJECTED",
            timestamp=datetime.now(timezone.utc).isoformat(),
        )

    def rollback(self, action: InjectionAction) -> InjectionAction:
        return InjectionAction(
            injector_type=action.injector_type,
            target_namespace=action.target_namespace,
            target_workload=action.target_workload,
            parameters={
                "target_zone": action.parameters.get("target_zone"),
                "uncordoned": True,
                "schedulable": True,
            },
            status="ROLLED_BACK",
            timestamp=datetime.now(timezone.utc).isoformat(),
        )
