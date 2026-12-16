"""Card quality rules (P02 task 7). Pure functions, no Django, no I/O.

Each rule returns a list of ``CardWarning``. Cards are plain dicts:
``card_id, card_type, variant, title, content, title_ar, content_ar,
details, details_ar, has_objective, has_concept``.
``card_from_model`` builds that dict from a ``Card`` row.

Rules (pack P02 A5):
- words on the card face over MAX_FACE_WORDS
- a constructive card before any knowledge card in a lesson
- a graded item (quiz family) with no objective, no concept, or no
  per-option feedback
- ICAP share of constructive+ cards per lesson outside the allowed range
- Arabic and English option counts differ

shortcut: "words on the face" counts title + content only. Words inside
``details`` are not counted. Upgrade if the pack defines the face wider.
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Iterable, Optional

from services.card_variants import (
    CONSTRUCTIVE,
    INTERACTIVE,
    icap_level,
    normalize_options_feedback,
)

MAX_FACE_WORDS = 120
ICAP_MIN_SHARE = 0.5
ICAP_MAX_SHARE = 1.0

WORDS_OVER_LIMIT = "words_over_limit"
CONSTRUCTIVE_BEFORE_KNOWLEDGE = "constructive_before_knowledge"
GRADED_NO_OBJECTIVE = "graded_no_objective"
GRADED_NO_CONCEPT = "graded_no_concept"
GRADED_NO_OPTION_FEEDBACK = "graded_no_option_feedback"
ICAP_SHARE_OUT_OF_RANGE = "icap_share_out_of_range"
OPTION_COUNT_MISMATCH = "option_count_mismatch"
HINT_LADDER_INVALID = "hint_ladder_invalid"


@dataclass(frozen=True)
class CardWarning:
    code: str
    card_id: str  # "" for lesson-level warnings
    message: str
    message_ar: str

    def as_dict(self) -> dict:
        return asdict(self)


def _words(*parts) -> int:
    return sum(len(p.split()) for p in parts if isinstance(p, str))


def _level(card: dict) -> Optional[str]:
    try:
        return icap_level(card.get("card_type"), card.get("variant") or "")
    except ValueError:
        return None


def _is_constructive(card: dict) -> bool:
    return _level(card) in (CONSTRUCTIVE, INTERACTIVE)


def _options(details) -> Optional[list]:
    opts = details.get("options") if isinstance(details, dict) else None
    return opts if isinstance(opts, list) else None


def check_face_words(cards: Iterable[dict], limit: int = MAX_FACE_WORDS) -> list:
    out = []
    for c in cards:
        for lang, n in (
            ("EN", _words(c.get("title"), c.get("content"))),
            ("AR", _words(c.get("title_ar"), c.get("content_ar"))),
        ):
            if n > limit:
                out.append(CardWarning(
                    WORDS_OVER_LIMIT, c.get("card_id", ""),
                    f"Card {c.get('card_id')} ({lang}) has {n} words on its face; the limit is {limit}.",
                    f"البطاقة {c.get('card_id')} ({lang}) فيها {n} كلمة على الوجه، والحد {limit}.",
                ))
    return out


def check_constructive_before_knowledge(cards: Iterable[dict]) -> list:
    """Warn on a constructive card that comes before the first knowledge card."""
    out = []
    seen_knowledge = False
    for c in cards:
        if c.get("card_type") == "knowledge":
            seen_knowledge = True
        elif not seen_knowledge and _is_constructive(c):
            out.append(CardWarning(
                CONSTRUCTIVE_BEFORE_KNOWLEDGE, c.get("card_id", ""),
                f"Card {c.get('card_id')} asks the learner to build before any knowledge card.",
                f"البطاقة {c.get('card_id')} تطلب من المتعلم الإنتاج قبل أي بطاقة معرفة.",
            ))
    return out


def check_graded_items(cards: Iterable[dict]) -> list:
    out = []
    for c in cards:
        if c.get("card_type") != "quiz":
            continue
        cid = c.get("card_id", "")
        if not c.get("has_objective"):
            out.append(CardWarning(
                GRADED_NO_OBJECTIVE, cid,
                f"Graded card {cid} has no learning objective.",
                f"البطاقة المقيّمة {cid} بلا هدف تعلم.",
            ))
        if not c.get("has_concept"):
            out.append(CardWarning(
                GRADED_NO_CONCEPT, cid,
                f"Graded card {cid} is not linked to a concept.",
                f"البطاقة المقيّمة {cid} غير مرتبطة بمفهوم.",
            ))
        details = c.get("details")
        if _options(details) is not None:
            try:
                fb = normalize_options_feedback(details)
                correct = details.get("correctAnswer")
                missing = [
                    i for i, t in enumerate(fb)
                    if i != correct and not (isinstance(t, str) and t.strip())
                ]
            except ValueError:
                missing = [0]
            if missing:
                out.append(CardWarning(
                    GRADED_NO_OPTION_FEEDBACK, cid,
                    f"Graded card {cid} lacks feedback for a wrong option.",
                    f"البطاقة المقيّمة {cid} بلا تعليق على خيار خاطئ.",
                ))
    return out


def check_icap_share(cards: Iterable[dict], low: float = ICAP_MIN_SHARE,
                     high: float = ICAP_MAX_SHARE) -> list:
    cards = [c for c in cards if _level(c) is not None]
    if not cards:
        return []
    share = sum(1 for c in cards if _is_constructive(c)) / len(cards)
    if low <= share <= high:
        return []
    pct = round(share * 100)
    return [CardWarning(
        ICAP_SHARE_OUT_OF_RANGE, "",
        f"{pct}% of cards are constructive or interactive; the range is "
        f"{round(low * 100)}% to {round(high * 100)}%.",
        f"{pct}% من البطاقات إنتاجية أو تفاعلية، والمدى من {round(low * 100)}% إلى {round(high * 100)}%.",
    )]


def check_option_parity(cards: Iterable[dict]) -> list:
    out = []
    for c in cards:
        en, ar = _options(c.get("details")), _options(c.get("details_ar"))
        if en is not None and ar is not None and len(en) != len(ar):
            out.append(CardWarning(
                OPTION_COUNT_MISMATCH, c.get("card_id", ""),
                f"Card {c.get('card_id')} has {len(en)} English options and {len(ar)} Arabic options.",
                f"البطاقة {c.get('card_id')} فيها {len(en)} خيارات بالإنجليزية و{len(ar)} بالعربية.",
            ))
    return out


def _step_ok(step) -> bool:
    return isinstance(step, dict) and all(
        isinstance(step.get(k), str) and step[k].strip() for k in ("text", "text_ar")
    )


def check_hint_ladders(cards: Iterable[dict]) -> list:
    """P27-04a: a card that has a "hints" list needs 2 to 3 steps with EN and AR text (worked_step likewise)."""
    out = []
    for c in cards:
        details = c.get("details")
        if not isinstance(details, dict) or ("hints" not in details and "worked_step" not in details):
            continue
        hints, worked = details.get("hints", []), details.get("worked_step")
        bad = (
            not isinstance(hints, list) or not 2 <= len(hints) <= 3 or not all(_step_ok(h) for h in hints)
            or (worked is not None and not _step_ok(worked))
        )
        if bad:
            cid = c.get("card_id", "")
            out.append(CardWarning(
                HINT_LADDER_INVALID, cid,
                f"Card {cid} needs 2 to 3 hints, each with English and Arabic text (and a complete worked step if present).",
                f"البطاقة {cid} تحتاج من تلميحين إلى ثلاثة، لكل منها نص إنجليزي وعربي (وخطوة محلولة كاملة إن وُجدت).",
            ))
    return out


def check_lesson(cards: list) -> list:
    """Run every rule on the ordered cards of one lesson."""
    return (
        check_face_words(cards)
        + check_constructive_before_knowledge(cards)
        + check_graded_items(cards)
        + check_icap_share(cards)
        + check_option_parity(cards)
        + check_hint_ladders(cards)
    )


def card_from_model(card) -> dict:
    """Build the rule input from a ``Card`` row. Missing P01 fields read as empty."""
    def _has(name):
        rel = getattr(card, name, None)
        if rel is None:
            return False
        if hasattr(rel, "exists"):
            return rel.exists()
        return True

    return {
        "card_id": card.card_id,
        "card_type": card.card_type,
        "variant": getattr(card, "variant", "") or "",
        "title": card.title,
        "content": card.content,
        "title_ar": card.title_ar,
        "content_ar": card.content_ar,
        "details": card.details,
        "details_ar": card.details_ar,
        "has_objective": _has("objectives"),
        "has_concept": _has("concept"),
    }


def check_course_cards(cards: Iterable) -> list:
    """Group ``Card`` rows by lesson (one group when there is no lesson) and run the rules."""
    groups: dict = {}
    for card in cards:
        groups.setdefault(getattr(card, "lesson_id", None), []).append(card_from_model(card))
    out = []
    for lesson_cards in groups.values():
        out.extend(check_lesson(lesson_cards))
    return out
