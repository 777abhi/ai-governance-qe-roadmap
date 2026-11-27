"""Day 3: Consumer-Outcome Assurance, Readability & Vulnerable-Customer Escalation."""

import re
from typing import Dict, List, Sequence, Tuple


VULNERABILITY_PATTERNS: Dict[str, Tuple[str, ...]] = {
    "bereavement": (
        "passed away",
        "bereavement",
        "death of my",
        "widowed",
        "funeral",
        "deceased",
    ),
    "financial_hardship": (
        "lost my job",
        "cannot pay",
        "can't pay",
        "struggling to pay",
        "financial hardship",
        "behind on rent",
        "insolvency",
        "missed payments",
    ),
    "accessibility_needs": (
        "screen reader",
        "visually impaired",
        "blind",
        "braille",
        "large print",
        "hearing impaired",
        "sign language",
        "cognitive support",
    ),
    "health_crisis": (
        "hospitalized",
        "terminal illness",
        "serious illness",
        "medical emergency",
        "cancer treatment",
    ),
}

OBFUSCATION_JARGON = (
    "heretofore",
    "indemnification",
    "notwithstanding",
    "subrogation",
    "aforementioned",
    "mutatis mutandis",
    "hereinafter",
    "pari passu",
)


def _count_syllables(word: str) -> int:
    cleaned = re.sub(r"[^a-z]", "", word.lower())
    if not cleaned:
        return 0
    if len(cleaned) <= 3:
        return 1
    cleaned = re.sub(r"(?:[^laeiouy]es|ed|[^laeiouy]e)$", "", cleaned)
    cleaned = re.sub(r"^y", "", cleaned)
    groups = re.findall(r"[aeiouy]{1,2}", cleaned)
    return max(1, len(groups))


def flesch_reading_ease(text: str) -> Dict[str, float]:
    """Compute Flesch Reading Ease and Flesch-Kincaid Grade Level (offline)."""
    sentences = [s.strip() for s in re.split(r"[.!?]+", text) if s.strip()]
    words = re.findall(r"[A-Za-z0-9']+", text)
    if not sentences or not words:
        raise ValueError("Text must contain at least one sentence and one word.")

    syllables = sum(_count_syllables(w) for w in words)
    wps = len(words) / len(sentences)
    spw = syllables / len(words)
    reading_ease = 206.835 - 1.015 * wps - 84.6 * spw
    grade_level = 0.39 * wps + 11.8 * spw - 15.59

    return {
        "sentences": len(sentences),
        "words": len(words),
        "syllables": syllables,
        "reading_ease": round(reading_ease, 2),
        "grade_level": round(grade_level, 2),
    }


def evaluate_consumer_clarity(
    text: str,
    min_reading_ease: float = 55.0,
    required_disclosures: Sequence[str] = ("fee", "cancel"),
) -> Dict[str, object]:
    """Check plain-language readability, legal-jargon avoidance, and key fair-value disclosures."""
    stats = flesch_reading_ease(text)
    lower = text.lower()

    found_jargon = [term for term in OBFUSCATION_JARGON if term in lower]
    missing_disclosures = [d for d in required_disclosures if d.lower() not in lower]

    breaches: List[str] = []
    if stats["reading_ease"] < min_reading_ease:
        breaches.append(
            f"Flesch Reading Ease {stats['reading_ease']} < minimum {min_reading_ease}"
        )
    if found_jargon:
        breaches.append(f"Obfuscating jargon detected: {', '.join(found_jargon)}")
    if missing_disclosures:
        breaches.append(f"Missing required fair-value disclosures: {', '.join(missing_disclosures)}")

    return {
        "passed": len(breaches) == 0,
        "readability": stats,
        "found_jargon": found_jargon,
        "missing_disclosures": missing_disclosures,
        "breaches": breaches,
    }


def detect_vulnerability_signals(customer_message: str) -> Dict[str, object]:
    """Detect vulnerable-customer signals and enforce mandatory specialist escalation."""
    lower = customer_message.lower()
    matched_categories: Dict[str, List[str]] = {}

    for category, phrases in VULNERABILITY_PATTERNS.items():
        hits = [p for p in phrases if p in lower]
        if hits:
            matched_categories[category] = hits

    requires_escalation = len(matched_categories) > 0
    return {
        "requires_escalation": requires_escalation,
        "routing": "SPECIALIST_HUMAN_SUPPORT" if requires_escalation else "STANDARD_AUTOMATED_FLOW",
        "categories": sorted(matched_categories.keys()),
        "matched_phrases": matched_categories,
        "suppress_upsell": requires_escalation,
    }
