"""
CPU & Memory Stress Fault Injectors
Validates HorizontalPodAutoscaler (HPA) responsiveness, CPU throttling tolerance,
and cgroup OOM safety ceilings using bounded worker stress parameters.
Author: Shruti Bawase
"""

from datetime import datetime, timezone
from typing import Dict, Any

from chaos.injectors.base import BaseFaultInjector, InjectionAction


class CPUStressInjector(BaseFaultInjector):
    """Simulates bounded CPU core saturation (workers + load %) inside target containers."""

    injector_name = "cpu_stress"
    MAX_SAFE_LOAD_PCT = 95

    def inject(self, namespace: str, workload: str, params: Dict[str, Any]) -> InjectionAction:
        workers = max(1, int(params.get("workers", 2)))
        load_pct = min(self.MAX_SAFE_LOAD_PCT, max(10, int(params.get("load_pct", 80))))
        return InjectionAction(
            injector_type=self.injector_name,
            target_namespace=namespace,
            target_workload=workload,
            parameters={"workers": workers, "load_pct": load_pct, "tool": "stress-ng"},
            status="INJECTED",
            timestamp=datetime.now(timezone.utc).isoformat(),
        )

    def rollback(self, action: InjectionAction) -> InjectionAction:
        return InjectionAction(
            injector_type=action.injector_type,
            target_namespace=action.target_namespace,
            target_workload=action.target_workload,
            parameters={"workers": 0, "load_pct": 0, "stress_workers_terminated": True},
            status="ROLLED_BACK",
            timestamp=datetime.now(timezone.utc).isoformat(),
        )


class MemoryStressInjector(BaseFaultInjector):
    """Simulates controlled memory pressure (MiB) capped below node cgroup panic thresholds."""

    injector_name = "memory_stress"
    MAX_SAFE_ALLOC_MIB = 4096

    def inject(self, namespace: str, workload: str, params: Dict[str, Any]) -> InjectionAction:
        alloc_mib = min(self.MAX_SAFE_ALLOC_MIB, max(64, int(params.get("alloc_mib", 512))))
        workers = max(1, int(params.get("workers", 1)))
        return InjectionAction(
            injector_type=self.injector_name,
            target_namespace=namespace,
            target_workload=workload,
            parameters={"alloc_mib": alloc_mib, "workers": workers, "tool": "stress-ng"},
            status="INJECTED",
            timestamp=datetime.now(timezone.utc).isoformat(),
        )

    def rollback(self, action: InjectionAction) -> InjectionAction:
        return InjectionAction(
            injector_type=action.injector_type,
            target_namespace=action.target_namespace,
            target_workload=action.target_workload,
            parameters={"alloc_mib": 0, "memory_freed": True},
            status="ROLLED_BACK",
            timestamp=datetime.now(timezone.utc).isoformat(),
        )
