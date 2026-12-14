"""
Base Fault Injector Interface, Registry & Sandboxed Simulators
Provides deterministic fault injection and guaranteed rollback hooks
for Pod Termination and Network Latency injection experiments.
Author: Shruti Bawase
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Dict, Any


@dataclass
class InjectionAction:
    injector_type: str
    target_namespace: str
    target_workload: str
    parameters: Dict[str, Any]
    status: str  # "INJECTED", "ROLLED_BACK"
    timestamp: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "injector_type": self.injector_type,
            "target_namespace": self.target_namespace,
            "target_workload": self.target_workload,
            "parameters": self.parameters,
            "status": self.status,
            "timestamp": self.timestamp,
        }


class BaseFaultInjector(ABC):
    injector_name: str = "base"

    @abstractmethod
    def inject(self, namespace: str, workload: str, params: Dict[str, Any]) -> InjectionAction:
        pass

    @abstractmethod
    def rollback(self, action: InjectionAction) -> InjectionAction:
        pass


class PodTerminationInjector(BaseFaultInjector):
    """Simulates controlled SIGKILL termination of N replicas to validate PodDisruptionBudgets."""

    injector_name = "pod_kill"

    def inject(self, namespace: str, workload: str, params: Dict[str, Any]) -> InjectionAction:
        count = int(params.get("kill_count", 1))
        return InjectionAction(
            injector_type=self.injector_name,
            target_namespace=namespace,
            target_workload=workload,
            parameters={"kill_count": count, "signal": "SIGKILL"},
            status="INJECTED",
            timestamp=datetime.now(timezone.utc).isoformat(),
        )

    def rollback(self, action: InjectionAction) -> InjectionAction:
        return InjectionAction(
            injector_type=action.injector_type,
            target_namespace=action.target_namespace,
            target_workload=action.target_workload,
            parameters={**action.parameters, "replica_restore_triggered": True},
            status="ROLLED_BACK",
            timestamp=datetime.now(timezone.utc).isoformat(),
        )


class NetworkLatencyInjector(BaseFaultInjector):
    """Simulates tc-netem egress latency injection (jitter + delay ms) for timeout/retry testing."""

    injector_name = "network_latency"

    def inject(self, namespace: str, workload: str, params: Dict[str, Any]) -> InjectionAction:
        delay_ms = int(params.get("delay_ms", 180))
        jitter_ms = int(params.get("jitter_ms", 25))
        return InjectionAction(
            injector_type=self.injector_name,
            target_namespace=namespace,
            target_workload=workload,
            parameters={"delay_ms": delay_ms, "jitter_ms": jitter_ms},
            status="INJECTED",
            timestamp=datetime.now(timezone.utc).isoformat(),
        )

    def rollback(self, action: InjectionAction) -> InjectionAction:
        return InjectionAction(
            injector_type=action.injector_type,
            target_namespace=action.target_namespace,
            target_workload=action.target_workload,
            parameters={"delay_ms": 0, "netem_rule_flushed": True},
            status="ROLLED_BACK",
            timestamp=datetime.now(timezone.utc).isoformat(),
        )


class FaultInjectorRegistry:
    """Central registry mapping fault type names to injector drivers."""

    def __init__(self):
        from chaos.injectors.stress_injector import CPUStressInjector, MemoryStressInjector
        from chaos.injectors.dns_network_injector import DNSBlackholeInjector, PacketLossInjector
        from chaos.injectors.az_drain_injector import AvailabilityZoneDrainInjector

        self._drivers: Dict[str, BaseFaultInjector] = {}
        self.register(PodTerminationInjector())
        self.register(NetworkLatencyInjector())
        self.register(CPUStressInjector())
        self.register(MemoryStressInjector())
        self.register(DNSBlackholeInjector())
        self.register(PacketLossInjector())
        self.register(AvailabilityZoneDrainInjector())

    def register(self, driver: BaseFaultInjector) -> None:
        self._drivers[driver.injector_name] = driver

    def get(self, injector_name: str) -> BaseFaultInjector:
        if injector_name not in self._drivers:
            raise KeyError(f"Unknown fault injector '{injector_name}'. Registered: {list(self._drivers.keys())}")
        return self._drivers[injector_name]

    def list_injectors(self) -> list[str]:
        return sorted(self._drivers.keys())
