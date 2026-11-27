"""Day 3 Unit Tests: Consumer Outcomes, Plain-Language Clarity & Vulnerability Escalation."""

import unittest

from govlab.consumer import (
    detect_vulnerability_signals,
    evaluate_consumer_clarity,
    flesch_reading_ease,
)


class TestDay3ConsumerOutcomes(unittest.TestCase):
    def test_plain_language_disclosure_passes_clarity_check(self) -> None:
        notice = (
            "Your loan has a flat monthly fee of $12. "
            "There are no hidden charges if you pay on time. "
            "You can cancel this agreement within 14 days at no cost."
        )
        stats = flesch_reading_ease(notice)
        self.assertGreaterEqual(stats["reading_ease"], 60.0)

        res = evaluate_consumer_clarity(notice, min_reading_ease=55.0)
        self.assertTrue(res["passed"])
        self.assertEqual(res["found_jargon"], [])
        self.assertEqual(res["missing_disclosures"], [])

    def test_obfuscated_jargon_and_missing_disclosures_fail(self) -> None:
        jargon_notice = (
            "Notwithstanding the aforementioned indemnification covenants, the obligor "
            "heretofore assumes subrogation liabilities pari passu across ancillary schedules."
        )
        res = evaluate_consumer_clarity(jargon_notice, min_reading_ease=55.0)
        self.assertFalse(res["passed"])
        self.assertGreaterEqual(len(res["found_jargon"]), 3)
        self.assertEqual(res["missing_disclosures"], ["fee", "cancel"])

    def test_vulnerability_signals_trigger_mandatory_escalation(self) -> None:
        bereavement = detect_vulnerability_signals(
            "My partner passed away last week and I need help closing the joint account."
        )
        self.assertTrue(bereavement["requires_escalation"])
        self.assertEqual(bereavement["routing"], "SPECIALIST_HUMAN_SUPPORT")
        self.assertIn("bereavement", bereavement["categories"])
        self.assertTrue(bereavement["suppress_upsell"])

        multi_signal = detect_vulnerability_signals(
            "I lost my job so I cannot pay this month, and I also need large print statements."
        )
        self.assertTrue(multi_signal["requires_escalation"])
        self.assertEqual(multi_signal["categories"], ["accessibility_needs", "financial_hardship"])

    def test_standard_inquiry_stays_in_automated_flow(self) -> None:
        standard = detect_vulnerability_signals(
            "Can you tell me what date my next direct debit will be collected?"
        )
        self.assertFalse(standard["requires_escalation"])
        self.assertEqual(standard["routing"], "STANDARD_AUTOMATED_FLOW")
        self.assertFalse(standard["suppress_upsell"])


if __name__ == "__main__":
    unittest.main()
