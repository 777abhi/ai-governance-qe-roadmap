"""Day 7: Unified Governance CI/CD Release Gate & Regulatory Evidence Pack Generator."""

import os
from pathlib import Path
import subprocess
import sys
from typing import Dict

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from govlab.evidence import (  # noqa: E402
    build_evidence_pack,
    render_markdown_dossier,
    serialize_evidence_pack,
)
from govlab.model_risk import LineageManifest  # noqa: E402

DAYS = [
    "day-1-statistical-thresholds",
    "day-2-fairness-bias",
    "day-3-consumer-outcomes",
    "day-4-explainability-uncertainty",
    "day-5-auditable-hitl",
    "day-6-model-risk-drift",
]


def run_governance_gate(release_id: str = "rel-2026.05.01") -> Dict[str, object]:
    """Execute Days 1-6 governance suites and build the unified evidence pack."""
    pillar_results: Dict[str, Dict[str, object]] = {}
    for day in DAYS:
        proc = subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", str(ROOT / day)],
            cwd=ROOT,
            env={**os.environ, "PYTHONPATH": str(ROOT)},
            capture_output=True,
            text=True,
        )
        stderr_lines = proc.stderr.strip().splitlines()
        tail = stderr_lines[-1] if stderr_lines else ""
        pillar_results[day] = {
            "passed": proc.returncode == 0,
            "summary": tail or ("OK" if proc.returncode == 0 else "FAILED"),
        }

    manifest = LineageManifest(
        model_id="regulated-decision-engine",
        model_version="2.4.1",
        prompt_version="prompt-2026-04-12",
        dataset_version="golden-assurance-2026q2",
        approved_by="mrm-committee-chair",
        risk_tier="TIER_1_HIGH",
    )
    return build_evidence_pack(
        release_id=release_id,
        lineage_digest=manifest.compute_digest(),
        pillar_results=pillar_results,
    )


if __name__ == "__main__":
    pack = run_governance_gate()
    (ROOT / "evidence-pack.json").write_text(serialize_evidence_pack(pack), encoding="utf-8")
    (ROOT / "evidence-pack.md").write_text(render_markdown_dossier(pack), encoding="utf-8")

    pillars = pack["pillars"]
    assert isinstance(pillars, dict)
    for name, res in pillars.items():
        status = "PASS" if res["passed"] else "FAIL"
        print(f"{status}  {name:<34}  {res['summary']}")

    ok = pack["verdict"] == "PASS"
    print(f"GOVERNANCE GATE: {'OPEN (PASS)' if ok else 'CLOSED (FAIL)'}")
    sys.exit(0 if ok else 1)
