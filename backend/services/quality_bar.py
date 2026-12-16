"""P16 task 4: the Quality Bar as a registry of numbered gates (ADR-P16-001).

Each gate wraps a check that already exists and returns one of
``pass``, ``warn``, ``fail`` or ``not_run``. ``not_run`` means the gate could
not be measured (missing data or no measuring code yet). It never counts as
a pass and a gate never raises.

This module is read-only to the publish decision: nothing here is called by
``validate_for_publishing`` yet, so publishing behaves as before.

shortcut: gate 4 calls ``validate_source_authority``, which also saves
SourceScoreModifier rows (its existing behaviour). Upgrade when a pure
scoring call exists.
shortcut: gate 1 is the share of knowledge cards with a citation only. There
is no sentence-level mapping yet (needs P15 chunks).
"""

from __future__ import annotations

import logging
from typing import Any, Callable, Dict, List

from services.card_quality_rules import card_from_model, check_course_cards
from services.methodology_rules import check_retrieval_practice_cards

logger = logging.getLogger(__name__)

PASS, WARN, FAIL, NOT_RUN = "pass", "warn", "fail", "not_run"
MODE_WARN, MODE_ENFORCE = "warn", "enforce"

# Share of knowledge cards that need a citation (same 30 percent hint the
# evidence score already uses).
GROUNDING_MIN_SHARE = 0.3


def _gate(number: int, name: str, status: str, reason: str = "", details: Any = None) -> Dict[str, Any]:
    return {"gate": number, "name": name, "status": status, "reason": reason, "details": details or {}}


def _not_run(number: int, name: str, reason: str) -> Dict[str, Any]:
    return _gate(number, name, NOT_RUN, reason)


def _qa():
    from services.quality_assurance_service import get_quality_assurance_service

    return get_quality_assurance_service()


# --- Gates that can be measured today -------------------------------------

def gate_1_grounding(course) -> Dict[str, Any]:
    """Citation share only: knowledge cards that carry a citation."""
    name = "grounding_coverage"
    knowledge = course.cards.filter(is_active=True, card_type="knowledge").count()
    if knowledge == 0:
        return _not_run(1, name, "no active knowledge cards")
    evidence = _qa().calculate_evidence_score(course)
    cited = int(evidence.get("cards_with_citations", 0))
    share = round(min(cited / knowledge, 1.0), 3)
    details = {"knowledge_cards": knowledge, "cited_cards": cited, "share": share}
    if cited == 0:
        return _gate(1, name, FAIL, "no knowledge card has a citation", details)
    if share < GROUNDING_MIN_SHARE:
        return _gate(1, name, WARN, f"citation share {share} is below {GROUNDING_MIN_SHARE}", details)
    return _gate(1, name, PASS, "", details)


def gate_3_overlap(course) -> Dict[str, Any]:
    """P16 S3 T6: copied runs against the chunks the latest generation used (P15 T8 guard).

    Off unless QUALITY_GATE3_ENABLED. Reads the newest GenerationAudit for the
    course: ``kb_overlap_rejected`` fails at once; otherwise the saved card text
    is checked again against the stored chunk ids with ``find_overlaps``.
    No audit, no chunk ids, or chunks no longer readable: not_run, never pass.
    """
    from django.conf import settings
    from django.contrib.contenttypes.models import ContentType

    from api.knowledge.models import GenerationAudit, SourceChunk
    from services.kb_overlap import DEFAULT_MAX_WORDS, find_overlaps

    name = "originality_rights"
    if not getattr(settings, "QUALITY_GATE3_ENABLED", False):
        return _not_run(3, name, "gate 3 is switched off (QUALITY_GATE3_ENABLED)")
    if getattr(course, "pk", None) is None:
        return _not_run(3, name, "course is not saved")
    audit = (
        GenerationAudit.objects.filter(
            content_type=ContentType.objects.get_for_model(course), object_id=course.pk
        )
        .order_by("-created_at", "-id")
        .first()
    )
    meta = (audit.metadata if audit and isinstance(audit.metadata, dict) else {}) or {}
    ids = meta.get("kb_chunk_ids")
    if not meta.get("kb_grounding") or not isinstance(ids, list) or not ids:
        return _not_run(3, name, "latest generation was not grounded in KB chunks")
    if meta.get("kb_overlap_rejected"):
        return _gate(3, name, FAIL, "the overlap guard rejected the generated output",
                     {"chunk_ids": list(meta.get("kb_overlap_chunk_ids") or [])})
    clean_ids = [i for i in ids if isinstance(i, int) and not isinstance(i, bool)]
    chunks = list(SourceChunk.objects.active().filter(pk__in=clean_ids).values_list("pk", "text"))
    if not chunks:
        return _not_run(3, name, "the chunks used are gone or no longer readable")
    texts = []
    for card in course.cards.filter(is_active=True):
        texts.extend([card.title, card.content, card.details])
    limit = int(getattr(settings, "KB_OVERLAP_MAX_WORDS", DEFAULT_MAX_WORDS))
    copied = find_overlaps(texts, chunks, max_words=limit)
    details = {"chunks_checked": len(chunks), "max_words": limit}
    if copied:
        details["chunk_ids"] = copied
        return _gate(3, name, FAIL, f"text copies more than {limit} consecutive words from a chunk", details)
    return _gate(3, name, PASS, "", details)


