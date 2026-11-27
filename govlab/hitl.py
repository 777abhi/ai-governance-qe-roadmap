"""Day 5: Auditable Human-in-the-Loop (HITL) Gates, SLA Timers & Hash-Chained Ledger."""

from dataclasses import asdict, dataclass
import hashlib
import json
from typing import Dict, List, Optional


@dataclass(frozen=True)
class TransactionRequest:
    """Regulated transaction or decision subject to HITL boundary controls."""

    request_id: str
    amount: float
    risk_tier: str  # "LOW", "MEDIUM", "HIGH"
    automated_decision: str
    human_approved: bool = False
    reviewer_id: Optional[str] = None
    queue_wait_minutes: int = 0


def evaluate_hitl_gate(
    req: TransactionRequest,
    amount_threshold: float = 10000.0,
    sla_minutes: int = 60,
) -> Dict[str, object]:
    """Enforce mandatory human approval above financial/risk boundaries and check SLA timers."""
    requires_hitl = req.amount >= amount_threshold or req.risk_tier == "HIGH"
    breaches: List[str] = []

    if requires_hitl and not req.human_approved:
        breaches.append(
            f"HITL approval required for amount={req.amount} / risk_tier={req.risk_tier}"
        )
    if requires_hitl and req.human_approved and not req.reviewer_id:
        breaches.append("HITL approval missing accountable reviewer_id")
    if requires_hitl and req.queue_wait_minutes > sla_minutes:
        breaches.append(
            f"HITL SLA breached: waited {req.queue_wait_minutes}m > {sla_minutes}m limit"
        )

    return {
        "passed": len(breaches) == 0,
        "request_id": req.request_id,
        "requires_hitl": requires_hitl,
        "sla_breached": requires_hitl and req.queue_wait_minutes > sla_minutes,
        "breaches": breaches,
    }


@dataclass(frozen=True)
class AuditEntry:
    index: int
    timestamp: str
    request_id: str
    actor_id: str
    action: str
    rationale: str
    prev_hash: str
    entry_hash: str


class AuditLedger:
    """Append-only SHA-256 hash-chained override & governance audit ledger."""

    GENESIS_HASH = "0" * 64

    def __init__(self) -> None:
        self._entries: List[AuditEntry] = []

    @staticmethod
    def _compute_hash(
        index: int,
        timestamp: str,
        request_id: str,
        actor_id: str,
        action: str,
        rationale: str,
        prev_hash: str,
    ) -> str:
        payload = json.dumps(
            {
                "index": index,
                "timestamp": timestamp,
                "request_id": request_id,
                "actor_id": actor_id,
                "action": action,
                "rationale": rationale,
                "prev_hash": prev_hash,
            },
            sort_keys=True,
        ).encode("utf-8")
        return hashlib.sha256(payload).hexdigest()

    def append(
        self,
        timestamp: str,
        request_id: str,
        actor_id: str,
        action: str,
        rationale: str,
    ) -> AuditEntry:
        if not actor_id.strip() or not rationale.strip():
            raise ValueError("Audit entry requires non-empty actor_id and rationale.")
        prev_hash = self._entries[-1].entry_hash if self._entries else self.GENESIS_HASH
        index = len(self._entries)
        entry_hash = self._compute_hash(
            index, timestamp, request_id, actor_id, action, rationale, prev_hash
        )
        entry = AuditEntry(
            index=index,
            timestamp=timestamp,
            request_id=request_id,
            actor_id=actor_id,
            action=action,
            rationale=rationale,
            prev_hash=prev_hash,
            entry_hash=entry_hash,
        )
        self._entries.append(entry)
        return entry

    @property
    def entries(self) -> List[AuditEntry]:
        return list(self._entries)

    def verify_chain(self) -> Dict[str, object]:
        """Recompute every SHA-256 link and detect any tampering or break in continuity."""
        expected_prev = self.GENESIS_HASH
        for i, entry in enumerate(self._entries):
            if entry.index != i:
                return {"valid": False, "broken_at": i, "reason": "Index mismatch"}
            if entry.prev_hash != expected_prev:
                return {"valid": False, "broken_at": i, "reason": "Previous hash link mismatch"}
            recomputed = self._compute_hash(
                entry.index,
                entry.timestamp,
                entry.request_id,
                entry.actor_id,
                entry.action,
                entry.rationale,
                entry.prev_hash,
            )
            if recomputed != entry.entry_hash:
                return {"valid": False, "broken_at": i, "reason": "Entry digest tampered"}
            expected_prev = entry.entry_hash

        return {
            "valid": True,
            "length": len(self._entries),
            "head_hash": expected_prev,
        }

    def export_json(self) -> str:
        return json.dumps([asdict(e) for e in self._entries], indent=2)


def verify_automated_review_rights(notice_payload: Dict[str, object]) -> Dict[str, object]:
    """Verify customer rights to contest an automated decision and request human review."""
    required_fields = (
        "human_review_available",
        "appeal_channel",
        "appeal_window_days",
        "decision_explanation_attached",
    )
    breaches: List[str] = []
    for field in required_fields:
        if field not in notice_payload or notice_payload[field] in (None, "", False):
            breaches.append(f"Missing or disabled review-rights requirement: {field}")

    window = notice_payload.get("appeal_window_days", 0)
    if isinstance(window, (int, float)) and window < 14:
        breaches.append(f"Appeal window {window} days is shorter than 14-day minimum.")

    return {
        "passed": len(breaches) == 0,
        "breaches": breaches,
    }
