"""
Declarative Chaos Mesh Kubernetes CRD Compiler
Translates ChaosExperimentSpec objects into Chaos Mesh YAML manifests
(PodChaos, NetworkChaos, StressChaos, DNSChaos) with bounded blast selectors.
Author: Shruti Bawase
"""

from typing import Dict, Any
from chaos.experiment_engine import ChaosExperimentSpec


class ChaosMeshCRDCompiler:
    """Synthesizes apply-ready Chaos Mesh Kubernetes custom resource manifests."""

    KIND_MAP = {
        "pod_kill": "PodChaos",
        "network_latency": "NetworkChaos",
        "packet_loss": "NetworkChaos",
        "cpu_stress": "StressChaos",
        "memory_stress": "StressChaos",
        "dns_blackhole": "DNSChaos",
    }

    @classmethod
    def compile_yaml(cls, spec: ChaosExperimentSpec, duration: str = "60s") -> str:
        kind = cls.KIND_MAP.get(spec.injector_type)
        if not kind:
            raise ValueError(
                f"Injector '{spec.injector_type}' has no Chaos Mesh CRD mapping. "
                f"Supported: {sorted(cls.KIND_MAP.keys())}"
            )

        name = spec.experiment_id.lower().replace("_", "-")
        blast_pct = round((spec.impacted_replicas / max(1, spec.total_replicas)) * 100.0)
        blast_pct = max(1, min(25, blast_pct))  # Enforce 25% hard cap in CRD mode

        header = (
            f"apiVersion: chaos-mesh.org/v1alpha1\n"
            f"kind: {kind}\n"
            f"metadata:\n"
            f"  name: {name}\n"
            f"  namespace: {spec.namespace}\n"
            f"  labels:\n"
            f"    managed-by: chaos-resilience-platform\n"
            f"spec:\n"
            f"  mode: fixed-percent\n"
            f"  value: \"{blast_pct}\"\n"
            f"  duration: {duration}\n"
            f"  selector:\n"
            f"    namespaces:\n"
            f"      - {spec.namespace}\n"
            f"    labelSelectors:\n"
            f"      app: {spec.workload}\n"
        )

        params: Dict[str, Any] = spec.injector_params or {}

        if spec.injector_type == "pod_kill":
            extra = "  action: pod-kill\n"
        elif spec.injector_type == "network_latency":
            delay = int(params.get("delay_ms", 180))
            jitter = int(params.get("jitter_ms", 25))
            extra = (
                "  action: delay\n"
                "  delay:\n"
                f"    latency: \"{delay}ms\"\n"
                f"    jitter: \"{jitter}ms\"\n"
            )
        elif spec.injector_type == "packet_loss":
            loss = float(params.get("loss_pct", 15.0))
            extra = (
                "  action: loss\n"
                "  loss:\n"
                f"    loss: \"{loss}\"\n"
            )
        elif spec.injector_type == "cpu_stress":
            workers = int(params.get("workers", 2))
            load = int(params.get("load_pct", 80))
            extra = (
                "  stressors:\n"
                "    cpu:\n"
                f"      workers: {workers}\n"
                f"      load: {load}\n"
            )
        elif spec.injector_type == "memory_stress":
            alloc = int(params.get("alloc_mib", 512))
            workers = int(params.get("workers", 1))
            extra = (
                "  stressors:\n"
                "    memory:\n"
                f"      workers: {workers}\n"
                f"      size: \"{alloc}MiB\"\n"
            )
        elif spec.injector_type == "dns_blackhole":
            patterns = params.get("patterns") or ["stripe.api.external"]
            pattern_yaml = "".join([f"    - \"{p}\"\n" for p in patterns])
            extra = (
                "  action: error\n"
                "  patterns:\n"
                f"{pattern_yaml}"
            )
        else:
            extra = ""

        return header + extra
