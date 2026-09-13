"""
Arabic Quality Gate (Phase 2.4) — EXTEND audit_arabic_quality.py into
an automatic pipeline stage.

Extends the existing script's heuristics (length thresholds,
machine-translation-indicator blocklist) into an automatic validation
service. Adds:
  - Terminology consistency check against Phase 1.1's glossary
  - G-Eval-pattern LLM-judge fluency score (explicit rubric + chain-of-thought
    before scoring, per CONTENT_KNOWLEDGE_RESEARCH_ROUND2.md §8)

LEGAL NOTE: This module does NOT use CAMeL Tools or any GPL-2.0
component. All morphology/grammar checks are heuristic or LLM-based.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Optional

logger = logging.getLogger(__name__)

# Machine-translation indicator patterns
# NOTE: these must be clearly anomalous patterns, not legitimate Arabic phrases.
# "يمكنك أن" ("you can") was removed — it is standard MSA and causes false positives.
MT_INDICATORS = [
    "تيم",    # English "team" transliterated — strong MT signal
    "تيمز",   # "teams" transliterated
]

# Scaffolding/placeholder patterns that indicate unfinished content
SCAFFOLDING_PATTERNS = [
    "محتوى تعليمي إضافي",
    "Additional educational content",
    "Lorem",
    "[TODO]",
    "[PLACEHOLDER]",
    "content here",
    "وصف الدورة",
    "عنوان البطاقة",
]

# Minimum thresholds
MIN_ARABIC_TITLE_LENGTH = 8
MIN_ARABIC_DESCRIPTION_LENGTH = 50
MIN_ARABIC_CARD_CONTENT_LENGTH = 30


@dataclass
class ArabicQualityIssue:
    category: str  # "scaffolding", "mt_indicator", "length", "terminology", "fluency"
    severity: str  # "block", "warning"
    location: str  # e.g. "title_ar", "card_5.content_ar"
    detail: str


@dataclass
class ArabicQualityResult:
    passed: bool = True
    score: float = 0.0  # 0-100
    issues: list[ArabicQualityIssue] = field(default_factory=list)
    terminology_consistency: float = 0.0  # 0-1
    fluency_score: Optional[float] = None  # 0-100, from G-Eval if run
    summary: str = ""

    def __post_init__(self):
        blocking = [i for i in self.issues if i.severity == "block"]
        self.passed = len(blocking) == 0


def validate_arabic_quality(course, *, run_llm_judge: bool = False) -> ArabicQualityResult:
    """
    Run the Arabic quality gate on a course.

    This is an automatic pipeline stage that checks:
    1. Scaffolding/placeholder detection (blocking)
    2. Machine-translation indicator detection (warning)
    3. Length thresholds (blocking if too short)
    4. Terminology consistency against glossary (warning)
    5. G-Eval LLM fluency score (optional, non-blocking)

    Args:
        course: Course model instance
        run_llm_judge: If True, runs the G-Eval LLM fluency check (costs tokens)

    Returns:
        ArabicQualityResult with pass/fail, score, and detailed issues
    """
    issues = []

    # 1. Course-level checks
    issues.extend(_check_course_fields(course))

    # 2. Card-level checks
    issues.extend(_check_cards(course))

    # 3. Terminology consistency
    term_score = _check_terminology_consistency(course)

    # 4. Optional LLM fluency judge
    fluency = None
    if run_llm_judge:
        fluency = _run_geval_fluency(course)

    # Calculate composite score
    blocking = [i for i in issues if i.severity == "block"]
    warnings = [i for i in issues if i.severity == "warning"]

    base_score = 100.0
    base_score -= len(blocking) * 25
    base_score -= len(warnings) * 5
    base_score = max(0, base_score)

    # Weight in terminology and fluency
    if term_score is not None:
        base_score = base_score * 0.7 + (term_score * 100) * 0.3

    result = ArabicQualityResult(
        issues=issues,
        score=round(base_score, 1),
        terminology_consistency=term_score or 0.0,
        fluency_score=fluency,
    )
    result.passed = len(blocking) == 0
    result.summary = (
        f"Score: {result.score}/100 | "
        f"{len(blocking)} blockers, {len(warnings)} warnings | "
        f"Terminology: {term_score * 100:.0f}%"
        if term_score is not None
        else f"Score: {result.score}/100 | {len(blocking)} blockers, {len(warnings)} warnings"
    )

    return result


def _check_course_fields(course) -> list[ArabicQualityIssue]:
    """Check course-level Arabic fields for quality issues."""
    issues = []

    title_ar = getattr(course, "title_ar", "") or ""
    desc_ar = getattr(course, "description_ar", "") or ""

    # Title checks
    if title_ar:
        if len(title_ar) < MIN_ARABIC_TITLE_LENGTH:
            issues.append(ArabicQualityIssue(
                category="length",
                severity="block",
                location="title_ar",
                detail=f"Arabic title too short ({len(title_ar)} chars, min {MIN_ARABIC_TITLE_LENGTH})",
            ))
        for pattern in SCAFFOLDING_PATTERNS:
            if pattern in title_ar:
                issues.append(ArabicQualityIssue(
                    category="scaffolding",
                    severity="block",
                    location="title_ar",
                    detail=f"Scaffolding pattern detected: '{pattern}'",
                ))
                break

    # Description checks
    if desc_ar:
        if len(desc_ar) < MIN_ARABIC_DESCRIPTION_LENGTH:
            issues.append(ArabicQualityIssue(
                category="length",
                severity="warning",
                location="description_ar",
                detail=f"Arabic description short ({len(desc_ar)} chars, min {MIN_ARABIC_DESCRIPTION_LENGTH})",
            ))
        for pattern in SCAFFOLDING_PATTERNS:
            if pattern in desc_ar:
                issues.append(ArabicQualityIssue(
                    category="scaffolding",
                    severity="block",
                    location="description_ar",
                    detail=f"Scaffolding pattern detected: '{pattern}'",
                ))
                break
        for indicator in MT_INDICATORS:
            if indicator in desc_ar:
                issues.append(ArabicQualityIssue(
                    category="mt_indicator",
                    severity="warning",
                    location="description_ar",
                    detail=f"Machine-translation indicator detected: '{indicator}'",
                ))

    return issues


def _check_cards(course) -> list[ArabicQualityIssue]:
    """Check card-level Arabic content."""
    issues = []

    cards = course.cards.filter(is_active=True)
    for card in cards[:20]:  # Sample first 20 cards
        content_ar = getattr(card, "content_ar", "") or ""
        if not content_ar:
            continue

        if len(content_ar) < MIN_ARABIC_CARD_CONTENT_LENGTH:
            issues.append(ArabicQualityIssue(
                category="length",
                severity="warning",
                location=f"card_{card.pk}.content_ar",
                detail=f"Card content too short ({len(content_ar)} chars)",
            ))

        for pattern in SCAFFOLDING_PATTERNS:
            if pattern in content_ar:
                issues.append(ArabicQualityIssue(
                    category="scaffolding",
                    severity="block",
                    location=f"card_{card.pk}.content_ar",
                    detail=f"Scaffolding pattern: '{pattern}'",
                ))
                break

    return issues


def _check_terminology_consistency(course) -> Optional[float]:
    """
    Check if resolved terminology terms are consistently used in Arabic content.
    Returns a consistency score (0.0 to 1.0) or None if no terms to check.
    """
    try:
        from api.translation.models import TranslationGlossary

        cards = course.cards.filter(is_active=True)
        all_en_content = " ".join(
            (getattr(card, "content", "") or "") for card in cards
        )
        all_ar_content = " ".join(
            (getattr(card, "content_ar", "") or "") for card in cards
        )

        if not all_ar_content.strip() or not all_en_content.strip():
            return None

        domain = getattr(course, "domain", None)
        terms = TranslationGlossary.objects.exclude(term_ar="")
        if domain:
            terms = terms.filter(domain=domain)
        terms = list(terms[:30])

        if not terms:
            return None

        relevant_terms = [
            t for t in terms
            if t.term_en and t.term_en.lower() in all_en_content.lower()
        ]

        if not relevant_terms:
            return None

        consistent_count = 0
        for term in relevant_terms:
            if term.term_ar in all_ar_content:
                consistent_count += 1

        return consistent_count / len(relevant_terms)

    except Exception as e:
        logger.debug(f"Terminology consistency check skipped: {e}")
        return None


def _run_geval_fluency(course) -> Optional[float]:
    """
    Run a G-Eval-pattern LLM judge for Arabic fluency scoring.

    Uses explicit rubric + chain-of-thought before scoring, per
    CONTENT_KNOWLEDGE_RESEARCH_ROUND2.md §8. Never a bare "rate 1-5" prompt.

    Returns a score 0-100, or None if the LLM call fails.
    """
    try:
        from services.ai_service import get_ai_service, TaskType

        # Sample Arabic content for evaluation
        desc_ar = getattr(course, "description_ar", "") or ""
        cards = course.cards.filter(is_active=True)[:3]
        card_samples = "\n---\n".join(
            (getattr(c, "content_ar", "") or "")[:300] for c in cards
        )

        if not desc_ar and not card_samples.strip():
            return None

        system_prompt = """You are an expert Arabic language assessor specializing in educational content quality.
