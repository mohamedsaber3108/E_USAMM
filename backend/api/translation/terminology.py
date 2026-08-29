"""
Terminology Engine — render-mode resolver for bilingual term rendering.

Decides per-term how to present Arabic technical vocabulary:
  - first mention in a course → bilingual_parenthetical  ("التعلّم الآلي (Machine Learning)")
  - repeat mention           → arabic_only               ("التعلّم الآلي")
  - curated english-only     → english_technical          ("Machine Learning")
  - transliterated loanwords → transliteration            ("ماشين ليرنينغ")

The resolver is called by the generation pipeline per-term occurrence.
"""

from __future__ import annotations

import logging
from typing import Optional

logger = logging.getLogger(__name__)


def resolve_term_rendering(
    term_en: str,
    *,
    is_first_mention: bool = True,
    course_id: Optional[int] = None,
) -> dict:
    """
    Resolve how a term should be rendered in Arabic content.

    Returns a dict:
        {
            "found": bool,
            "render_mode": str,          # one of the RENDER_MODE_CHOICES
            "rendered_ar": str,          # the actual string to insert
            "rendered_en": str,          # the English form (for prompt injection)
            "term_id": int | None,
            "abbreviation_ar": str,
        }

    If the term is not in the glossary, returns found=False with the
    raw English term so the caller can let the model handle it freely.
    """
    from api.translation.models import TranslationGlossary

    term_lower = term_en.strip().lower()

    try:
        entry = TranslationGlossary.objects.filter(
            term_en__iexact=term_lower
        ).select_related("domain").first()
    except Exception:
        logger.exception(
            "TranslationGlossary lookup failed for term=%r (course_id=%s); "
            "falling back to unresolved rendering.",
            term_en, course_id,
        )
        entry = None

    if entry is None:
        return {
            "found": False,
            "render_mode": "bilingual_parenthetical",
            "rendered_ar": term_en,
            "rendered_en": term_en,
            "term_id": None,
            "abbreviation_ar": "",
        }

    mode = _decide_render_mode(entry, is_first_mention)
    rendered = _render(entry, mode)

    return {
        "found": True,
        "render_mode": mode,
        "rendered_ar": rendered,
        "rendered_en": entry.term_en,
        "term_id": entry.pk,
        "abbreviation_ar": entry.abbreviation_ar or "",
    }


def _decide_render_mode(entry, is_first_mention: bool) -> str:
    """
    First-mention vs. repeat-mention vs. curated-exception logic.

    Priority order:
    1. If the entry's render_mode is english_technical or transliteration,
       respect that unconditionally (curated exception list).
    2. First mention of a domain-technical term → bilingual_parenthetical.
    3. Repeat mention → arabic_only.
    """
    stored = entry.render_mode

    if stored in ("english_technical", "transliteration"):
        return stored

    if is_first_mention:
        return "bilingual_parenthetical"

    return "arabic_only"


def _render(entry, mode: str) -> str:
    """Produce the actual Arabic string for the resolved mode."""
    ar = entry.term_ar
    en = entry.term_en

    if mode == "arabic_only":
        return ar

    if mode == "bilingual_parenthetical":
        return f"{ar} ({en})"

    if mode == "english_technical":
        return en

    if mode == "transliteration":
        # If we have alternates that serve as transliterations, use the first.
        alts = entry.term_alternates_ar
        if alts and isinstance(alts, list) and len(alts) > 0:
            return alts[0]
        return ar

    return ar


def resolve_terms_for_prompt(
    term_list: list[str],
    course_id: Optional[int] = None,
) -> list[dict]:
    """
    Bulk-resolve a list of English terms for injection into a generation prompt.

    Returns a list of resolved dicts (same shape as resolve_term_rendering).
    The first occurrence of each term is treated as first_mention=True;
    duplicates within the same list get first_mention=False.
    """
    seen: set[str] = set()
    results = []

    for term in term_list:
        key = term.strip().lower()
        is_first = key not in seen
        seen.add(key)
        results.append(
            resolve_term_rendering(term, is_first_mention=is_first, course_id=course_id)
        )

    return results
