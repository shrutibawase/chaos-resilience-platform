"""
Automated Unit Test Suite for Chaos Engineering Core Engine,
SLO Hypothesis Validation, Blast-Radius Safety Guards & Fault Injectors
Author: Shruti Bawase
"""

import unittest

from chaos.slo_hypothesis import SteadyStateHypothesisValidator, SLOThreshold, TelemetryProbe
from chaos.safety_guards import BlastRadiusGuard
from chaos.injectors.base import FaultInjectorRegistry
from chaos.experiment_engine import ChaosExperimentEngine, ChaosExperimentSpec, ExperimentStatus


class TestChaosCoreEngine(unittest.TestCase):

    def test_slo_hypothesis_validator_detects_all_breaches(self):
        validator = SteadyStateHypothesisValidator(SLOThreshold(99.5, 250.0, 0.5))

        healthy = validator.evaluate(TelemetryProbe("baseline", 99.9, 120.0, 0.1))
        self.assertTrue(healthy.passed)
        self.assertEqual(len(healthy.breaches), 0)

        breached = validator.evaluate(TelemetryProbe("turbulence", 97.0, 500.0, 2.0))
        self.assertFalse(breached.passed)
        self.assertEqual(len(breached.breaches), 3)

    def test_blast_radius_guard_blocks_unsafe_targets(self):
        guard = BlastRadiusGuard(max_blast_radius_pct=25.0)

        # Protected namespace
        ns_fail = guard.validate_target("kube-system", 10, 1)
        self.assertFalse(ns_fail.approved)

        # Exceeds blast radius percentage (2/4 = 50% > 25%)
        pct_fail = guard.validate_target("staging", 4, 2)
        self.assertFalse(pct_fail.approved)
        self.assertEqual(pct_fail.computed_blast_pct, 50.0)

        # ChaosExempt tag blocks target
        exempt_fail = guard.validate_target("staging", 10, 1, tags={"ChaosExempt": "true"})
        self.assertFalse(exempt_fail.approved)

        # Production guard blocks without explicit allow_prod=True
        prod_fail = guard.validate_target("payments", 10, 1, tags={"Environment": "prod"}, allow_prod=False)
        self.assertFalse(prod_fail.approved)

        # Valid staging experiment passes
        ok = guard.validate_target("staging", 8, 2, tags={"Environment": "staging"})
        self.assertTrue(ok.approved)
        self.assertEqual(ok.computed_blast_pct, 25.0)

    def test_fault_injector_registry_and_rollback(self):
        reg = FaultInjectorRegistry()
        self.assertTrue({"network_latency", "pod_kill", "cpu_stress", "dns_blackhole", "az_drain"}.issubset(set(reg.list_injectors())))

        drv = reg.get("network_latency")
        inj = drv.inject("staging", "checkout", {"delay_ms": 200})
        self.assertEqual(inj.status, "INJECTED")

        rb = drv.rollback(inj)
        self.assertEqual(rb.status, "ROLLED_BACK")
        self.assertTrue(rb.parameters["netem_rule_flushed"])

        with self.assertRaises(KeyError):
            reg.get("unknown_fault")

    def test_experiment_engine_passed_and_circuit_breaker_abort(self):
        engine = ChaosExperimentEngine()

        pass_spec = ChaosExperimentSpec(
            experiment_id="EXP-PASS",
            title="Resilient service check",
            namespace="staging",
            workload="orders-api",
            injector_type="pod_kill",
            total_replicas=8,
            impacted_replicas=2,
        )
        pass_res = engine.run_experiment(
            pass_spec,
            TelemetryProbe("baseline", 99.95, 100.0, 0.05),
            TelemetryProbe("turbulence", 99.70, 190.0, 0.20),
        )
        self.assertEqual(pass_res["status"], ExperimentStatus.PASSED.value)
        self.assertFalse(pass_res["aborted"])
        self.assertEqual([a["status"] for a in pass_res["actions"]], ["INJECTED", "ROLLED_BACK"])
        self.assertIn("receipt_sha256", pass_res)

        # Turbulence SLO breach triggers abort + guaranteed rollback
        breach_res = engine.run_experiment(
            pass_spec,
            TelemetryProbe("baseline", 99.95, 100.0, 0.05),
            TelemetryProbe("turbulence", 96.0, 620.0, 3.5),
        )
        self.assertEqual(breach_res["status"], ExperimentStatus.FAILED_SLO_BREACH.value)
        self.assertTrue(breach_res["aborted"])
        self.assertEqual(breach_res["actions"][-1]["status"], "ROLLED_BACK")

        # Unhealthy baseline aborts before injecting faults
        bad_base = engine.run_experiment(
            pass_spec,
            TelemetryProbe("baseline", 95.0, 500.0, 4.0),
            TelemetryProbe("turbulence", 99.9, 100.0, 0.0),
        )
        self.assertEqual(bad_base["status"], ExperimentStatus.ABORTED_UNHEALTHY_BASELINE.value)
        self.assertEqual(len(bad_base["actions"]), 0)


if __name__ == "__main__":
    unittest.main()
