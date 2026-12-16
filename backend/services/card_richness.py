"""Richness score (P23 A4), gate 11 of the Quality Bar. Scoring is pure; only the model
adapters touch Django rows.

Each card scores 0-100 from deterministic checks (weights as in the pack):
core idea 10, concrete example 15, explanatory visual 20, active moment 15 (this card or the
next 2), why it matters 10, expert tip or common mistake 10, source note 10, clarity 10.
Thresholds: 75 per card, 80 average per lesson.

Cards are the dicts of services.card_quality_rules.card_from_model, plus optional keys:
``spec`` (CardExperience.spec), ``has_citation`` (bool). Card details may carry
``example``, ``whyItMatters``, ``instructorTip``, ``expertTip``, ``commonMistake``, ``source``,
``visualElements``, ``pattern`` and ``elements`` (a list of element ids or {"id": ...} objects).

shortcut: no AI judge yet (A4 asks for deterministic checks plus an AI judge with anchored
levels). Text markers stand in for "has an example" and "why it matters"; upgrade when the
judge and its exemplar calibration (A6) exist. "Domain has an expert tip" is not known, so a
missing tip always costs its 10 points.
"""

from __future__ import annotations

from typing import Dict, Iterable, List

from services.card_elements import INTERACTIVE_IDS, is_visual
from services.card_patterns import check_variety
from services.card_quality_rules import MAX_FACE_WORDS, _is_constructive, card_from_model

CARD_THRESHOLD = 75
LESSON_THRESHOLD = 80
LOOKAHEAD = 2

WEIGHTS = {
    "core_idea": 10, "example": 15, "visual": 20, "active_moment": 15,
    "why_it_matters": 10, "tip_or_mistake": 10, "source": 10, "clarity": 10,
}
assert sum(WEIGHTS.values()) == 100

_EXAMPLE_MARKERS = ("for example", "for instance", "e.g.", "such as", "مثال", "مثلا", "مثلاً", "مثلًا")
_WHY_MARKERS = ("why it matters", "matters because", "is used in", "are used in", "used to ",
                "لماذا", "أهمية", "اهمية", "يستخدم", "يُستخدم", "تستخدم", "تُستخدم")
_ACTIVE_BLOCKS = frozenset({"predict_reveal", "micro_check", "what_if_slider"})


def _details(card, key="details") -> dict:
    d = card.get(key)
    return d if isinstance(d, dict) else {}


def _filled(value) -> bool:
    if isinstance(value, str):
        return bool(value.strip())
    return bool(value)


def _text(card) -> str:
    return " ".join(str(card.get(k) or "") for k in ("title", "content", "title_ar", "content_ar")).lower()


def _has_marker(card, markers, detail_keys) -> bool:
    d = _details(card)
    if any(_filled(d.get(k)) for k in detail_keys):
        return True
    text = " ".join(str(card.get(k) or "") for k in ("content", "content_ar")).lower()
    return any(m in text for m in markers)


def _element_ids(card) -> List[str]:
    """Element ids a card uses: details["elements"] plus the blocks of its scene spec beats."""
    ids = []
    raw = _details(card).get("elements")
    for item in raw if isinstance(raw, list) else []:
        eid = item.get("id") if isinstance(item, dict) else item
        if isinstance(eid, str):
            ids.append(eid)
    spec = card.get("spec")
    beats = spec.get("beats") if isinstance(spec, dict) else None
    for beat in beats if isinstance(beats, list) else []:
        if isinstance(beat, dict) and isinstance(beat.get("block"), str):
            ids.append(beat["block"])
    return ids


def _has_visual(card) -> bool:
    """A visual that shows change, cause, flow, comparison or structure. Decorative images score 0."""
    if any(is_visual(e) for e in _element_ids(card)):
        return True
    ve = _details(card).get("visualElements")
    items = ve if isinstance(ve, list) else [ve]
    return any(isinstance(v, dict) and v.get("type") in ("chart", "table", "diagram") for v in items)


def _is_active(card) -> bool:
    if card.get("card_type") in ("quiz", "action", "discussion") or _is_constructive(card):
        return True
    if any(e in INTERACTIVE_IDS or e in _ACTIVE_BLOCKS for e in _element_ids(card)):
        return True
    spec = card.get("spec")
    beats = spec.get("beats") if isinstance(spec, dict) else None
    return any(isinstance(b, dict) and b.get("check") for b in (beats if isinstance(beats, list) else []))


def _words(*parts) -> int:
    return sum(len(p.split()) for p in parts if isinstance(p, str))


def _clarity(card) -> int:
    pts = 0
    if (_words(card.get("title"), card.get("content")) <= MAX_FACE_WORDS
            and _words(card.get("title_ar"), card.get("content_ar")) <= MAX_FACE_WORDS):
        pts += 3
    ar_ok = all(isinstance(card.get(k), str) and card[k].strip() for k in ("title_ar", "content_ar"))
    if ar_ok:
        pts += 4
    en, ar = _details(card), _details(card, "details_ar")
    if ar_ok and set(en) == set(ar) and all(
        len(en[k]) == len(ar[k]) for k in en if isinstance(en[k], list) and isinstance(ar.get(k), list)
    ):
        pts += 3
    return pts


def a11y_missing(card: dict) -> List[str]:
    """P27-07a: ids of element-block beats that have no text description (``alt``) in English or Arabic.

    The frontend reads the description from ``beat.data.alt``. The server already asks for it
    at save time; this finds specs that bypassed that check. Report only, never part of the score.
    """
    from services.scene_spec import DATA_BLOCKS

    spec = card.get("spec")
    beats = spec.get("beats") if isinstance(spec, dict) else None
    out = []
    for beat in beats if isinstance(beats, list) else []:
        if not isinstance(beat, dict) or beat.get("block") not in DATA_BLOCKS:
            continue
        data = beat.get("data")
        alt = data.get("alt") if isinstance(data, dict) else None
        if not (isinstance(alt, dict) and _filled(alt.get("en")) and _filled(alt.get("ar"))):
            out.append(str(beat.get("id", "")))
    return out


