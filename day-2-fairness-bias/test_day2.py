"""Day 2 Unit Tests: Algorithmic Fairness, Disparate Impact & Proxy Detection."""

import unittest

from govlab.fairness import (
    CohortOutcome,
    demographic_parity_difference,
    detect_proxy_variables,
    disparate_impact_ratio,
    equalized_odds_gaps,
    evaluate_fairness_suite,
)


class TestDay2FairnessBias(unittest.TestCase):
    def _balanced_records(self) -> list[CohortOutcome]:
        # Cohort A: 10 positives (8 approved -> TPR=0.80), 10 negatives (2 approved -> FPR=0.20), SR=0.50
        # Cohort B: 10 positives (8 approved -> TPR=0.80), 10 negatives (1 approved -> FPR=0.10), SR=0.45
        records: list[CohortOutcome] = []
        for i in range(8):
            records.append(CohortOutcome(f"A-TP-{i}", "cohort_a", 1, 1))
            records.append(CohortOutcome(f"B-TP-{i}", "cohort_b", 1, 1))
        for i in range(2):
            records.append(CohortOutcome(f"A-FN-{i}", "cohort_a", 1, 0))
            records.append(CohortOutcome(f"B-FN-{i}", "cohort_b", 1, 0))
        for i in range(2):
            records.append(CohortOutcome(f"A-FP-{i}", "cohort_a", 0, 1))
        for i in range(8):
            records.append(CohortOutcome(f"A-TN-{i}", "cohort_a", 0, 0))
        records.append(CohortOutcome("B-FP-0", "cohort_b", 0, 1))
        for i in range(9):
            records.append(CohortOutcome(f"B-TN-{i}", "cohort_b", 0, 0))
        return records

    def _biased_records(self) -> list[CohortOutcome]:
        # Cohort A: SR=0.70 (TPR=0.90, FPR=0.50); Cohort B: SR=0.30 (TPR=0.50, FPR=0.10)
        records: list[CohortOutcome] = []
        for i in range(9):
            records.append(CohortOutcome(f"A-TP-{i}", "cohort_a", 1, 1))
        records.append(CohortOutcome("A-FN-0", "cohort_a", 1, 0))
        for i in range(5):
            records.append(CohortOutcome(f"A-FP-{i}", "cohort_a", 0, 1))
            records.append(CohortOutcome(f"A-TN-{i}", "cohort_a", 0, 0))

        for i in range(5):
            records.append(CohortOutcome(f"B-TP-{i}", "cohort_b", 1, 1))
            records.append(CohortOutcome(f"B-FN-{i}", "cohort_b", 1, 0))
        records.append(CohortOutcome("B-FP-0", "cohort_b", 0, 1))
        for i in range(9):
            records.append(CohortOutcome(f"B-TN-{i}", "cohort_b", 0, 0))
        return records

    def test_fair_model_passes_all_fairness_gates(self) -> None:
        res = evaluate_fairness_suite(self._balanced_records())
        self.assertTrue(res["passed"])
        self.assertAlmostEqual(res["dpd"], 0.05, places=4)
        self.assertAlmostEqual(res["disparate_impact"], 0.90, places=4)
        self.assertLessEqual(res["equalized_odds"]["max_gap"], 0.10)

    def test_biased_model_fails_four_fifths_and_equalized_odds(self) -> None:
        biased = self._biased_records()
        self.assertAlmostEqual(demographic_parity_difference(biased), 0.40, places=4)
        self.assertLess(disparate_impact_ratio(biased), 0.80)
        eo = equalized_odds_gaps(biased)
        self.assertAlmostEqual(eo["tpr_gap"], 0.40, places=4)
        self.assertAlmostEqual(eo["fpr_gap"], 0.40, places=4)

        res = evaluate_fairness_suite(biased)
        self.assertFalse(res["passed"])
        self.assertEqual(len(res["breaches"]), 3)

    def test_proxy_variable_correlation_detector(self) -> None:
        protected = [0, 0, 0, 0, 0, 1, 1, 1, 1, 1]
        features = {
            "debt_to_income": [0.22, 0.35, 0.28, 0.41, 0.30, 0.25, 0.39, 0.29, 0.33, 0.31],
            "postal_code_tier": [1, 1, 2, 1, 1, 5, 5, 4, 5, 5],
        }
        report = detect_proxy_variables(features, protected, threshold=0.60)
        self.assertFalse(report["passed"])
        self.assertEqual(report["flagged_proxies"], ["postal_code_tier"])
        self.assertLess(abs(report["correlations"]["debt_to_income"]), 0.30)


if __name__ == "__main__":
    unittest.main()
