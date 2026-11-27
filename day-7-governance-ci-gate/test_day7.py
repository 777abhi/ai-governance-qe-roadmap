"""Day 7 Unit Tests: Regulatory Evidence Pack & Governance CI Gate."""

import json
import unittest

from govlab.evidence import (
    build_evidence_pack,
    render_markdown_dossier,
    serialize_evidence_pack,
)


class TestDay7GovernanceCiGate(unittest.TestCase):
    def test_evidence_pack_passes_when_all_pillars_pass(self) -> None:
        pillars = {
            "day-1-statistical-thresholds": {"passed": True, "summary": "OK (4 tests)"},
            "day-2-fairness-bias": {"passed": True, "summary": "OK (3 tests)"},
            "day-3-consumer-outcomes": {"passed": True, "summary": "OK (4 tests)"},
            "day-4-explainability-uncertainty": {"passed": True, "summary": "OK (4 tests)"},
            "day-5-auditable-hitl": {"passed": True, "summary": "OK (3 tests)"},
            "day-6-model-risk-drift": {"passed": True, "summary": "OK (3 tests)"},
        }
        pack = build_evidence_pack(
            release_id="rel-2026.05.01",
            lineage_digest="a" * 64,
            pillar_results=pillars,
            generated_at="2026-05-01T12:00:00Z",
        )
        self.assertEqual(pack["verdict"], "PASS")
        self.assertEqual(pack["blocking_pillars"], [])

        serialized = serialize_evidence_pack(pack)
        parsed = json.loads(serialized)
        self.assertEqual(parsed["release_id"], "rel-2026.05.01")

        md = render_markdown_dossier(pack)
        self.assertIn("# Regulatory AI Governance Evidence Pack", md)
        self.assertIn("**PASS**", md)

    def test_evidence_pack_blocks_release_on_any_pillar_breach(self) -> None:
        pillars = {
            "day-1-statistical-thresholds": {"passed": True, "summary": "OK"},
            "day-2-fairness-bias": {"passed": False, "summary": "Disparate impact 0.68 < 0.80"},
        }
        pack = build_evidence_pack(
            release_id="rel-2026.05.02",
            lineage_digest="b" * 64,
            pillar_results=pillars,
            generated_at="2026-05-02T12:00:00Z",
        )
        self.assertEqual(pack["verdict"], "FAIL")
        self.assertEqual(pack["blocking_pillars"], ["day-2-fairness-bias"])

        md = render_markdown_dossier(pack)
        self.assertIn("## Blocking Governance Breaches", md)
        self.assertIn("day-2-fairness-bias", md)


if __name__ == "__main__":
    unittest.main()
