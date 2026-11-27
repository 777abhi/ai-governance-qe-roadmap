"""Day 1: Statistical Thresholds, Wilson Confidence Intervals & Repeatability."""

from dataclasses import dataclass
import math
import statistics
from typing import Dict, List, Sequence, Tuple


@dataclass(frozen=True)
class DecisionRecord:
    """Single golden-dataset evaluation record for a binary decision model."""

    case_id: str
    expected: int  # 1 = approve / positive, 0 = decline / negative
    predicted: int


@dataclass(frozen=True)
class ConfusionMetrics:
    tp: int
    fp: int
    tn: int
    fn: int
    total: int
    accuracy: float
    precision: float
    recall: float
    fpr: float
    fnr: float
    f1: float


Z_SCORES: Dict[float, float] = {
    0.90: 1.6448536269514722,
    0.95: 1.959963984540054,
    0.99: 2.5758293035489004,
}


def evaluate_golden_dataset(records: Sequence[DecisionRecord]) -> ConfusionMetrics:
    """Compute confusion matrix and derived classification metrics."""
    if not records:
        raise ValueError("Golden dataset must contain at least one record.")

    tp = fp = tn = fn = 0
    for rec in records:
        if rec.expected not in (0, 1) or rec.predicted not in (0, 1):
            raise ValueError(f"Binary labels (0/1) required for case {rec.case_id}.")
        if rec.expected == 1 and rec.predicted == 1:
            tp += 1
        elif rec.expected == 0 and rec.predicted == 1:
            fp += 1
        elif rec.expected == 0 and rec.predicted == 0:
            tn += 1
        else:
            fn += 1

    total = len(records)
    accuracy = (tp + tn) / total
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    fpr = fp / (fp + tn) if (fp + tn) > 0 else 0.0
    fnr = fn / (fn + tp) if (fn + tp) > 0 else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0

    return ConfusionMetrics(
        tp=tp,
        fp=fp,
        tn=tn,
        fn=fn,
        total=total,
        accuracy=round(accuracy, 6),
        precision=round(precision, 6),
        recall=round(recall, 6),
        fpr=round(fpr, 6),
        fnr=round(fnr, 6),
        f1=round(f1, 6),
    )


def wilson_confidence_interval(
    successes: int, total: int, confidence: float = 0.95
) -> Tuple[float, float]:
    """Compute Wilson score binomial confidence interval (lower, upper)."""
    if total <= 0:
        raise ValueError("total must be positive.")
    if not (0 <= successes <= total):
        raise ValueError("successes must be between 0 and total.")
    if confidence not in Z_SCORES:
        raise ValueError(f"Unsupported confidence level {confidence}. Use one of {sorted(Z_SCORES)}.")

    z = Z_SCORES[confidence]
    p = successes / total
    z2 = z * z
    denom = 1.0 + z2 / total
    center = (p + z2 / (2.0 * total)) / denom
    margin = (z * math.sqrt((p * (1.0 - p) + z2 / (4.0 * total)) / total)) / denom
    return (round(max(0.0, center - margin), 6), round(min(1.0, center + margin), 6))


def evaluate_error_tradeoff(
    metrics: ConfusionMetrics,
    max_fpr: float,
    max_fnr: float,
    fp_cost: float = 10.0,
    fn_cost: float = 2.0,
) -> Dict[str, object]:
    """Check false-positive / false-negative policy ceilings and expected error cost."""
    breaches: List[str] = []
    if metrics.fpr > max_fpr:
        breaches.append(f"FPR {metrics.fpr:.4f} exceeds ceiling {max_fpr:.4f}")
    if metrics.fnr > max_fnr:
        breaches.append(f"FNR {metrics.fnr:.4f} exceeds ceiling {max_fnr:.4f}")

    expected_cost = round(metrics.fp * fp_cost + metrics.fn * fn_cost, 4)
    return {
        "passed": len(breaches) == 0,
        "fpr": metrics.fpr,
        "fnr": metrics.fnr,
        "expected_cost": expected_cost,
        "breaches": breaches,
    }


def check_repeatability_variance(
    run_scores: Sequence[float], max_stdev: float = 0.02, max_spread: float = 0.05
) -> Dict[str, object]:
    """Verify multi-run evaluation repeatability stays within variance bounds."""
    if len(run_scores) < 2:
        raise ValueError("At least two evaluation runs are required to measure repeatability.")

    mean_val = statistics.mean(run_scores)
    stdev_val = statistics.pstdev(run_scores)
    spread_val = max(run_scores) - min(run_scores)

    breaches: List[str] = []
    if stdev_val > max_stdev:
        breaches.append(f"Population stdev {stdev_val:.4f} exceeds {max_stdev:.4f}")
    if spread_val > max_spread:
        breaches.append(f"Max-min spread {spread_val:.4f} exceeds {max_spread:.4f}")

    return {
        "passed": len(breaches) == 0,
        "runs": len(run_scores),
        "mean": round(mean_val, 6),
        "stdev": round(stdev_val, 6),
        "spread": round(spread_val, 6),
        "breaches": breaches,
    }
