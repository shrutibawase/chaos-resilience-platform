# Security & Safe Chaos Governance Policy

**Maintainer:** [Shruti Bawase](https://github.com/shrutibawase) (`shrutibawase01@gmail.com`)

---

## Safe Chaos Execution Invariants

1. **Control-Plane Isolation**: Chaos drivers strictly deny mutations in `kube-system`, `kube-public`, `kube-node-lease`, `argocd`, `kyverno`, and `cert-manager`.
2. **Blast-Radius Ceiling**: Target impact is bounded to `<= 25%` of healthy replicas in automated sweeps.
3. **Production Explicit Opt-In**: Workloads tagged `Environment=prod` require explicit `allow_prod=True` override AND active error budget verification.
4. **Telemetry Freeze Enforcement**: Experiments automatically freeze whenever 1-hour burn rate exceeds `14.4x` or remaining 30-day error budget drops below `20%`.
5. **Immutable Audit Trail**: Every executed, aborted, or blocked experiment produces a SHA-256 execution receipt (`receipt_sha256`).

## Reporting Vulnerabilities

Please report suspected security issues responsibly to `shrutibawase01@gmail.com` before public disclosure.
