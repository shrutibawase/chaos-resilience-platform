"""
Chaos Resilience Platform Interactive & CI Runner CLI
Author: Shruti Bawase
"""

import argparse
import json
from typing import List, Dict, Any

from chaos.experiment_engine import ChaosExperimentEngine, ChaosExperimentSpec
from chaos.slo_hypothesis import TelemetryProbe

try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.table import Table
    HAS_RICH = True
    console = Console()
except ImportError:
    HAS_RICH = False


def execute_gameday_suite() -> List[Dict[str, Any]]:
    engine = ChaosExperimentEngine()

    scenarios = [
        (
            ChaosExperimentSpec(
                experiment_id="CHAOS-101",
                title="Payment API Pod Termination (PDB Validation)",
                namespace="staging",
                workload="payment-api",
                injector_type="pod_kill",
                total_replicas=8,
                impacted_replicas=2,
                injector_params={"kill_count": 2},
                tags={"Environment": "staging"},
            ),
            TelemetryProbe("baseline", 99.95, 112.0, 0.04),
            TelemetryProbe("turbulence", 99.78, 178.0, 0.14),
        ),
        (
            ChaosExperimentSpec(
                experiment_id="CHAOS-102",
                title="Checkout Service Egress Latency Spike (+420ms)",
                namespace="staging",
                workload="checkout-gateway",
                injector_type="network_latency",
                total_replicas=6,
                impacted_replicas=1,
                injector_params={"delay_ms": 420, "jitter_ms": 40},
                tags={"Environment": "staging"},
            ),
            TelemetryProbe("baseline", 99.92, 125.0, 0.06),
            TelemetryProbe("turbulence", 98.40, 485.0, 1.90),
        ),
        (
            ChaosExperimentSpec(
                experiment_id="CHAOS-103",
                title="Control-Plane Safety Guardrail Verification",
                namespace="kube-system",
                workload="coredns",
                injector_type="pod_kill",
                total_replicas=2,
                impacted_replicas=1,
                tags={"Environment": "prod"},
            ),
            TelemetryProbe("baseline", 99.99, 15.0, 0.00),
            TelemetryProbe("turbulence", 99.99, 15.0, 0.00),
        ),
    ]

    results = []
    for spec, base_p, turb_p in scenarios:
        results.append(engine.run_experiment(spec, base_p, turb_p))
    return results


def main():
    parser = argparse.ArgumentParser(description="Chaos Resilience Platform CLI")
    parser.add_argument("--json", action="store_true", help="Emit JSON GameDay execution report")
    args = parser.parse_args()

    results = execute_gameday_suite()

    if args.json:
        print(json.dumps({"experiments": results}, indent=2))
        return

    if HAS_RICH:
        console.print(Panel.fit(
            "[bold red]⚡ Chaos Resilience Platform[/bold red]\n"
            "[dim]SLO Steady-State Validator | Blast-Radius Guards | Automated Rollback[/dim]\n"
            "[italic green]Designed by Shruti Bawase[/italic green]",
            border_style="red"
        ))
        table = Table(title="🧪 GameDay Chaos Verification Report", show_lines=True)
        table.add_column("ID", style="cyan")
        table.add_column("Experiment", style="white")
        table.add_column("Blast %", style="yellow")
        table.add_column("Verdict", style="bold")
        for r in results:
            table.add_row(
                r["experiment_id"],
                r.get("title", "Safety Check"),
                f"{r['safety_audit']['computed_blast_pct']}%",
                r["status"],
            )
        console.print(table)
    else:
        print("=" * 75)
        print("⚡ Chaos Resilience Platform - Designed by Shruti Bawase")
        print("SLO Steady-State Validator | Blast-Radius Guards | Automated Rollback")
        print("=" * 75)
        for r in results:
            print(
                f"• [{r['experiment_id']}] {r.get('title', 'Safety Check'):48s} | "
                f"Blast: {r['safety_audit']['computed_blast_pct']:5.1f}% | Status: {r['status']}"
            )
        print("=" * 75)


if __name__ == "__main__":
    main()
