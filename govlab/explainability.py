"""Day 4: Explainability Reason-Codes, Confidence Calibration (ECE) & Abstention."""

from dataclasses import dataclass
from typing import Dict, List, Sequence, Set


APPROVED_REASON_TAXONOMY: Dict[str, str] = {
    "RC_DTI_HIGH": "Debt-to-income ratio exceeds policy limit.",
    "RC_CREDIT_HISTORY_SHORT": "Length of established credit history is below minimum threshold.",
    "RC_RECENT_DELINQUENCY": "Recent missed payment recorded within the last 12 months.",
    "RC_INCOME_UNVERIFIED": "Stated income could not be verified from supplied documents.",
    "RC_UTILIZATION_HIGH": "Revolving credit utilization exceeds policy threshold.",
    "RC_CLAIM_OUT_OF_COVERAGE": "Reported loss falls outside policy coverage terms.",
}

FORBIDDEN_LEAK_TERMS: Set[str] = {
    "gender",
    "race",
    "ethnicity",
    "religion",
    "postal_proxy",
    "age_bucket",
    "marital_status",
}


@dataclass(frozen=True)
class CalibratedPrediction:
    """Single probabilistic prediction with ground truth outcome."""

    case_id: str
    confidence: float  # probability in [0.0, 1.0]
    correct: int  # 1 if prediction matched ground truth, else 0


def validate_adverse_explanation(
    decision: str,
    reason_codes: Sequence[str],
    explanation_text: str,
    min_reasons: int = 1,
    max_reasons: int = 4,
) -> Dict[str, object]:
    """Validate that every adverse decision has valid, non-leaking reason codes."""
    breaches: List[str] = []
    if decision not in ("APPROVE", "DECLINE", "REFER"):
        breaches.append(f"Unsupported decision value: {decision}")

    if decision == "DECLINE":
        if len(reason_codes) < min_reasons:
            breaches.append(f"Adverse decision requires at least {min_reasons} reason code(s).")
        if len(reason_codes) > max_reasons:
            breaches.append(f"Too many reason codes ({len(reason_codes)} > {max_reasons}).")
        unknown = [c for c in reason_codes if c not in APPROVED_REASON_TAXONOMY]
        if unknown:
            breaches.append(f"Unrecognized reason codes: {', '.join(unknown)}")
        if not explanation_text or len(explanation_text.strip()) < 20:
            breaches.append("Customer-facing explanation text is missing or too short.")

    lower_text = (explanation_text or "").lower()
    leaked = [term for term in FORBIDDEN_LEAK_TERMS if term in lower_text]
    if leaked:
        breaches.append(f"Protected/internal attribute leaked in explanation: {', '.join(sorted(leaked))}")

    return {
        "passed": len(breaches) == 0,
        "decision": decision,
        "reason_codes": list(reason_codes),
        "breaches": breaches,
    }


def expected_calibration_error(
    predictions: Sequence[CalibratedPrediction], num_bins: int = 10
) -> Dict[str, object]:
    """Compute Expected Calibration Error (ECE) over equal-width confidence bins."""
    if not predictions:
        raise ValueError("At least one prediction is required to compute ECE.")
    if num_bins < 2:
        raise ValueError("num_bins must be >= 2.")

    n = len(predictions)
    bins: List[List[CalibratedPrediction]] = [[] for _ in range(num_bins)]
    for pred in predictions:
        if not (0.0 <= pred.confidence <= 1.0):
            raise ValueError(f"Confidence {pred.confidence} out of [0, 1] for {pred.case_id}.")
        idx = min(int(pred.confidence * num_bins), num_bins - 1)
        bins[idx].append(pred)

    ece = 0.0
    bin_summaries: List[Dict[str, float]] = []
    for i, bucket in enumerate(bins):
        if not bucket:
            continue
        avg_conf = sum(p.confidence for p in bucket) / len(bucket)
        avg_acc = sum(p.correct for p in bucket) / len(bucket)
        weight = len(bucket) / n
        gap = abs(avg_acc - avg_conf)
        ece += weight * gap
        bin_summaries.append(
            {
                "bin": i,
                "count": len(bucket),
                "avg_confidence": round(avg_conf, 4),
                "avg_accuracy": round(avg_acc, 4),
                "gap": round(gap, 4),
            }
        )

    return {
        "ece": round(ece, 6),
        "total_predictions": n,
        "non_empty_bins": len(bin_summaries),
        "bins": bin_summaries,
    }


def enforce_abstention_policy(
    raw_decision: str,
    confidence: float,
    min_confidence: float = 0.75,
) -> Dict[str, object]:
    """Abstain and escalate to human review whenever model confidence is below threshold."""
    if not (0.0 <= confidence <= 1.0):
        raise ValueError("Confidence must be within [0.0, 1.0].")

    if confidence < min_confidence:
        return {
            "final_decision": "ABSTAIN_ESCALATE",
            "abstained": True,
            "confidence": confidence,
            "threshold": min_confidence,
            "reason": f"Confidence {confidence:.2f} below auto-decision threshold {min_confidence:.2f}",
        }

    return {
        "final_decision": raw_decision,
        "abstained": False,
        "confidence": confidence,
        "threshold": min_confidence,
        "reason": "Confidence meets automated decisioning threshold.",
    }
