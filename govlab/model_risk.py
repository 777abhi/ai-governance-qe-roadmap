"""Day 6: Model Risk Management (MRM), Version Lineage & PSI Drift Detection."""

from dataclasses import asdict, dataclass
import hashlib
import json
import math
from typing import Dict, List, Sequence


@dataclass(frozen=True)
class LineageManifest:
    """Immutable version lineage binding model, prompt, dataset, and governance sign-off."""

    model_id: str
    model_version: str
    prompt_version: str
    dataset_version: str
    approved_by: str
    risk_tier: str  # "TIER_1_HIGH", "TIER_2_MEDIUM", "TIER_3_LOW"

    def compute_digest(self) -> str:
        payload = json.dumps(asdict(self), sort_keys=True).encode("utf-8")
        return hashlib.sha256(payload).hexdigest()


def validate_lineage_manifest(manifest: LineageManifest) -> Dict[str, object]:
    """Ensure all lineage fields are populated and follow governed versioning rules."""
    breaches: List[str] = []
    for field_name in ("model_id", "model_version", "prompt_version", "dataset_version", "approved_by"):
        val = getattr(manifest, field_name, "")
        if not isinstance(val, str) or not val.strip():
            breaches.append(f"Lineage field '{field_name}' must be non-empty.")

    if manifest.risk_tier not in ("TIER_1_HIGH", "TIER_2_MEDIUM", "TIER_3_LOW"):
        breaches.append(f"Invalid risk_tier '{manifest.risk_tier}'.")

    if manifest.model_version.lower() in ("latest", "dev", "unversioned"):
        breaches.append(f"Mutable model_version '{manifest.model_version}' is prohibited in regulated environments.")

    return {
        "passed": len(breaches) == 0,
        "digest": manifest.compute_digest(),
        "breaches": breaches,
    }


def population_stability_index(
    expected_buckets: Sequence[float],
    actual_buckets: Sequence[float],
    epsilon: float = 1e-6,
) -> float:
    """Compute Population Stability Index (PSI) between baseline and production distributions."""
    if len(expected_buckets) != len(actual_buckets) or len(expected_buckets) < 2:
        raise ValueError("Expected and actual distributions must have equal length >= 2.")

    sum_exp = sum(expected_buckets)
    sum_act = sum(actual_buckets)
    if sum_exp <= 0 or sum_act <= 0:
        raise ValueError("Distribution sums must be positive.")

    psi = 0.0
    for e_raw, a_raw in zip(expected_buckets, actual_buckets):
        e = max(e_raw / sum_exp, epsilon)
        a = max(a_raw / sum_act, epsilon)
        psi += (a - e) * math.log(a / e)
    return round(psi, 6)


def evaluate_drift_and_revalidation(
    expected_buckets: Sequence[float],
    actual_buckets: Sequence[float],
    baseline_accuracy: float,
    current_accuracy: float,
    psi_warning: float = 0.10,
    psi_critical: float = 0.25,
    max_accuracy_drop: float = 0.05,
) -> Dict[str, object]:
    """Classify PSI & accuracy drift and determine automated MRM revalidation triggers."""
    psi = population_stability_index(expected_buckets, actual_buckets)
    accuracy_drop = round(baseline_accuracy - current_accuracy, 6)

    triggers: List[str] = []
    if psi >= psi_critical:
        psi_status = "CRITICAL_SHIFT"
        triggers.append(f"PSI {psi:.4f} >= {psi_critical:.2f} (significant population shift)")
    elif psi >= psi_warning:
        psi_status = "MODERATE_SHIFT"
    else:
        psi_status = "STABLE"

    if accuracy_drop > max_accuracy_drop:
        triggers.append(
            f"Accuracy dropped by {accuracy_drop:.4f} (>{max_accuracy_drop:.2f} ceiling)"
        )

    return {
        "passed": len(triggers) == 0,
        "psi": psi,
        "psi_status": psi_status,
        "accuracy_drop": accuracy_drop,
        "revalidation_required": len(triggers) > 0,
        "triggers": triggers,
    }
