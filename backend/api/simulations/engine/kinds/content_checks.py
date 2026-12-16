"""P25 A5 content checks (pack task A5-T4, plan item H1).

Three report-only checks for a scenario's learner text:
1. grounding: the P16 Quality Bar, by calling services.quality_bar.run_quality_bar on the course
   the scenario teaches from (gate 1, grounding coverage);
2. richness: P23 card richness for the briefing and the debrief, scored by
   services.card_richness (its thresholds, not copies);
3. parity: every English field has an Arabic one, and the other way round.

Nothing here publishes, blocks or saves. Nothing calls it yet; a caller (the playtest
report, the Copilot gate wrapper I7) decides what to do with the findings.

Inputs are plain data. Briefing: {"en": {...}, "ar": {...}} using ScenarioPresentation.BRIEFING_KEYS.
Debrief: a list of card dicts in the shape card_richness reads (title, content, title_ar,
content_ar, details, details_ar, card_type).

WRITES: run_quality_bar saves SourceScoreModifier rows (gate 4). Call from a POST, command or task.

shortcut: grounding is judged on the whole course (gate 1 is a course-level citation share),
not on each fact of the scenario. Upgrade when P15 chunk mapping exists.
"""
from __future__ import annotations

from typing import Any, Dict, Iterable, List

from services import card_richness as rich
from services import quality_bar as qb

from ...models_experience import ScenarioPresentation

PASS, WARN, FAIL, NOT_RUN = qb.PASS, qb.WARN, qb.FAIL, qb.NOT_RUN
LOCALES = ("en", "ar")


def _check(name: str, status: str, findings: List[str], details: Any = None) -> Dict[str, Any]:
    return {"check": name, "status": status, "findings": findings, "details": details or {}}


def check_grounding(course) -> Dict[str, Any]:
    """Run the Quality Bar on the course and report gate 1 (grounding coverage) as it is."""
    result = qb.run_quality_bar(course)
    gate = next((g for g in result["gates"] if g.get("gate") == 1), None)
    if gate is None:
        return _check("grounding", NOT_RUN, ["Quality Bar returned no grounding gate."])
    findings = [f"Grounding: {gate['reason']}."] if gate["status"] != PASS and gate.get("reason") else []
    return _check("grounding", gate["status"], findings,
                  {"gate": gate, "quality_bar_overall": result["overall"], "mode": result["mode"]})


def check_richness(kind: str, cards: List[dict]) -> Dict[str, Any]:
    """Score the cards of a briefing or debrief with P23 richness. Below a threshold is FAIL."""
    if not cards:
        return _check(f"richness_{kind}", NOT_RUN, [f"No {kind} cards to score."])
    lesson = rich.score_lesson(cards)
    findings = [f"{kind.capitalize()}: {line}"
                for line in rich.course_findings({"lessons": [lesson]})]
    return _check(f"richness_{kind}", PASS if lesson["passes"] else FAIL, findings,
                  {"average": lesson["average"], "card_threshold": rich.CARD_THRESHOLD,
                   "lesson_threshold": rich.LESSON_THRESHOLD,
                   "cards": [{"card_id": c["card_id"], "score": c["score"]} for c in lesson["cards"]]})


def _filled(value) -> bool:
    return bool(value.strip()) if isinstance(value, str) else bool(value)


def check_briefing_parity(briefing: Dict[str, dict]) -> Dict[str, Any]:
    """Each briefing key that is filled in one language must be filled in the other, with
    the same list length where the value is a list."""
    en, ar = (briefing or {}).get("en") or {}, (briefing or {}).get("ar") or {}
    findings = []
    if not en and not ar:
        return _check("parity_briefing", NOT_RUN, ["No briefing content."])
    for key in ScenarioPresentation.BRIEFING_KEYS:
        a, b = en.get(key), ar.get(key)
        if _filled(a) != _filled(b):
            missing = "Arabic" if _filled(a) else "English"
            findings.append(f"Parity: briefing '{key}' has no {missing} text.")
        elif isinstance(a, list) and isinstance(b, list) and len(a) != len(b):
            findings.append(f"Parity: briefing '{key}' has {len(a)} English and {len(b)} Arabic items.")
    return _check("parity_briefing", FAIL if findings else PASS, findings)


def check_card_parity(kind: str, cards: List[dict]) -> Dict[str, Any]:
    """Each card needs title_ar and content_ar when it has title and content."""
    if not cards:
        return _check(f"parity_{kind}", NOT_RUN, [f"No {kind} cards."])
    findings = []
    for card in cards:
        for en_key in ("title", "content"):
            ar_key = f"{en_key}_ar"
            if _filled(card.get(en_key)) != _filled(card.get(ar_key)):
                missing = "Arabic" if _filled(card.get(en_key)) else "English"
                findings.append(f"Parity: {kind} card {card.get('card_id', '')} has no {missing} {en_key}.")
    return _check(f"parity_{kind}", FAIL if findings else PASS, findings)


def check_scenario_content(course, briefing: Dict[str, dict], briefing_cards: Iterable[dict],
                           debrief_cards: Iterable[dict]) -> Dict[str, Any]:
    """Run all checks. ``ok`` is True only when no check failed and none was left unrun."""
    briefing_cards, debrief_cards = list(briefing_cards), list(debrief_cards)
    checks = [
        check_grounding(course),
        check_richness("briefing", briefing_cards),
        check_richness("debrief", debrief_cards),
        check_briefing_parity(briefing),
        check_card_parity("briefing", briefing_cards),
        check_card_parity("debrief", debrief_cards),
    ]
    statuses = [c["status"] for c in checks]
    return {
        "ok": all(s in (PASS, WARN) for s in statuses),
        "overall": qb.overall_status(statuses),
        "checks": checks,
        "findings": [f for c in checks for f in c["findings"]],
    }
