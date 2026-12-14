"""
Automated Unit Test Suite for Advanced Fault Injectors & Chaos Mesh CRD Compiler
Author: Shruti Bawase
"""

import unittest
from chaos.injectors.base import FaultInjectorRegistry
from chaos.experiment_engine import ChaosExperimentEngine, ChaosExperimentSpec, ExperimentStatus
from chaos.slo_hypothesis import TelemetryProbe
from chaos.crd_compiler import ChaosMeshCRDCompiler


class TestAdvancedInjectorsAndCRD(unittest.TestCase):

    def setUp(self):
        self.registry = FaultInjectorRegistry()
        self.engine = ChaosExperimentEngine(registry=self.registry)

    def test_all_seven_injectors_inject_and_rollback(self):
        expected = {
            "pod_kill",
            "network_latency",
            "cpu_stress",
            "memory_stress",
            "dns_blackhole",
            "packet_loss",
            "az_drain",
        }
        self.assertEqual(set(self.registry.list_injectors()), expected)

        for name in expected:
            drv = self.registry.get(name)
            inj = drv.inject("staging", "checkout-api", {"load_pct": 120, "loss_pct": 90, "alloc_mib": 16384})
            self.assertEqual(inj.status, "INJECTED")
            rb = drv.rollback(inj)
            self.assertEqual(rb.status, "ROLLED_BACK")

    def test_stress_and_loss_safety_clamping(self):
        cpu_action = self.registry.get("cpu_stress").inject("staging", "svc", {"load_pct": 100})
        self.assertEqual(cpu_action.parameters["load_pct"], 95)

        mem_action = self.registry.get("memory_stress").inject("staging", "svc", {"alloc_mib": 99999})
        self.assertEqual(mem_action.parameters["alloc_mib"], 4096)

        loss_action = self.registry.get("packet_loss").inject("staging", "svc", {"loss_pct": 99.0})
        self.assertEqual(loss_action.parameters["loss_pct"], 50.0)

    def test_az_drain_experiment_passes_with_rollback(self):
        spec = ChaosExperimentSpec(
            experiment_id="EXP-AZ-01",
            title="Validate EastUS2 AZ1 failure tolerance",
            namespace="staging",
            workload="orders-api",
            injector_type="az_drain",
            total_replicas=9,
            impacted_replicas=2,
            injector_params={"target_zone": "eastus2-1"},
        )
        res = self.engine.run_experiment(
            spec,
            TelemetryProbe("baseline", 99.95, 100.0, 0.02),
            TelemetryProbe("turbulence", 99.70, 175.0, 0.15),
        )
        self.assertEqual(res["status"], ExperimentStatus.PASSED.value)
        self.assertTrue(res["actions"][1]["parameters"]["uncordoned"])

    def test_chaos_mesh_crd_compilation_all_supported_kinds(self):
        cases = [
            ("pod_kill", "PodChaos", "action: pod-kill"),
            ("network_latency", "NetworkChaos", 'latency: "180ms"'),
            ("packet_loss", "NetworkChaos", 'loss: "15.0"'),
            ("cpu_stress", "StressChaos", "load: 80"),
            ("memory_stress", "StressChaos", 'size: "512MiB"'),
            ("dns_blackhole", "DNSChaos", "stripe.api.external"),
        ]
        for inj_type, expected_kind, expected_snippet in cases:
            spec = ChaosExperimentSpec(
                experiment_id=f"EXP-{inj_type}",
                title="CRD compile test",
                namespace="staging",
                workload="payment-api",
                injector_type=inj_type,
                total_replicas=8,
                impacted_replicas=2,
            )
            yaml_out = ChaosMeshCRDCompiler.compile_yaml(spec, duration="90s")
            self.assertIn(f"kind: {expected_kind}", yaml_out)
            self.assertIn("duration: 90s", yaml_out)
            self.assertIn('value: "25"', yaml_out)
            self.assertIn(expected_snippet, yaml_out)

    def test_chaos_mesh_crd_rejects_unmapped_injector(self):
        spec = ChaosExperimentSpec("EXP-UNMAPPED", "Bad", "staging", "app", "az_drain", 4, 1)
        with self.assertRaises(ValueError):
            ChaosMeshCRDCompiler.compile_yaml(spec)


if __name__ == "__main__":
    unittest.main()
