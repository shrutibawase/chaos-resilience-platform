# ⚡ Chaos Resilience Platform

[![Python](https://img.shields.io/badge/Python-3.11%2B-blue?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![Chaos Engineering](https://img.shields.io/badge/Chaos_Engineering-SLO_Verified-ef4444?style=for-the-badge)](https://principlesofchaos.org)
[![Kubernetes](https://img.shields.io/badge/Kubernetes-Fault_Injection-326CE5?style=for-the-badge&logo=kubernetes&logoColor=white)](https://kubernetes.io)

> **Architected by:** [Shruti Bawase](https://github.com/shrutibawase)  
> **Production Caliber:** Deterministic Kubernetes Fault-Injection Engine, Automated Steady-State SLO Hypothesis Validator, Blast-Radius Safety Guards, and Continuous GameDay Resilience Scoring.

---

## 🏛️ Chaos Engineering Principles & Control Plane

Modern distributed architectures cannot rely solely on staging happy-path testing. **Chaos Resilience Platform** continuously validates production-grade fault tolerance before real outages hit customers:

1. **Steady-State SLO Hypothesis Engine (`chaos/slo_hypothesis.py`)**: Evaluates Availability (`>=99.5%`), P95 Latency (`<=250ms`), and HTTP 5xx Error Rate (`<=0.5%`) across `baseline`, `turbulence`, and `recovery` phases.
2. **Blast-Radius Guardrails (`chaos/safety_guards.py`)**: Blocks control-plane namespaces (`kube-system`, `argocd`, `kyverno`), enforces a strict `<=25%` replica blast cap, honors `ChaosExempt=true`, and guards `Environment=prod`.
3. **Fault Injector Registry (`chaos/injectors/`)**: Supports controlled `pod_kill` and `network_latency` experiments with unconditional `rollback()` cleanup.
4. **Deterministic State Machine (`chaos/experiment_engine.py`)**: Orchestrates pre-flight safety, baseline verification, turbulence monitoring, circuit-breaker aborts, and tamper-evident SHA-256 receipts.

---

## 💻 Quick Start & Verification

```bash
git clone https://github.com/shrutibawase/chaos-resilience-platform.git
cd chaos-resilience-platform
pip install -r requirements.txt

# Run GameDay Chaos Verification Suite
python cli.py
python cli.py --json

# Execute Automated Unit Tests (4/4 Passing)
python -m unittest discover tests -v
```

---

## 📖 Architecture Documentation

- [Chaos Engineering Architecture & Blast-Radius Guardrails](docs/chaos-architecture-and-guardrails.md)
