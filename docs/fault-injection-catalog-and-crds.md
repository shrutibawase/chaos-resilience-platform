# Fault Injection Catalog & Chaos Mesh CRD Reference

**Author**: Shruti Bawase  
**Scope**: `chaos/injectors/`, `chaos/crd_compiler.py`  

---

## 1. Registered Fault Injectors (7 Production Drivers)

| Injector Key | Driver Class | Target Scenario | Built-In Safety Ceiling | Rollback Mechanism |
|---|---|---|---|---|
| `pod_kill` | `PodTerminationInjector` | ReplicaSet & PDB validation | `<=25%` blast cap | ReplicaSet controller restore trigger |
| `network_latency` | `NetworkLatencyInjector` | Timeout & retry budget verification | Configurable delay + jitter | Flushes `tc-netem` qdisc rules |
| `packet_loss` | `PacketLossInjector` | TCP retransmission & degraded mode | Capped at `<=50.0%` loss | Flushes `tc-netem` loss rules |
| `cpu_stress` | `CPUStressInjector` | HPA scale-out latency validation | Capped at `<=95%` CPU load | Terminates `stress-ng` workers |
| `memory_stress` | `MemoryStressInjector` | Cgroup OOM ceiling & eviction | Capped at `<=4096 MiB` | Frees allocated memory buffers |
| `dns_blackhole` | `DNSBlackholeInjector` | Upstream NXDOMAIN circuit breaking | Scoped hostname regex | Restores CoreDNS forwarding |
| `az_drain` | `AvailabilityZoneDrainInjector` | Single-AZ outage & zone spreading | Single-zone cordon/drain | Uncordons zone nodes cleanly |

---

## 2. Declarative Chaos Mesh CRD Compilation (`crd_compiler.py`)

Any `ChaosExperimentSpec` (except zone-level `az_drain`) compiles directly into an apply-ready **`chaos-mesh.org/v1alpha1`** YAML resource (`PodChaos`, `NetworkChaos`, `StressChaos`, or `DNSChaos`) with hard `mode: fixed-percent` blast limits (`<= 25%`) and explicit duration timeouts (`60s` default):

```python
from chaos.experiment_engine import ChaosExperimentSpec
from chaos.crd_compiler import ChaosMeshCRDCompiler

spec = ChaosExperimentSpec("EXP-01", "Latency spike", "staging", "checkout", "network_latency", 8, 2)
print(ChaosMeshCRDCompiler.compile_yaml(spec, duration="90s"))
```
