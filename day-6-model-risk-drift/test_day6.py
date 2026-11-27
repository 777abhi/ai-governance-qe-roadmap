"""Day 6 Unit Tests: Model Lineage Manifest, PSI Drift & Revalidation Triggers."""

import unittest

from govlab.model_risk import (
    LineageManifest,
    evaluate_drift_and_revalidation,
    population_stability_index,
    validate_lineage_manifest,
)


class TestDay6ModelRiskDrift(unittest.TestCase):
    def test_lineage_manifest_validation_and_immutability(self) -> None:
        valid = LineageManifest(
            model_id="credit-underwriting-v2",
            model_version="2.4.1",
            prompt_version="prompt-2026-04-12",
            dataset_version="golden-credit-2026q1",
            approved_by="mrm-committee-chair",
            risk_tier="TIER_1_HIGH",
        )
        res = validate_lineage_manifest(valid)
        self.assertTrue(res["passed"])
        self.assertEqual(len(str(res["digest"])), 64)

        mutable = LineageManifest(
            model_id="credit-underwriting-v2",
            model_version="latest",
            prompt_version="",
            dataset_version="golden-credit-2026q1",
            approved_by="mrm-committee-chair",
            risk_tier="TIER_1_HIGH",
        )
        bad = validate_lineage_manifest(mutable)
        self.assertFalse(bad["passed"])
        self.assertEqual(len(bad["breaches"]), 2)

    def test_psi_stable_vs_critical_drift(self) -> None:
        expected = [0.20, 0.25, 0.25, 0.20, 0.10]
        stable_actual = [0.19, 0.26, 0.24, 0.21, 0.10]
        psi_stable = population_stability_index(expected, stable_actual)
        self.assertLess(psi_stable, 0.10)

        shifted_actual = [0.05, 0.10, 0.20, 0.30, 0.35]
        psi_shifted = population_stability_index(expected, shifted_actual)
        self.assertGreaterEqual(psi_shifted, 0.25)

    def test_automated_revalidation_trigger_engine(self) -> None:
        expected = [0.20, 0.25, 0.25, 0.20, 0.10]
        ok = evaluate_drift_and_revalidation(
            expected_buckets=expected,
            actual_buckets=[0.19, 0.26, 0.24, 0.21, 0.10],
            baseline_accuracy=0.92,
            current_accuracy=0.90,
        )
        self.assertTrue(ok["passed"])
        self.assertEqual(ok["psi_status"], "STABLE")
        self.assertFalse(ok["revalidation_required"])

        breach = evaluate_drift_and_revalidation(
            expected_buckets=expected,
            actual_buckets=[0.05, 0.10, 0.20, 0.30, 0.35],
            baseline_accuracy=0.92,
            current_accuracy=0.83,
        )
        self.assertFalse(breach["passed"])
        self.assertEqual(breach["psi_status"], "CRITICAL_SHIFT")
        self.assertTrue(breach["revalidation_required"])
        self.assertEqual(len(breach["triggers"]), 2)


if __name__ == "__main__":
    unittest.main()