def gate_4_source_tier_and_decay(course) -> Dict[str, Any]:
    """Source tier against the domain minimum, and recency decay on cited sources."""
    name = "source_tier_and_decay"
    result = _qa().validate_source_authority(course)
    if not result.get("sources_checked"):
        return _not_run(4, name, "no cited sources or no domain minimum tier")
    details = {
        "sources_checked": result["sources_checked"],
        "minimum_tier_required": result.get("minimum_tier_required"),
        "sources_blocked": result.get("sources_blocked", []),
    }
    if not result.get("passed", True):
        return _gate(4, name, FAIL, "a cited source is below the domain minimum tier", details)
    decayed = [
        s.get("title", "")
        for s in result.get("authority_scores", [])
        if any(m.get("type") == "recency_penalty" for m in s.get("modifiers", []))
    ]
    if decayed:
        details["decayed_sources"] = decayed
        return _gate(4, name, WARN, "a cited source carries a recency penalty", details)
    return _gate(4, name, PASS, "", details)


def gate_5_pedagogy(course) -> Dict[str, Any]:
    """P02 card rules (warn) and methodology rules for card lists (fail)."""
    name = "pedagogy"
    cards = list(course.cards.filter(is_active=True).order_by("order"))
    if not cards:
        return _not_run(5, name, "no active cards")
    rule_warnings = [w.as_dict() for w in check_course_cards(cards)]
    violations = check_retrieval_practice_cards([card_from_model(c) for c in cards])
    details = {
        "card_warnings": rule_warnings,
        "methodology_violations": [
            {"rule": v.rule, "location": v.location, "detail": v.detail} for v in violations
        ],
    }
    quota_failed = False
    from services import kb_asset_quota

    if kb_asset_quota.quota_enabled():
        quota = kb_asset_quota.course_quota(course)
        details["asset_quota"] = quota
        quota_failed = quota["status"] == FAIL
    if violations:
        return _gate(5, name, FAIL, "methodology rule broken", details)
    if quota_failed:
        return _gate(5, name, FAIL, "a concept has too few approved misconception assets", details)
    if rule_warnings:
        return _gate(5, name, WARN, "card quality rules raised warnings", details)
    return _gate(5, name, PASS, "", details)


def gate_7_arabic_parity(course) -> Dict[str, Any]:
    """Arabic quality gate and EN/AR parity checker."""
    name = "arabic_parity"
    if not (getattr(course, "title_ar", "") or getattr(course, "description_ar", "")):
        return _not_run(7, name, "no Arabic content yet")
    from services.arabic_quality_gate import validate_arabic_quality
    from services.parity_checker import check_parity

    arabic = validate_arabic_quality(course)
    parity = check_parity(course)
    blocking = [i for i in arabic.issues if i.severity == "block"]
    details = {
        "arabic_issues": len(arabic.issues),
        "arabic_blocking": len(blocking),
        "parity_drifts": len(parity.drifts),
    }
    if blocking:
        return _gate(7, name, FAIL, "Arabic quality gate has blocking issues", details)
    if arabic.issues or parity.drifts:
        return _gate(7, name, WARN, "Arabic issues or EN/AR drift found", details)
    return _gate(7, name, PASS, "", details)