You will evaluate Arabic text for fluency, naturalness, and educational appropriateness.

EVALUATION RUBRIC (score each dimension 0-25, total 0-100):

1. GRAMMATICAL CORRECTNESS (0-25):
   - 25: Perfect MSA grammar, correct إعراب, proper verb conjugations
   - 20: Minor grammatical slips that don't impede comprehension
   - 10: Frequent errors suggesting machine translation
   - 0: Incomprehensible or clearly auto-generated filler

2. NATURAL FLOW (0-25):
   - 25: Reads as if written by a native Arabic educational author
   - 20: Mostly natural with occasional awkward phrasing
   - 10: Reads like translated-from-English structure
   - 0: Disjointed, no natural Arabic sentence flow

3. EDUCATIONAL CLARITY (0-25):
   - 25: Concepts explained clearly and progressively for Arabic readers
   - 20: Clear but occasionally assumes English-style exposition
   - 10: Technically correct but pedagogically unclear
   - 0: Confusing or misleading

4. TERMINOLOGY HANDLING (0-25):
   - 25: Technical terms correctly handled (Arabic when natural, English when standard)
   - 20: Mostly correct, minor inconsistencies
   - 10: Awkward forced translations of terms that should stay English, or vice versa
   - 0: Completely inconsistent or wrong terminology choices

