# Chaos Engineering Architecture & Blast-Radius Guardrails

**Author**: Shruti Bawase  
**Scope**: `chaos/slo_hypothesis.py`, `chaos/safety_guards.py`, `chaos/injectors/`, `chaos/experiment_engine.py`  

---

## 1. Experiment Execution State Machine

```mermaid
flowchart LR
    PRE["1. Blast-Radius Audit\n(Namespace, <=25% Cap, Freeze)"] -->|Approved| BASE["2. Baseline Probe\n(Availability, P95, 5xx)"]
    PRE -->|Denied| BLOCKED["BLOCKED_SAFETY_GUARD"]
    BASE -->|Healthy| INJ["3. Controlled Fault\n(pod_kill / network_latency)"]
    BASE -->|Unhealthy| ABORT["ABORTED_UNHEALTHY_BASELINE"]
    INJ --> TURB["4. Turbulence SLO Probe"]
    TURB --> RB["5. Guaranteed Rollback\n+ SHA-256 Receipt"]
    RB -->|SLO Met| PASS["PASSED"]
    RB -->|SLO Breach| FAIL["FAILED_SLO_BREACH"]
```

---

## 2. Blast-Radius Safety Invariants (`safety_guards.py`)

Before any fault injector executes:
1. **Control-Plane Protection**: Strictly blocks `kube-system`, `kube-public`, `kube-node-lease`, `argocd`, `kyverno`, and `cert-manager`.
2. **25% Replica Cap**: Rejects targets where $\frac{\text{impacted\_replicas}}{\text{total\_replicas}} > 25\%$.
3. **Production & Exemption Tags**: Respects `ChaosExempt=true` opt-outs and blocks `Environment=prod` unless `allow_prod=True` is explicitly provided.
4. **Baseline Pre-Check**: Aborts cleanly without injecting faults if the workload already violates SLOs prior to turbulence.
5. **Guaranteed Cleanup**: `driver.rollback()` runs unconditionally after turbulence monitoring—even when the circuit breaker aborts due to an SLO breach.