def score_card(card: dict, following: Iterable[dict] = ()) -> Dict:
    """Score one card. ``following`` are the cards after it in the same lesson (only 2 are read)."""
    d = _details(card)
    title_ok, content_ok = _filled(card.get("title")), _filled(card.get("content"))
    core = 10 if title_ok and content_ok else 5 if content_ok else 0
    ids = _element_ids(card)
    active = _is_active(card) or any(_is_active(n) for n in list(following)[:LOOKAHEAD])
    parts = {
        "core_idea": core,
        "example": WEIGHTS["example"] if _has_marker(card, _EXAMPLE_MARKERS, ("example", "examples")) else 0,
        "visual": WEIGHTS["visual"] if _has_visual(card) else 0,
        "active_moment": WEIGHTS["active_moment"] if active else 0,
        "why_it_matters": WEIGHTS["why_it_matters"]
        if _has_marker(card, _WHY_MARKERS, ("whyItMatters", "why_it_matters")) else 0,
        "tip_or_mistake": WEIGHTS["tip_or_mistake"]
        if (any(_filled(d.get(k)) for k in ("instructorTip", "expertTip", "commonMistake"))
            or {"expert_tip", "common_mistake"} & set(ids)) else 0,
        "source": WEIGHTS["source"]
        if (card.get("has_citation") or _filled(d.get("source")) or _filled(d.get("sources"))
            or "source_note" in ids) else 0,
        "clarity": _clarity(card),
    }
    total = sum(parts.values())
    return {
        "card_id": card.get("card_id", ""),
        "score": total,
        "parts": parts,
        "passes": total >= CARD_THRESHOLD,
        "pattern": d.get("pattern") if isinstance(d.get("pattern"), str) else None,
    }


def score_lesson(cards: List[dict]) -> Dict:
    """Score the ordered cards of one lesson."""
    scored = [score_card(c, cards[i + 1:]) for i, c in enumerate(cards)]
    avg = round(sum(s["score"] for s in scored) / len(scored), 1) if scored else 0.0
    patterns = [s["pattern"] for s in scored]
    elements = [e for c in cards for e in _element_ids(c)]
    return {
        "average": avg,
        "passes": bool(scored) and avg >= LESSON_THRESHOLD and all(s["passes"] for s in scored),
        "cards": scored,
        "variety": check_variety(patterns, elements) if any(patterns) else [],
    }


def score_course_cards(cards: List[dict], lesson_ids: List = None) -> Dict:
    """Group card dicts by lesson id (None = one group) and score each group."""
    lesson_ids = lesson_ids or [None] * len(cards)
    groups: dict = {}
    for lid, card in zip(lesson_ids, cards):
        groups.setdefault(lid, []).append(card)
    lessons = [dict(score_lesson(g), lesson_id=lid) for lid, g in groups.items()]
    all_cards = [s for lesson in lessons for s in lesson["cards"]]
    return {
        "cards_total": len(all_cards),
        "cards_below": sum(1 for s in all_cards if not s["passes"]),
        "lessons_below": sum(1 for lesson in lessons if not lesson["passes"]),
        "average": round(sum(s["score"] for s in all_cards) / len(all_cards), 1) if all_cards else 0.0,
        "lessons": lessons,
        "a11y_missing": [{"card_id": c.get("card_id", ""), "beats": m} for c in cards for m in [a11y_missing(c)] if m],
    }


def _course_card_dicts(course):
    """Active cards in order as scoring dicts, with scene spec and citation flag. Read-only."""
    from django.contrib.contenttypes.models import ContentType

    from api.courses.models import Card

    try:
        from api.knowledge.models import ContentCitation

        cited = set(ContentCitation.objects.filter(
            content_type=ContentType.objects.get_for_model(Card),
            object_id__in=course.cards.filter(is_active=True).values_list("id", flat=True),
        ).values_list("object_id", flat=True))
    except Exception:
        cited = set()
    cards, lessons = [], []
    for card in course.cards.filter(is_active=True).select_related("experience").order_by("order"):
        d = card_from_model(card)
        exp = getattr(card, "experience", None)
        d["spec"] = exp.spec if exp is not None else None
        d["has_citation"] = card.pk in cited
        cards.append(d)
        lessons.append(getattr(card, "lesson_id", None))
    return cards, lessons


def score_course(course) -> Dict:
    cards, lessons = _course_card_dicts(course)
    return score_course_cards(cards, lessons)


def blocking_enabled() -> bool:
    from django.conf import settings

    return bool(getattr(settings, "CARD_RICHNESS_BLOCKING", False))


def a11y_findings(result: Dict) -> List[str]:
    """WARN lines for blocks without a text description. Always a warning, never blocking."""
    return [
        f"Accessibility: card {m['card_id']} has block(s) {', '.join(m['beats'])} without a text description (EN and AR)."
        for m in result.get("a11y_missing", [])
    ]


def course_findings(result: Dict) -> List[str]:
    """Human lines for cards and lessons below threshold (used by the publish check)."""
    out = []
    for lesson in result["lessons"]:
        for s in lesson["cards"]:
            if not s["passes"]:
                out.append(f"Card richness: card {s['card_id']} scores {s['score']}; the minimum is {CARD_THRESHOLD}.")
        if lesson["cards"] and lesson["average"] < LESSON_THRESHOLD:
            out.append(f"Card richness: lesson average {lesson['average']}; the minimum is {LESSON_THRESHOLD}.")
    return out
