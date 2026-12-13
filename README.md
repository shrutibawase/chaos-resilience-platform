# ⚡ Chaos Resilience Platform

[![Python](https://img.shields.io/badge/Python-3.11%2B-blue?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![Chaos Engineering](https://img.shields.io/badge/Chaos_Engineering-SLO_Verified-ef4444?style=for-the-badge)](https://principlesofchaos.org)
[![Kubernetes](https://img.shields.io/badge/Kubernetes-Fault_Injection-326CE5?style=for-the-badge&logo=kubernetes&logoColor=white)](https://kubernetes.io)

> **Architected by:** [Shruti Bawase](https://github.com/shrutibawase)  
> **Production Caliber:** Deterministic Kubernetes Fault-Injection Engine, Automated Steady-State SLO Hypothesis Validator, Blast-Radius Safety Guards, and Continuous GameDay Resilience Scoring.

---

## 🏛️ Chaos Engineering Principles & Control Plane

Modern distributed architectures cannot rely solely on staging happy-path testing. **Chaos Resilience Platform** continuously validates production-grade fault tolerance before real outages hit customers:

- **Steady-State Hypothesis Driven**: Every experiment captures P95 latency, availability %, and HTTP 5xx error rates *before*, *during*, and *after* fault injection.
- **Blast-Radius Guardrails**: Enforces hard percentage caps (`max_blast_radius_pct <= 25%`), mandatory `ChaosExempt=true` opt-outs, and automatic emergency abort circuits.
- **Automated Rollback Verification**: Immediately halts fault injection if error budgets breach SLO bounds.
