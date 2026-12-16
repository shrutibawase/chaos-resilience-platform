# Production Deployment & Continuous GameDay Operations Guide

**Author**: Shruti Bawase  
**Release Version**: `v1.0.0`  
**Deployment Targets**: Hardened Non-Root Docker, Kubernetes Helm (`Deployment` + `CronJob`), Prometheus & Grafana  

---

## 1. Containerized Metrics & GameDay Server

Build and start the hardened non-root container (`USER 10001:10001`):

```bash
docker build -t chaos-resilience-platform:1.0.0 .
docker run -d --name chaos-platform \
  -p 9108:9108 \
  --read-only \
  --security-opt no-new-privileges:true \
  chaos-resilience-platform:1.0.0
```

### Exposed Endpoints
- `GET http://127.0.0.1:9108/healthz` -> JSON liveness & readiness probe
- `GET http://127.0.0.1:9108/gameday` -> Live multi-service GameDay report & Resilience Scorecard
- `GET http://127.0.0.1:9108/metrics` -> Prometheus OpenMetrics exposition (`chaos_resilience_score`, `chaos_experiment_status`)

---

## 2. Enterprise Kubernetes Deployment via Helm

Deploy both the always-on Prometheus exporter `Deployment` and the scheduled Monday `04:00 UTC` GameDay `CronJob`:

```bash
helm upgrade --install chaos-platform ./deploy/helm/chaos-platform \
  --namespace chaos-ops \
  --create-namespace \
  --set replicaCount=2 \
  --set cronjob.enabled=true
```

---

## 3. Grafana Dashboard Provisioning

Import `deploy/grafana_chaos_dashboard.json` into Grafana to visualize:
- Service Resilience Score (`0-100` Gauge)
- GameDay SLO Pass Rate %
- Error-Budget Frozen & Safety Blocked Counters
- Per-Workload Chaos Experiment Verdicts (`PASSED` vs `FROZEN_ERROR_BUDGET`)
