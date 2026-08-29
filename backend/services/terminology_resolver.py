"""
Terminology Resolution Stage (Phase 2.2) — BUILD NEW.

Runs after curriculum planning (2.1) and before content generation.
For every domain-relevant concept in the curriculum plan, queries the
Terminology Engine (Phase 1.1) and resolves the correct bilingual
rendering. Injects the resolved terms into the generation prompt as a
controlled vocabulary the model MUST use — replacing the current approach
where the model freely invents its own Arabic terminology per call.
"""

from __future__ import annotations

import logging
from typing import Optional

logger = logging.getLogger(__name__)


def resolve_terms_for_plan(
    plan_dict: dict,
    *,
    course_id: Optional[int] = None,
) -> dict:
    """
    Given a curriculum plan dict (from curriculum_planner.plan_to_dict),
    extract all domain-relevant concepts, resolve their bilingual rendering
    via the Terminology Engine, and return a prompt-injectable vocabulary block.

    Returns:
        {
            "resolved_terms": [
                {
                    "term_en": str,
                    "rendered_ar": str,
                    "render_mode": str,
                    "found_in_glossary": bool,
                },
                ...
            ],
            "prompt_block": str,  # Ready to inject into the generation prompt
            "stats": {"total": int, "resolved": int, "unresolved": int},
        }
    """
    from api.translation.terminology import resolve_term_rendering

    concepts = _extract_concepts(plan_dict)

    resolved_terms = []
    seen = set()

    for concept in concepts:
        key = concept.strip().lower()
        if key in seen or not key:
            continue
        seen.add(key)

        result = resolve_term_rendering(
            concept,
            is_first_mention=True,
            course_id=course_id,
        )

        resolved_terms.append({
            "term_en": concept,
            "rendered_ar": result["rendered_ar"],
            "render_mode": result["render_mode"],
            "found_in_glossary": result["found"],
        })

    resolved_count = sum(1 for t in resolved_terms if t["found_in_glossary"])
    prompt_block = _build_prompt_block(resolved_terms)

    return {
        "resolved_terms": resolved_terms,
        "prompt_block": prompt_block,
        "stats": {
            "total": len(resolved_terms),
            "resolved": resolved_count,
            "unresolved": len(resolved_terms) - resolved_count,
        },
    }


def _extract_concepts(plan_dict: dict) -> list[str]:
    """Extract all unique concept names from a curriculum plan."""
    concepts = []

    for module in plan_dict.get("modules", []):
        concepts.extend(module.get("concepts", []))
        title = module.get("title_en", "")
        if title:
            # Extract the subject portion after "Module N: "
            parts = title.split(":", 1)
            if len(parts) > 1:
                concepts.append(parts[1].strip())

    concepts.append(plan_dict.get("topic", ""))

    return [c for c in concepts if c and len(c) > 1]


def _build_prompt_block(resolved_terms: list[dict]) -> str:
    """
    Build a controlled-vocabulary block for injection into the generation prompt.

    Terms found in the glossary get mandatory rendering instructions.
    Unresolved terms are listed so the model knows about them but has freedom.
    """
    if not resolved_terms:
        return ""

    lines = [
        "CONTROLLED BILINGUAL VOCABULARY — you MUST use these exact Arabic renderings "
        "for the following terms. Do NOT invent alternative translations.",
        "",
    ]

    glossary_terms = [t for t in resolved_terms if t["found_in_glossary"]]
    unresolved_terms = [t for t in resolved_terms if not t["found_in_glossary"]]

    if glossary_terms:
        lines.append("Mandatory terms (from verified glossary):")
        for t in glossary_terms:
            mode_hint = ""
            if t["render_mode"] == "english_technical":
                mode_hint = " [keep in English]"
            elif t["render_mode"] == "transliteration":
                mode_hint = " [use transliteration]"
            elif t["render_mode"] == "bilingual_parenthetical":
                mode_hint = " [first mention: Arabic (English)]"

            lines.append(f"  - {t['term_en']} → {t['rendered_ar']}{mode_hint}")

    if unresolved_terms:
        lines.append("")
        lines.append("Additional concepts (no glossary entry — use professional MSA):")
        for t in unresolved_terms:
            lines.append(f"  - {t['term_en']}")

    return "\n".join(lines)
