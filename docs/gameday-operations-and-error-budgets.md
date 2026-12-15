# Continuous GameDay Operations, Multi-Window Error Budgets & Resilience Grading

**Author**: Shruti Bawase  
**Scope**: `chaos/error_budget.py`, `chaos/topology_analyzer.py`, `chaos/scorecard.py`, `chaos/gameday_runner.py`  

---

## 1. Error Budget Freeze Gate (`error_budget.py`)

Chaos engineering must never compound an active customer outage. `ErrorBudgetGate` evaluates Google SRE multi-window burn rates before authorizing each experiment:

| Condition | Threshold | Automated Action |
|---|---|---|
| **Fast 1h Burn Rate** | $\ge 14.4\times$ allowed budget | `FROZEN_ERROR_BUDGET` (Halts injection immediately) |
| **Medium 6h Burn Rate** | $\ge 6.0\times$ allowed budget | `FROZEN_ERROR_BUDGET` |
| **Remaining 30-Day Budget** | $< 20.0\%$ | `FROZEN_ERROR_BUDGET` |

---

## 2. Microservice Cascading Topology Analyzer (`topology_analyzer.py`)

Using BFS traversal over service dependencies:
- **Hard Dependencies (`is_hard=True`)**: Failures propagate transitively downstream. Services with $\ge 2$ hard dependents are flagged as Single Points of Failure (`is_spof=True`).
- **Soft Dependencies (`is_hard=False`)**: Circuit breakers and cached fallbacks halt cascading propagation (`gracefully_degraded_consumers`).

---

## 3. Service Resilience Scorecard (`scorecard.py`)

Aggregates executed GameDay runs into a `0–100` score and letter grade (`A+` through `F`):

$$\text{Resilience Score} = (0.90 \times \text{SLO Pass Rate \%}) + (10 \times \text{Clean Rollback Ratio})$$

Pre-flight blocked or error-budget-frozen drills are excluded from pass-rate penalties so safety stops never artificially skew reliability scores.
