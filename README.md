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
3. **Fault Injector Registry (`chaos/injectors/`)**: Supports 7 production fault drivers (`pod_kill`, `network_latency`, `packet_loss`, `cpu_stress`, `memory_stress`, `dns_blackhole`, `az_drain`) with safety clamping and unconditional `rollback()` cleanup.
4. **Deterministic State Machine & Chaos Mesh CRD Compiler (`chaos/experiment_engine.py`, `chaos/crd_compiler.py`)**: Orchestrates pre-flight safety, circuit-breaker aborts, SHA-256 receipts, and compiles declarative `chaos-mesh.org/v1alpha1` YAML manifests.
5. **Continuous GameDay, Burn-Rate Gates & Scorecard (`chaos/error_budget.py`, `chaos/topology_analyzer.py`, `chaos/scorecard.py`, `chaos/gameday_runner.py`)**: Enforces multi-window SRE error budget freeze gates (`14.4x` 1h / `6.0x` 6h), detects microservice SPOF cascading blast radii, and scores GameDay runs (`0–100`, Grade `A+`–`F`).
6. **Observability & Hardened Cloud Packaging (`chaos/metrics_exporter.py`, `Dockerfile`, `deploy/`)**: Exposes Prometheus OpenMetrics (`/metrics`, `/gameday`, `/healthz` on `:9108`), Grafana Continuous Chaos dashboard, non-root `USER 10001:10001` Docker container, and Helm Chart with weekly `CronJob`.

---

## 💻 Quick Start & Verification

```bash
git clone https://github.com/shrutibawase/chaos-resilience-platform.git
cd chaos-resilience-platform
pip install -r requirements.txt

# Run Core & Enterprise GameDay Chaos Verification Suites
python cli.py
python cli.py --gameday
python cli.py --gameday --json

# Execute Automated Unit & E2E Integration Tests (16/16 Passing)
python -m unittest discover tests -v
```

### Container & Kubernetes Helm Deployment
```bash
# Non-root Docker image
docker build -t chaos-resilience-platform:1.0.0 .
docker run -d -p 9108:9108 --read-only chaos-resilience-platform:1.0.0

# Kubernetes Helm Chart (Metrics Exporter + Weekly GameDay CronJob)
helm upgrade --install chaos-platform ./deploy/helm/chaos-platform --namespace chaos-ops --create-namespace
```

---

## 📖 Architecture Documentation

- [Chaos Engineering Architecture & Blast-Radius Guardrails](docs/chaos-architecture-and-guardrails.md)
- [Fault Injection Catalog & Chaos Mesh CRD Reference](docs/fault-injection-catalog-and-crds.md)
- [Continuous GameDay Operations, Multi-Window Error Budgets & Resilience Grading](docs/gameday-operations-and-error-budgets.md)
- [Production Docker, Helm & Prometheus Operations Guide](docs/production-gameday-deployment.md)
- [Blast-Radius Security Governance Policy](SECURITY.md)
- [Release Changelog (v1.0.0)](CHANGELOG.md)

---

**Release Sign-Off:** `v1.0.0` Production Ready — Architected by [Shruti Bawase](https://github.com/shrutibawase)
