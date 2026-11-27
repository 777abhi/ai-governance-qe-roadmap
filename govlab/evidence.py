"""Day 7: Unified Regulatory Evidence Pack Generator (JSON + Markdown Dossier)."""

import datetime as dt
import json
from typing import Dict, List


def build_evidence_pack(
    release_id: str,
    lineage_digest: str,
    pillar_results: Dict[str, Dict[str, object]],
    generated_at: str = "",
) -> Dict[str, object]:
    """Assemble a structured regulatory evidence pack across all governance pillars."""
    if not pillar_results:
        raise ValueError("pillar_results must not be empty.")

    timestamp = generated_at or dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    blocking_pillars: List[str] = [
        name for name, res in pillar_results.items() if not bool(res.get("passed", False))
    ]
    verdict = "PASS" if len(blocking_pillars) == 0 else "FAIL"

    return {
        "schema_version": "1.0.0",
        "release_id": release_id,
        "lineage_digest": lineage_digest,
        "generated_at": timestamp,
        "verdict": verdict,
        "blocking_pillars": blocking_pillars,
        "pillars": pillar_results,
    }


def render_markdown_dossier(pack: Dict[str, object]) -> str:
    """Render a human-readable Markdown regulatory assurance dossier."""
    lines: List[str] = [
        f"# Regulatory AI Governance Evidence Pack — `{pack['release_id']}`",
        "",
        f"- **Verdict**: `{pack['verdict']}`",
        f"- **Lineage Digest**: `{pack['lineage_digest']}`",
        f"- **Generated At**: `{pack['generated_at']}`",
        "",
        "## Governance Pillar Summary",
        "",
        "| Pillar | Status | Summary |",
        "|--------|--------|---------|",
    ]

    pillars = pack.get("pillars", {})
    if isinstance(pillars, dict):
        for name, res in pillars.items():
            passed = bool(res.get("passed", False)) if isinstance(res, dict) else False
            status = "PASS" if passed else "FAIL"
            summary = str(res.get("summary", "")) if isinstance(res, dict) else ""
            lines.append(f"| `{name}` | **{status}** | {summary} |")

    blocking = pack.get("blocking_pillars", [])
    if blocking:
        lines.extend(["", "## Blocking Governance Breaches", ""])
        for b in blocking:
            lines.append(f"- `{b}` failed required governance thresholds.")

    lines.append("")
    return "\n".join(lines)


def serialize_evidence_pack(pack: Dict[str, object]) -> str:
    """Serialize evidence pack to deterministic, indented JSON."""
    return json.dumps(pack, indent=2, sort_keys=True)
