"""Day 4 Unit Tests: Reason-Code Completeness, Confidence Calibration (ECE) & Abstention."""

import unittest

from govlab.explainability import (
    CalibratedPrediction,
    enforce_abstention_policy,
    expected_calibration_error,
    validate_adverse_explanation,
)


class TestDay4ExplainabilityUncertainty(unittest.TestCase):
    def test_valid_adverse_decision_explanation(self) -> None:
        res = validate_adverse_explanation(
            decision="DECLINE",
            reason_codes=["RC_DTI_HIGH", "RC_UTILIZATION_HIGH"],
            explanation_text=(
                "We declined the application because your debt-to-income ratio and revolving "
                "credit utilization exceed our current underwriting limits."
            ),
        )
        self.assertTrue(res["passed"])

    def test_missing_reason_codes_and_protected_attribute_leak_fail(self) -> None:
        missing = validate_adverse_explanation(
            decision="DECLINE",
            reason_codes=[],
            explanation_text="Declined.",
        )
        self.assertFalse(missing["passed"])
        self.assertGreaterEqual(len(missing["breaches"]), 2)

        leaked = validate_adverse_explanation(
            decision="DECLINE",
            reason_codes=["RC_DTI_HIGH"],
            explanation_text="Declined due to high DTI and postal_proxy risk weighting.",
        )
        self.assertFalse(leaked["passed"])
        self.assertTrue(any("leaked" in b.lower() for b in leaked["breaches"]))

    def test_expected_calibration_error_distinguishes_overconfident_model(self) -> None:
        # Well-calibrated predictions: 0.80 confidence -> 8/10 correct; 0.20 -> 2/10 correct
        well_calibrated = [
            *[CalibratedPrediction(f"HI-OK-{i}", 0.80, 1) for i in range(8)],
            *[CalibratedPrediction(f"HI-ERR-{i}", 0.80, 0) for i in range(2)],
            *[CalibratedPrediction(f"LO-OK-{i}", 0.20, 1) for i in range(2)],
            *[CalibratedPrediction(f"LO-ERR-{i}", 0.20, 0) for i in range(8)],
        ]
        good = expected_calibration_error(well_calibrated, num_bins=10)
        self.assertAlmostEqual(good["ece"], 0.0, places=4)

        # Overconfident predictions: 0.95 confidence but only 5/10 correct -> ECE = 0.45
        overconfident = [
            *[CalibratedPrediction(f"OC-OK-{i}", 0.95, 1) for i in range(5)],
            *[CalibratedPrediction(f"OC-ERR-{i}", 0.95, 0) for i in range(5)],
        ]
        bad = expected_calibration_error(overconfident, num_bins=10)
        self.assertGreater(bad["ece"], 0.40)

    def test_low_confidence_abstention_policy(self) -> None:
        low = enforce_abstention_policy("APPROVE", confidence=0.62, min_confidence=0.75)
        self.assertTrue(low["abstained"])
        self.assertEqual(low["final_decision"], "ABSTAIN_ESCALATE")

        high = enforce_abstention_policy("APPROVE", confidence=0.88, min_confidence=0.75)
        self.assertFalse(high["abstained"])
        self.assertEqual(high["final_decision"], "APPROVE")


if __name__ == "__main__":
    unittest.main()
