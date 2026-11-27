"""Day 5 Unit Tests: HITL Boundary Gates, SLA Timers, Hash-Chained Audit Ledger & Review Rights."""

import unittest

from govlab.hitl import (
    AuditEntry,
    AuditLedger,
    TransactionRequest,
    evaluate_hitl_gate,
    verify_automated_review_rights,
)


class TestDay5AuditableHitl(unittest.TestCase):
    def test_hitl_boundary_and_sla_enforcement(self) -> None:
        # Low-value, low-risk transaction passes without HITL
        small = TransactionRequest("TX-001", amount=1200.0, risk_tier="LOW", automated_decision="APPROVE")
        self.assertTrue(evaluate_hitl_gate(small)["passed"])

        # High-value transaction without human approval fails
        unapproved = TransactionRequest("TX-002", amount=25000.0, risk_tier="MEDIUM", automated_decision="APPROVE")
        res_unapproved = evaluate_hitl_gate(unapproved)
        self.assertFalse(res_unapproved["passed"])
        self.assertTrue(res_unapproved["requires_hitl"])

        # High-risk transaction approved within SLA passes
        approved_ok = TransactionRequest(
            "TX-003",
            amount=5000.0,
            risk_tier="HIGH",
            automated_decision="REFER",
            human_approved=True,
            reviewer_id="underwriter-42",
            queue_wait_minutes=25,
        )
        self.assertTrue(evaluate_hitl_gate(approved_ok, sla_minutes=60)["passed"])

        # High-risk transaction breaching SLA fails
        sla_breach = TransactionRequest(
            "TX-004",
            amount=5000.0,
            risk_tier="HIGH",
            automated_decision="REFER",
            human_approved=True,
            reviewer_id="underwriter-42",
            queue_wait_minutes=95,
        )
        res_sla = evaluate_hitl_gate(sla_breach, sla_minutes=60)
        self.assertFalse(res_sla["passed"])
        self.assertTrue(res_sla["sla_breached"])

    def test_hash_chained_audit_ledger_detects_tampering(self) -> None:
        ledger = AuditLedger()
        ledger.append("2026-05-01T09:00:00Z", "TX-003", "underwriter-42", "OVERRIDE_APPROVE", "Verified collateral docs")
        ledger.append("2026-05-01T09:15:00Z", "TX-005", "claims-lead-07", "CONFIRM_DECLINE", "Outside policy window")

        verified = ledger.verify_chain()
        self.assertTrue(verified["valid"])
        self.assertEqual(verified["length"], 2)

        # Simulate silent post-hoc tampering of entry 0's rationale
        orig = ledger._entries[0]
        ledger._entries[0] = AuditEntry(
            index=orig.index,
            timestamp=orig.timestamp,
            request_id=orig.request_id,
            actor_id=orig.actor_id,
            action=orig.action,
            rationale="TAMPERED RATIONALE",
            prev_hash=orig.prev_hash,
            entry_hash=orig.entry_hash,
        )
        tampered = ledger.verify_chain()
        self.assertFalse(tampered["valid"])
        self.assertEqual(tampered["broken_at"], 0)

    def test_automated_decision_review_rights(self) -> None:
        valid_notice = {
            "human_review_available": True,
            "appeal_channel": "appeals@regulated-service.example",
            "appeal_window_days": 30,
            "decision_explanation_attached": True,
        }
        self.assertTrue(verify_automated_review_rights(valid_notice)["passed"])

        invalid_notice = {
            "human_review_available": False,
            "appeal_channel": "",
            "appeal_window_days": 7,
            "decision_explanation_attached": False,
        }
        res = verify_automated_review_rights(invalid_notice)
        self.assertFalse(res["passed"])
        self.assertEqual(len(res["breaches"]), 4)


if __name__ == "__main__":
    unittest.main()