def gate_9_human_review(course) -> Dict[str, Any]:
    """Approved GenerationAudit with a reviewer, newer than the last content change."""
    name = "human_review"
    qa = _qa()
    standard = qa._load_domain_standard(course)
    if not standard or not standard.get("require_peer_review"):
        return _not_run(9, name, "domain does not require peer review")
    state = qa._review_state(course)
    if state == "ok":
        return _gate(9, name, PASS, "", {"review_state": state})
    reason = "approval is older than the last content change" if state == "stale" else "no approved review"
    return _gate(9, name, FAIL, reason, {"review_state": state})


def gate_11_richness(course) -> Dict[str, Any]:
    """P23 A4: card richness (75 per card, 80 per lesson). Report only unless CARD_RICHNESS_BLOCKING."""
    from services import card_richness as rich

    name = "card_richness"
    result = rich.score_course(course)
    if not result["cards_total"]:
        return _not_run(11, name, "no active cards")
    details = {
        "average": result["average"],
        "cards_total": result["cards_total"],
        "cards_below": result["cards_below"],
        "lessons_below": result["lessons_below"],
        "blocking": rich.blocking_enabled(),
    }
    if not result["cards_below"] and not result["lessons_below"]:
        return _gate(11, name, PASS, "", details)
    reason = (f"{result['cards_below']} card(s) below {rich.CARD_THRESHOLD}, "
              f"{result['lessons_below']} lesson(s) below {rich.LESSON_THRESHOLD}")
    return _gate(11, name, FAIL if rich.blocking_enabled() else WARN, reason, details)


def gate_12_doer_ratio(course) -> Dict[str, Any]:
    """P27-05: share of learner activity that is doing. WARN or PASS only, never FAIL.

    not_run when DOER_KPI_ENABLED is off or no learner activity exists yet.
    """
    from services import doer_kpi

    name = "doer_ratio"
    if not doer_kpi.enabled():
        return _not_run(12, name, "gate 12 is switched off (DOER_KPI_ENABLED)")
    if getattr(course, "pk", None) is None:
        return _not_run(12, name, "course is not saved")
    kpi = doer_kpi.course_kpi(course)
    if kpi["ratio"] is None:
        return _not_run(12, name, "no learner activity yet")
    details = {**kpi, "threshold": doer_kpi.threshold()}
    if kpi["low"]:
        return _gate(12, name, WARN, f"doing share {kpi['ratio']} is below {details['threshold']}", details)
    return _gate(12, name, PASS, "", details)


# --- Gates with no data source yet ----------------------------------------

_NOT_BUILT = {
    2: ("faithfulness", "no judge or faithfulness scorer exists"),
    6: ("assessment_quality", "no item data (difficulty, discrimination)"),
    8: ("accessibility", "no media accessibility check exists"),
    10: ("learner_outcomes", "no learner outcome data (P09)"),
}

_LIVE: Dict[int, Callable[[Any], Dict[str, Any]]] = {
    1: gate_1_grounding,
    3: gate_3_overlap,
    4: gate_4_source_tier_and_decay,
    5: gate_5_pedagogy,
    7: gate_7_arabic_parity,
    9: gate_9_human_review,
    11: gate_11_richness,
    12: gate_12_doer_ratio,
}

_LIVE_NAMES = {
    1: "grounding_coverage",
    3: "originality_rights",
    4: "source_tier_and_decay",
    5: "pedagogy",
    7: "arabic_parity",
    9: "human_review",
    11: "card_richness",
    12: "doer_ratio",
}

GATE_NUMBERS = tuple(range(1, 13))

# Fails at import if a gate is in both tables, in neither, or unknown.
assert not (set(_LIVE) & set(_NOT_BUILT)), "gate in both _LIVE and _NOT_BUILT"
assert set(GATE_NUMBERS) == set(_LIVE) | set(_NOT_BUILT), "GATE_NUMBERS differs from _LIVE + _NOT_BUILT"

# Gates that must run and pass in enforce mode. Built gates only: an unbuilt
# gate can never run. Gate 9 is left out because it is not_run when the
# domain does not ask for peer review, and fails by itself when it does.
REQUIRED_GATES = (1, 4, 5, 7)
VALID_STATUSES = (PASS, WARN, FAIL, NOT_RUN)


DECK_GRAMMAR_GATE = 13
DECK_GRAMMAR_NAME = "deck_grammar"


def deck_grammar_enabled() -> bool:
    """Off unless the setting DECK_GRAMMAR_ENABLED is true (name only; REG-1 owns the flag)."""
    from django.conf import settings

    return getattr(settings, "DECK_GRAMMAR_ENABLED", False) is True


