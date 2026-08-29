"""
EN↔AR Parity Checker (Phase 2.6) — BUILD NEW.

Compares learning_outcomes count, card count/type distribution, and
Terminology Engine term coverage between the English and Arabic versions
of the same course. Flags drift for human review — does NOT auto-block,
since native composition may legitimately diverge in structure.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class ParityDrift:
    dimension: str
    severity: str  # "info", "warning", "flag"
    en_value: str
    ar_value: str
    explanation: str


@dataclass
class ParityReport:
    course_id: int
    drifts: list[ParityDrift] = field(default_factory=list)
    passed: bool = True
    summary: str = ""

    def __post_init__(self):
        self.passed = not any(d.severity == "flag" for d in self.drifts)
        if self.drifts:
            flags = sum(1 for d in self.drifts if d.severity == "flag")
            warnings = sum(1 for d in self.drifts if d.severity == "warning")
            self.summary = f"{flags} flags, {warnings} warnings across {len(self.drifts)} drift(s)"
        else:
            self.summary = "Full parity — no drift detected"


def check_parity(course) -> ParityReport:
    """
    Run parity checks between English and Arabic content for a course.

    Returns a ParityReport with flagged drifts. Does NOT block — the caller
    decides whether to surface the report for human review.
    """
    drifts = []

    drifts.extend(_check_learning_outcomes(course))
    drifts.extend(_check_card_coverage(course))
    drifts.extend(_check_card_type_distribution(course))
    drifts.extend(_check_terminology_coverage(course))

    report = ParityReport(course_id=course.pk, drifts=drifts)
    return report


def _check_learning_outcomes(course) -> list[ParityDrift]:
    """Compare learning outcomes count between EN and AR."""
    drifts = []

    outcomes_en = course.learning_outcomes or course.what_you_learn or []
    outcomes_ar = getattr(course, "what_you_learn_ar", None) or getattr(course, "learning_outcomes_ar", None) or []

    en_count = len(outcomes_en)
    ar_count = len(outcomes_ar)

    if en_count == 0 and ar_count == 0:
        return []

    if en_count != ar_count:
        severity = "flag" if abs(en_count - ar_count) > 1 else "warning"
        drifts.append(ParityDrift(
            dimension="learning_outcomes_count",
            severity=severity,
            en_value=str(en_count),
            ar_value=str(ar_count),
            explanation=(
                f"EN has {en_count} learning outcomes, AR has {ar_count}. "
                f"Difference of {abs(en_count - ar_count)} — "
                f"{'may indicate missing content' if ar_count < en_count else 'AR has extra objectives not in EN'}"
            ),
        ))

    return drifts


def _check_card_coverage(course) -> list[ParityDrift]:
    """Check that Arabic content exists for all cards."""
    drifts = []

    cards = course.cards.filter(is_active=True)
    total = cards.count()

    if total == 0:
        return []

    cards_missing_ar_title = 0
    cards_missing_ar_content = 0

    for card in cards:
        if not getattr(card, "title_ar", None):
            cards_missing_ar_title += 1
        if not getattr(card, "content_ar", None):
            cards_missing_ar_content += 1

    if cards_missing_ar_content > 0:
        pct = (cards_missing_ar_content / total) * 100
        severity = "flag" if pct > 20 else "warning" if pct > 5 else "info"
        drifts.append(ParityDrift(
            dimension="card_arabic_coverage",
            severity=severity,
            en_value=f"{total} cards",
            ar_value=f"{total - cards_missing_ar_content} with AR content",
            explanation=f"{cards_missing_ar_content}/{total} cards ({pct:.0f}%) missing Arabic content",
        ))

    return drifts


def _check_card_type_distribution(course) -> list[ParityDrift]:
    """
    Verify card type distribution is consistent.
    Since cards are the same objects for both languages, this checks that
    no card type is disproportionately missing Arabic content.
    """
    drifts = []

    cards = course.cards.filter(is_active=True)
    total = cards.count()
    if total == 0:
        return []

    type_stats = {}
    for card in cards:
        ct = card.card_type or "unknown"
        if ct not in type_stats:
            type_stats[ct] = {"total": 0, "has_ar": 0}
        type_stats[ct]["total"] += 1
        if getattr(card, "content_ar", None):
            type_stats[ct]["has_ar"] += 1

    for card_type, stats in type_stats.items():
        if stats["total"] > 0 and stats["has_ar"] < stats["total"]:
            missing = stats["total"] - stats["has_ar"]
            pct_missing = (missing / stats["total"]) * 100
            if pct_missing > 30:
                drifts.append(ParityDrift(
                    dimension=f"card_type_{card_type}_coverage",
                    severity="warning",
                    en_value=f"{stats['total']} {card_type} cards",
                    ar_value=f"{stats['has_ar']} have AR",
                    explanation=f"{card_type} cards: {missing}/{stats['total']} ({pct_missing:.0f}%) missing Arabic",
                ))

    return drifts


def _check_terminology_coverage(course) -> list[ParityDrift]:
    """
    Check whether resolved terminology terms appear in Arabic content.
    Only checks if terminology resolution data is available.
    """
    drifts = []

    try:
        from api.translation.models import TranslationGlossary

        cards = course.cards.filter(is_active=True)
        all_ar_content = " ".join(
            getattr(card, "content_ar", "") or "" for card in cards
        )
        if not all_ar_content.strip():
            return []

        domain = getattr(course, "domain", None)
        glossary_terms = TranslationGlossary.objects.all()
        if domain:
            glossary_terms = glossary_terms.filter(domain=domain)

        glossary_terms = glossary_terms[:50]

        missing_terms = []
        for term in glossary_terms:
            if term.term_ar and term.term_ar in all_ar_content:
                continue
            if term.term_en and term.term_en.lower() in (getattr(course, "description", "") or "").lower():
                if term.term_ar and term.term_ar not in all_ar_content:
                    missing_terms.append(term.term_en)

        if missing_terms and len(missing_terms) > 2:
            drifts.append(ParityDrift(
                dimension="terminology_coverage",
                severity="warning",
                en_value=f"{len(missing_terms)} terms used in EN",
                ar_value="missing from AR content",
                explanation=(
                    f"Terms from glossary found in EN but missing from AR: "
                    f"{', '.join(missing_terms[:5])}"
                    f"{'...' if len(missing_terms) > 5 else ''}"
                ),
            ))

    except Exception as e:
        logger.debug(f"Terminology coverage check skipped: {e}")

    return drifts


def parity_report_to_dict(report: ParityReport) -> dict:
    """Serialize a parity report for JSON storage."""
    return {
        "course_id": report.course_id,
        "passed": report.passed,
        "summary": report.summary,
        "drifts": [
            {
                "dimension": d.dimension,
                "severity": d.severity,
                "en_value": d.en_value,
                "ar_value": d.ar_value,
                "explanation": d.explanation,
            }
            for d in report.drifts
        ],
    }