IMPORTANT: Think step-by-step. First analyze each dimension with specific evidence from the text, THEN provide your final scores. Output your final answer as:
SCORES: grammar=X, flow=Y, clarity=Z, terminology=W, TOTAL=T"""

        prompt = f"""Evaluate the following Arabic educational content:

COURSE DESCRIPTION:
{desc_ar[:500]}

CARD CONTENT SAMPLES:
{card_samples[:1000]}

Analyze each rubric dimension with specific evidence, then provide scores."""

        ai_service = get_ai_service()
        response = ai_service._call_api(
            prompt=prompt,
            task_type=TaskType.EVALUATION,
            max_tokens=1000,
            temperature=0.2,
            system_prompt=system_prompt,
        )

        if not response:
            return None

        # Parse TOTAL score from response
        import re
        total_match = re.search(r"TOTAL\s*=\s*(\d+)", response)
        if total_match:
            return min(100.0, float(total_match.group(1)))

        # Fallback: try to find any number after "total"
        total_match = re.search(r"total.*?(\d+)", response.lower())
        if total_match:
            return min(100.0, float(total_match.group(1)))

        return None

    except Exception as e:
        logger.warning(f"G-Eval fluency scoring failed: {e}")
        return None


# ---------------------------------------------------------------------------
# Simulation adapter — checks SimulationTemplate-shaped dicts
# (phases instead of cards, different field structure)
# ---------------------------------------------------------------------------

MIN_ARABIC_PHASE_TITLE_LENGTH = 6


def validate_arabic_quality_simulation(
    simulation_data: dict, *, run_llm_judge: bool = False
) -> ArabicQualityResult:
    """
    Arabic quality gate for simulation template dicts (pre-DB).

    Checks title_ar, description_ar, and phase-level Arabic content
    using the same scaffolding/MT/length heuristics as the course gate.
    """
    issues: list[ArabicQualityIssue] = []

    # Template-level fields
    title_ar = simulation_data.get("title_ar", "") or ""
    desc_ar = simulation_data.get("description_ar", "") or ""

    if title_ar:
        if len(title_ar) < MIN_ARABIC_TITLE_LENGTH:
            issues.append(ArabicQualityIssue(
                category="length", severity="block", location="title_ar",
                detail=f"Arabic title too short ({len(title_ar)} chars, min {MIN_ARABIC_TITLE_LENGTH})",
            ))
        for pattern in SCAFFOLDING_PATTERNS:
            if pattern in title_ar:
                issues.append(ArabicQualityIssue(
                    category="scaffolding", severity="block", location="title_ar",
                    detail=f"Scaffolding pattern detected: '{pattern}'",
                ))
                break

    if desc_ar:
        if len(desc_ar) < MIN_ARABIC_DESCRIPTION_LENGTH:
            issues.append(ArabicQualityIssue(
                category="length", severity="warning", location="description_ar",
                detail=f"Arabic description short ({len(desc_ar)} chars, min {MIN_ARABIC_DESCRIPTION_LENGTH})",
            ))
        for pattern in SCAFFOLDING_PATTERNS:
            if pattern in desc_ar:
                issues.append(ArabicQualityIssue(
                    category="scaffolding", severity="block", location="description_ar",
                    detail=f"Scaffolding pattern detected: '{pattern}'",
                ))
                break
        for indicator in MT_INDICATORS:
            if indicator in desc_ar:
                issues.append(ArabicQualityIssue(
                    category="mt_indicator", severity="warning", location="description_ar",
                    detail=f"Machine-translation indicator detected: '{indicator}'",
                ))

    # Phase-level Arabic content (analogous to card checks)
    for i, phase in enumerate(simulation_data.get("phases", [])[:20]):
        phase_title_ar = phase.get("title_ar", "") or ""
        narrative_ar = phase.get("static_narrative_ar", "") or ""

        if phase_title_ar:
            if len(phase_title_ar) < MIN_ARABIC_PHASE_TITLE_LENGTH:
                issues.append(ArabicQualityIssue(
                    category="length", severity="warning",
                    location=f"phase_{i}.title_ar",
                    detail=f"Phase title too short ({len(phase_title_ar)} chars)",
                ))
            for pattern in SCAFFOLDING_PATTERNS:
                if pattern in phase_title_ar:
                    issues.append(ArabicQualityIssue(
                        category="scaffolding", severity="block",
                        location=f"phase_{i}.title_ar",
                        detail=f"Scaffolding pattern: '{pattern}'",
                    ))
                    break

        if narrative_ar:
            for pattern in SCAFFOLDING_PATTERNS:
                if pattern in narrative_ar:
                    issues.append(ArabicQualityIssue(
                        category="scaffolding", severity="block",
                        location=f"phase_{i}.static_narrative_ar",
                        detail=f"Scaffolding pattern: '{pattern}'",
                    ))
                    break
            for indicator in MT_INDICATORS:
                if indicator in narrative_ar:
                    issues.append(ArabicQualityIssue(
                        category="mt_indicator", severity="warning",
                        location=f"phase_{i}.static_narrative_ar",
                        detail=f"MT indicator: '{indicator}'",
                    ))

    # Score calculation (same formula as course gate)
    blocking = [i for i in issues if i.severity == "block"]
    warnings = [i for i in issues if i.severity == "warning"]

    base_score = 100.0
    base_score -= len(blocking) * 25
    base_score -= len(warnings) * 5
    base_score = max(0, base_score)

    result = ArabicQualityResult(
        issues=issues,
        score=round(base_score, 1),
        terminology_consistency=0.0,
        fluency_score=None,
    )
    result.passed = len(blocking) == 0
    result.summary = (
        f"Score: {result.score}/100 | "
        f"{len(blocking)} blockers, {len(warnings)} warnings"
    )
    return result


def quality_result_to_dict(result: ArabicQualityResult) -> dict:
    """Serialize for JSON storage."""
    return {
        "passed": result.passed,
        "score": result.score,
        "terminology_consistency": result.terminology_consistency,
        "fluency_score": result.fluency_score,
        "summary": result.summary,
        "issues": [
            {
                "category": i.category,
                "severity": i.severity,
                "location": i.location,
                "detail": i.detail,
            }
            for i in result.issues
        ],
    }
