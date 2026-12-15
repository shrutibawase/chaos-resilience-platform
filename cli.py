"""
Chaos Resilience Platform Interactive & CI Runner CLI
Supports Core Chaos Verification (default) and Enterprise GameDay Scorecard (--gameday).
Author: Shruti Bawase
"""

import os
import argparse
import json
from typing import List, Dict, Any

from chaos.experiment_engine import ChaosExperimentEngine, ChaosExperimentSpec
from chaos.slo_hypothesis import TelemetryProbe
from chaos.gameday_runner import GameDayOrchestrator

try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.table import Table
    HAS_RICH = True
    console = Console()
except ImportError:
    HAS_RICH = False


CATALOG_PATH = os.path.join(os.path.dirname(__file__), "chaos", "scenarios", "gameday_catalog.json")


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


def run_enterprise_gameday(as_json: bool = False) -> None:
    with open(CATALOG_PATH, "r", encoding="utf-8") as f:
        scenarios = json.load(f)

    report = GameDayOrchestrator().run_suite(scenarios)
    if as_json:
        print(json.dumps(report, indent=2))
        return

    sc = report["scorecard"]
    if HAS_RICH:
        console.print(Panel.fit(
            "[bold red]⚡ Chaos Resilience Platform — Enterprise GameDay[/bold red]\n"
            f"[bold green]Resilience Score: {sc['resilience_score']}/100 (Grade: {sc['grade']})[/bold green]\n"
            "[italic green]Designed by Shruti Bawase[/italic green]",
            border_style="red"
        ))
        table = Table(title="🧪 GameDay Catalog & Error Budget Gates", show_lines=True)
        table.add_column("ID", style="cyan")
        table.add_column("Experiment", style="white")
        table.add_column("Workload", style="yellow")
        table.add_column("Verdict", style="bold")
        for r in report["experiments"]:
            table.add_row(r["experiment_id"], r["title"], r.get("workload", "-"), r["status"])
        console.print(table)
    else:
        print("=" * 78)
        print("⚡ Chaos Resilience Platform — Enterprise GameDay (Designed by Shruti Bawase)")
        print(f"🏆 Resilience Score: {sc['resilience_score']}/100 (Grade: {sc['grade']}) | Pass Rate: {sc['pass_rate_pct']}%")
        print("=" * 78)
        for r in report["experiments"]:
            print(f"• [{r['experiment_id']}] {r['title']:42s} | {r.get('workload','-'):16s} | {r['status']}")
        print("=" * 78)


def main():
    parser = argparse.ArgumentParser(description="Chaos Resilience Platform CLI")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    parser.add_argument("--gameday", action="store_true", help="Execute full enterprise GameDay catalog & compute Scorecard")
    args = parser.parse_args()

    if args.gameday:
        run_enterprise_gameday(as_json=args.json)
        return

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
        table = Table(title="🧪 Core Chaos Verification Report", show_lines=True)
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
