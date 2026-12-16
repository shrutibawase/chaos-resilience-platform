# Changelog

All notable engineering milestones for **Chaos Resilience Platform** (`shrutibawase/chaos-resilience-platform`) are documented in this file.

## [1.0.0] - 2026-12-16

### Added — Day 4: Prometheus Exporter, Helm Chart, E2E Tests & `v1.0.0` Release
- Prometheus OpenMetrics HTTP server (`chaos/metrics_exporter.py`) serving `/metrics`, `/gameday`, and `/healthz`.
- Multi-stage non-root `Dockerfile` (`USER 10001:10001`) and `.dockerignore`.
- Enterprise Helm Chart (`deploy/helm/chaos-platform/`) with hardened exporter `Deployment`, `Service`, and weekly Monday `04:00 UTC` GameDay `CronJob`.
- Grafana Continuous Chaos Dashboard JSON (`deploy/grafana_chaos_dashboard.json`).
- End-to-end integration tests (`tests/test_e2e_chaos.py`), Production Guide (`docs/production-gameday-deployment.md`), and `SECURITY.md`.

### Added — Day 3: Continuous GameDay Orchestrator, Error Budget Gates & Scorecards
- Google SRE multi-window `ErrorBudgetGate` (`14.4x` 1h / `6.0x` 6h burn rates) (`chaos/error_budget.py`).
- Microservice dependency graph & cascading SPOF analyzer (`chaos/topology_analyzer.py`).
- Weighted `ResilienceScorecard` (`0–100`, Grade `A+`–`F`), `GameDayOrchestrator`, declarative `gameday_catalog.json`, `--gameday` CLI mode, and weekly CI workflow.

### Added — Day 2: Advanced Fault Injectors & Chaos Mesh CRD Compiler
- `CPUStressInjector`, `MemoryStressInjector`, `DNSBlackholeInjector`, `PacketLossInjector`, and `AvailabilityZoneDrainInjector` with built-in safety ceilings.
- Declarative `ChaosMeshCRDCompiler` generating `chaos-mesh.org/v1alpha1` (`PodChaos`, `NetworkChaos`, `StressChaos`, `DNSChaos`) manifests (`chaos/crd_compiler.py`).

### Added — Day 1: Core Chaos Engine, Blast-Radius Safety & SLO Validator
- Steady-State SLO Hypothesis engine (`chaos/slo_hypothesis.py`), `BlastRadiusGuard` (`<=25%` cap, protected namespaces), `ChaosExperimentEngine` with SHA-256 receipts, CLI, CI workflow, and unit test suite.