def gate_deck_grammar(course) -> Dict[str, Any]:
    """P21 A2-T2: grammar of every deck of the course. Any error fails, any warning warns."""
    from services import deck_grammar

    number, name = DECK_GRAMMAR_GATE, DECK_GRAMMAR_NAME
    if getattr(course, "pk", None) is None:
        return _not_run(number, name, "course is not saved")
    decks = list(course.decks.all().order_by("id"))
    if not decks:
        return _not_run(number, name, "course has no decks")
    found = []
    for deck in decks:
        for issue in deck_grammar.check_deck_model(deck):
            found.append({**issue.as_dict(), "deck_id": deck.pk})
    details = {"decks": len(decks), "issues": found}
    if any(i["severity"] == deck_grammar.ERROR for i in found):
        return _gate(number, name, FAIL, "deck grammar errors found", details)
    if found:
        return _gate(number, name, WARN, "deck grammar warnings found", details)
    return _gate(number, name, PASS, "", details)


def _run_deck_grammar(course, broken: str) -> Dict[str, Any]:
    try:
        gate = gate_deck_grammar(course)
        if isinstance(gate, dict) and gate.get("status") in VALID_STATUSES:
            return gate
        return _gate(DECK_GRAMMAR_GATE, DECK_GRAMMAR_NAME, broken, "gate returned an unknown status")
    except Exception:
        logger.exception("Quality bar deck grammar gate failed for course id=%s", getattr(course, "id", None))
        return _gate(DECK_GRAMMAR_GATE, DECK_GRAMMAR_NAME, broken, "gate could not run (error)")


def overall_status(statuses: List[str]) -> str:
    """fail beats warn beats pass. not_run alone is never a pass."""
    if FAIL in statuses:
        return FAIL
    if WARN in statuses:
        return WARN
    if PASS in statuses:
        return PASS
    return NOT_RUN


def get_mode() -> str:
    from django.conf import settings

    mode = str(getattr(settings, "QUALITY_BAR_MODE", MODE_WARN)).strip().lower()
    return mode if mode in (MODE_WARN, MODE_ENFORCE) else MODE_WARN


def run_quality_bar(course) -> Dict[str, Any]:
    """Run gates 1 to 12 in order. Returns ``{mode, overall, would_block, gates}``.

    WRITES: gate 4 calls ``validate_source_authority``, which saves
    SourceScoreModifier rows. Never call this from a GET handler or any
    read-only path. Call it from a POST, a command or a task.

    In ``enforce`` mode a gate that raises or returns an unknown status counts
    as ``fail``, and a required gate (``REQUIRED_GATES``) that is ``not_run``
    makes the overall result ``fail``. In ``warn`` mode a crashed gate is
    ``not_run`` and nothing is forced. ``would_block`` is True only in
    ``enforce`` mode with an overall ``fail``. Nothing reads it to block a
    publish in this task.
    """
    mode = get_mode()
    enforce = mode == MODE_ENFORCE
    broken = FAIL if enforce else NOT_RUN
    gates: List[Dict[str, Any]] = []
    for number in GATE_NUMBERS:
        if number in _NOT_BUILT:
            name, reason = _NOT_BUILT[number]
            gates.append(_not_run(number, name, reason))
            continue
        # Gate 12 is advisory: a crash or bad result is WARN with a reason, never FAIL, in any mode.
        broken_here = WARN if number == 12 else broken
        try:
            gate = _LIVE[number](course)
            if not isinstance(gate, dict) or gate.get("status") not in VALID_STATUSES:
                gates.append(_gate(number, _LIVE_NAMES[number], broken_here, "gate returned an unknown status"))
            else:
                gates.append(gate)
        except Exception:
            logger.exception("Quality bar gate %s failed for course id=%s", number, getattr(course, "id", None))
            gates.append(_gate(number, _LIVE_NAMES[number], broken_here, "gate could not run (error)"))
    if deck_grammar_enabled():
        # E2: runs after the numbered gates and sits outside GATE_NUMBERS. J05 owns the final gate list.
        gates.append(_run_deck_grammar(course, broken))
    overall = overall_status([g["status"] for g in gates])
    if enforce and overall != FAIL:
        by_no = {g["gate"]: g["status"] for g in gates}
        if any(by_no.get(n) != PASS and by_no.get(n) != WARN for n in REQUIRED_GATES):
            overall = FAIL
    return {
        "mode": mode,
        "overall": overall,
        "would_block": enforce and overall == FAIL,
        "gates": gates,
    }
