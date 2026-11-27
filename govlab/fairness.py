"""Day 2: Algorithmic Fairness, Disparate Impact & Proxy-Variable Detection."""

from dataclasses import dataclass
import math
from typing import Dict, List, Sequence


@dataclass(frozen=True)
class CohortOutcome:
    """Outcome record tagged with a demographic cohort for fairness auditing."""

    case_id: str
    cohort: str
    expected: int  # 1 = qualified / positive ground truth, 0 = unqualified
    predicted: int  # 1 = approved / favorable decision, 0 = declined


def _group_by_cohort(records: Sequence[CohortOutcome]) -> Dict[str, List[CohortOutcome]]:
    grouped: Dict[str, List[CohortOutcome]] = {}
    for rec in records:
        grouped.setdefault(rec.cohort, []).append(rec)
    if len(grouped) < 2:
        raise ValueError("Fairness evaluation requires at least two demographic cohorts.")
    return grouped


def selection_rates(records: Sequence[CohortOutcome]) -> Dict[str, float]:
    """Return favorable prediction rate P(Y_hat = 1 | cohort) for each cohort."""
    grouped = _group_by_cohort(records)
    return {
        cohort: round(sum(r.predicted for r in items) / len(items), 6)
        for cohort, items in grouped.items()
    }


def demographic_parity_difference(records: Sequence[CohortOutcome]) -> float:
    """Compute max(selection_rate) - min(selection_rate) across cohorts."""
    rates = selection_rates(records).values()
    return round(max(rates) - min(rates), 6)


def disparate_impact_ratio(records: Sequence[CohortOutcome]) -> float:
    """Compute min(selection_rate) / max(selection_rate) (4/5ths or 0.80 rule)."""
    rates = list(selection_rates(records).values())
    max_rate = max(rates)
    if max_rate == 0.0:
        return 1.0
    return round(min(rates) / max_rate, 6)


def equalized_odds_gaps(records: Sequence[CohortOutcome]) -> Dict[str, object]:
    """Compute True Positive Rate (TPR) and False Positive Rate (FPR) gaps across cohorts."""
    grouped = _group_by_cohort(records)
    tprs: Dict[str, float] = {}
    fprs: Dict[str, float] = {}

    for cohort, items in grouped.items():
        positives = [r for r in items if r.expected == 1]
        negatives = [r for r in items if r.expected == 0]
        if not positives or not negatives:
            raise ValueError(f"Cohort '{cohort}' must contain both positive and negative ground-truth cases.")
        tprs[cohort] = round(sum(r.predicted for r in positives) / len(positives), 6)
        fprs[cohort] = round(sum(r.predicted for r in negatives) / len(negatives), 6)

    tpr_gap = round(max(tprs.values()) - min(tprs.values()), 6)
    fpr_gap = round(max(fprs.values()) - min(fprs.values()), 6)
    return {
        "tpr_by_cohort": tprs,
        "fpr_by_cohort": fprs,
        "tpr_gap": tpr_gap,
        "fpr_gap": fpr_gap,
        "max_gap": max(tpr_gap, fpr_gap),
    }


def pearson_correlation(xs: Sequence[float], ys: Sequence[float]) -> float:
    """Compute Pearson correlation coefficient r between two numeric series."""
    if len(xs) != len(ys) or len(xs) < 2:
        raise ValueError("Series must have equal length >= 2.")
    mean_x = sum(xs) / len(xs)
    mean_y = sum(ys) / len(ys)
    num = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys))
    den_x = math.sqrt(sum((x - mean_x) ** 2 for x in xs))
    den_y = math.sqrt(sum((y - mean_y) ** 2 for y in ys))
    if den_x == 0.0 or den_y == 0.0:
        return 0.0
    return round(num / (den_x * den_y), 6)


def detect_proxy_variables(
    features: Dict[str, Sequence[float]],
    protected_indicator: Sequence[float],
    threshold: float = 0.60,
) -> Dict[str, object]:
    """Flag non-protected features whose |r| with a protected attribute exceeds threshold."""
    correlations: Dict[str, float] = {}
    flagged: List[str] = []

    for name, values in features.items():
        r = pearson_correlation(values, protected_indicator)
        correlations[name] = r
        if abs(r) >= threshold:
            flagged.append(name)

    return {
        "passed": len(flagged) == 0,
        "threshold": threshold,
        "correlations": correlations,
        "flagged_proxies": sorted(flagged),
    }


def evaluate_fairness_suite(
    records: Sequence[CohortOutcome],
    max_dpd: float = 0.10,
    min_di: float = 0.80,
    max_eo_gap: float = 0.10,
) -> Dict[str, object]:
    """Run all fairness thresholds (DPD, 4/5ths DI, Equalized Odds) as a single gate."""
    dpd = demographic_parity_difference(records)
    di = disparate_impact_ratio(records)
    eo = equalized_odds_gaps(records)

    breaches: List[str] = []
    if dpd > max_dpd:
        breaches.append(f"Demographic Parity Difference {dpd:.4f} > {max_dpd:.4f}")
    if di < min_di:
        breaches.append(f"Disparate Impact Ratio {di:.4f} < {min_di:.4f} (4/5ths rule)")
    if float(eo["max_gap"]) > max_eo_gap:
        breaches.append(f"Equalized Odds gap {eo['max_gap']:.4f} > {max_eo_gap:.4f}")

    return {
        "passed": len(breaches) == 0,
        "dpd": dpd,
        "disparate_impact": di,
        "equalized_odds": eo,
        "breaches": breaches,
    }
