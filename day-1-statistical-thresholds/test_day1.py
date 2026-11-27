"""Day 1 Unit Tests: Golden Dataset Evaluation, Wilson Score CI & Repeatability."""

import unittest

from govlab.statistical import (
    DecisionRecord,
    check_repeatability_variance,
    evaluate_error_tradeoff,
    evaluate_golden_dataset,
    wilson_confidence_interval,
)


class TestDay1StatisticalThresholds(unittest.TestCase):
    def setUp(self) -> None:
        # 20 deterministic credit underwriting golden cases:
        # 9 TP, 1 FP, 9 TN, 1 FN -> accuracy=0.90, precision=0.90, recall=0.90, fpr=0.10, fnr=0.10
        self.golden_records = [
            *[DecisionRecord(f"APP-TP-{i}", expected=1, predicted=1) for i in range(9)],
            DecisionRecord("APP-FP-0", expected=0, predicted=1),
            *[DecisionRecord(f"APP-TN-{i}", expected=0, predicted=0) for i in range(9)],
            DecisionRecord("APP-FN-0", expected=1, predicted=0),
        ]

    def test_golden_dataset_confusion_metrics(self) -> None:
        m = evaluate_golden_dataset(self.golden_records)
        self.assertEqual((m.tp, m.fp, m.tn, m.fn, m.total), (9, 1, 9, 1, 20))
        self.assertAlmostEqual(m.accuracy, 0.90, places=4)
        self.assertAlmostEqual(m.precision, 0.90, places=4)
        self.assertAlmostEqual(m.recall, 0.90, places=4)
        self.assertAlmostEqual(m.fpr, 0.10, places=4)
        self.assertAlmostEqual(m.fnr, 0.10, places=4)
        self.assertAlmostEqual(m.f1, 0.90, places=4)

    def test_wilson_confidence_interval_bounds(self) -> None:
        # 90/100 successes at 95% confidence -> ~[0.8256, 0.9448]
        low, high = wilson_confidence_interval(90, 100, confidence=0.95)
        self.assertGreater(low, 0.82)
        self.assertLess(low, 0.84)
        self.assertGreater(high, 0.94)
        self.assertLess(high, 0.96)
        # Lower bound enforces minimum statistical guarantee (> 0.80)
        self.assertGreaterEqual(low, 0.80)

        # Small sample (9/10) has much wider interval; lower bound drops below 0.80
        small_low, _ = wilson_confidence_interval(9, 10, confidence=0.95)
        self.assertLess(small_low, 0.80)

    def test_fp_fn_tradeoff_policy(self) -> None:
        m = evaluate_golden_dataset(self.golden_records)
        ok = evaluate_error_tradeoff(m, max_fpr=0.10, max_fnr=0.15, fp_cost=15.0, fn_cost=3.0)
        self.assertTrue(ok["passed"])
        self.assertEqual(ok["expected_cost"], 18.0)

        strict = evaluate_error_tradeoff(m, max_fpr=0.05, max_fnr=0.15)
        self.assertFalse(strict["passed"])
        self.assertEqual(len(strict["breaches"]), 1)

    def test_multi_run_repeatability_variance(self) -> None:
        stable = check_repeatability_variance([0.912, 0.915, 0.910, 0.918, 0.914])
        self.assertTrue(stable["passed"])
        self.assertLess(stable["stdev"], 0.01)

        noisy = check_repeatability_variance([0.92, 0.81, 0.95, 0.78, 0.89])
        self.assertFalse(noisy["passed"])
        self.assertGreaterEqual(len(noisy["breaches"]), 1)


if __name__ == "__main__":
    unittest.main()
