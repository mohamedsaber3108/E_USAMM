"""P21 A2-T1: deck grammar validator (spec 06, section A2).

Pure rules over a list of plain card dicts, so they can be tested without a
database. ``check_deck`` returns ``DeckIssue`` rows (code, card id, severity).
``deck_cards_from_model`` builds the dicts from a ``decks.Deck``.

Card role (segment): ``details["segment"]`` when set (hook, agenda, concept,
example, think, challenge, practice, recap, exit, next). Otherwise it comes
from the card type: knowledge is a concept, action is a challenge, quiz,
discussion and power are interaction cards.

shortcut: the Deck model has no segment or timing columns yet (P21 A1 lists
them). The validator reads them from ``details`` until that migration lands.
Upgrade to real columns then.
shortcut: "practice link" (P14) is only a card with segment practice.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Iterable, List, Optional

ERROR, WARNING = "error", "warning"

MAX_FACE_WORDS = 120
INTERACTION_EVERY_MINUTES = 8
DEFAULT_CARD_MINUTES = 2.5
TIMING_TOLERANCE = 0.10
EXIT_QUESTIONS_MIN, EXIT_QUESTIONS_MAX = 1, 3

HOOK_FIRST = "hook_first"
AGENDA_EARLY = "agenda_early"
CONCEPT_NO_EXAMPLE = "concept_no_example"
INTERACTION_GAP = "interaction_gap"
NO_CHALLENGE = "no_challenge"
NO_PRACTICE = "no_practice"
ENDING_ORDER = "ending_order"
EXIT_QUESTION_COUNT = "exit_question_count"
NOTES_MISSING = "notes_missing"
TIMING_SUM = "timing_sum"
FACE_WORDS = "face_words"
PARITY_MISSING = "parity_missing"
PARITY_OPTIONS = "parity_options"

SEGMENTS = ("hook", "agenda", "concept", "example", "think", "challenge",
            "practice", "recap", "exit", "next")
INTERACTIVE = ("hook", "think", "challenge", "practice", "interaction", "exit")
_TYPE_SEGMENT = {
    "knowledge": "concept", "action": "challenge", "quiz": "interaction",
    "discussion": "interaction", "power": "interaction",
}


@dataclass(frozen=True)
class DeckIssue:
    code: str
    card_id: str
    severity: str
    message: str

    def as_dict(self) -> dict:
        return asdict(self)


def segment_of(card: dict) -> str:
    details = card.get("details")
    seg = details.get("segment") if isinstance(details, dict) else None
    if isinstance(seg, str) and seg in SEGMENTS:
        return seg
    return _TYPE_SEGMENT.get(card.get("card_type"), "concept")


def _minutes(card: dict) -> Optional[float]:
    details = card.get("details")
    value = details.get("timing_minutes") if isinstance(details, dict) else None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
        return None
    return float(value)


def _words(*parts) -> int:
    return sum(len(p.split()) for p in parts if isinstance(p, str))


def _issue(code, card, severity, message) -> DeckIssue:
    return DeckIssue(code, (card or {}).get("card_id", "") or "", severity, message)


def _check_opening(cards, segs, out):
    if segs[0] != "hook":
        out.append(_issue(HOOK_FIRST, cards[0], ERROR, "The deck must open with a hook card."))
    if "agenda" not in segs[:2]:
        out.append(_issue(AGENDA_EARLY, cards[0], ERROR, "The agenda card must be the first or second card."))


def _check_examples(cards, segs, out):
    for i, seg in enumerate(segs):
        if seg != "concept":
            continue
        nxt = segs[i + 1] if i + 1 < len(segs) else None
        # Consecutive concept cards are beats of one idea: the example may follow the last one.
        if nxt == "concept":
            continue
        if nxt != "example":
            out.append(_issue(CONCEPT_NO_EXAMPLE, cards[i], WARNING, "A concept is not followed by an example."))


def _check_interaction_gap(cards, segs, out):
    since, flagged = 0.0, False
    for card, seg in zip(cards, segs):
        if seg in INTERACTIVE:
            since, flagged = 0.0, False
            continue
        minutes = _minutes(card)
        since += DEFAULT_CARD_MINUTES if minutes is None else minutes
        if since > INTERACTION_EVERY_MINUTES and not flagged:
            flagged = True
            out.append(_issue(INTERACTION_GAP, card, WARNING,
                              f"More than {INTERACTION_EVERY_MINUTES} minutes pass with no interaction card."))


def _check_required(cards, segs, out):
    if "challenge" not in segs:
        out.append(_issue(NO_CHALLENGE, cards[-1], ERROR, "The deck needs at least one challenge card."))
    if "practice" not in segs:
        out.append(_issue(NO_PRACTICE, cards[-1], WARNING, "The deck has no practice link card."))


def _check_ending(cards, segs, out):
    if "recap" not in segs or "exit" not in segs:
        out.append(_issue(ENDING_ORDER, cards[-1], ERROR, "The deck must end with a recap card and an exit ticket."))
        return
    recap, exit_ = segs.index("recap"), len(segs) - 1 - segs[::-1].index("exit")
    tail = segs[exit_ + 1:]
    if recap > exit_ or any(s != "next" for s in tail):
        out.append(_issue(ENDING_ORDER, cards[exit_], ERROR,
                          "The deck must end with recap, then exit ticket, then only a what's-next card."))
    details = cards[exit_].get("details")
    questions = details.get("questions") if isinstance(details, dict) else None
    if isinstance(questions, list) and not EXIT_QUESTIONS_MIN <= len(questions) <= EXIT_QUESTIONS_MAX:
        out.append(_issue(EXIT_QUESTION_COUNT, cards[exit_], ERROR,
                          f"The exit ticket needs {EXIT_QUESTIONS_MIN} to {EXIT_QUESTIONS_MAX} questions."))


def _check_notes(cards, out):
    for card in cards:
        for lang, key in (("EN", "speaker_notes"), ("AR", "speaker_notes_ar")):
            if not (card.get(key) or "").strip():
                out.append(_issue(NOTES_MISSING, card, ERROR, f"Speaker notes ({lang}) are missing."))


def _check_timing(cards, target_minutes, out):
    if not target_minutes:
        return
    values = [_minutes(c) for c in cards]
    if any(v is None for v in values):
        out.append(_issue(TIMING_SUM, cards[0], WARNING, "Some cards have no timing, so the sum cannot be checked."))
        return
    total = sum(values)
    if abs(total - target_minutes) > target_minutes * TIMING_TOLERANCE:
        out.append(_issue(TIMING_SUM, cards[0], ERROR,
                          f"Timing adds up to {total:g} minutes; the target is {target_minutes} (plus or minus 10 percent)."))


def _check_words(cards, out):
    for card in cards:
        for lang, n in (("EN", _words(card.get("title"), card.get("content"))),
                        ("AR", _words(card.get("title_ar"), card.get("content_ar")))):
            if n > MAX_FACE_WORDS:
                out.append(_issue(FACE_WORDS, card, WARNING,
                                  f"The card ({lang}) has {n} words on its face; the limit is {MAX_FACE_WORDS}."))


def _check_parity(cards, out):
    for card in cards:
        for en, ar in (("title", "title_ar"), ("content", "content_ar")):
            if (card.get(en) or "").strip() and not (card.get(ar) or "").strip():
                out.append(_issue(PARITY_MISSING, card, ERROR, f"{en} has no Arabic text ({ar})."))
            if (card.get(ar) or "").strip() and not (card.get(en) or "").strip():
                out.append(_issue(PARITY_MISSING, card, ERROR, f"{ar} has no English text ({en})."))
        d, d_ar = card.get("details"), card.get("details_ar")
        o = d.get("options") if isinstance(d, dict) else None
        o_ar = d_ar.get("options") if isinstance(d_ar, dict) else None
        if isinstance(o, list) and isinstance(o_ar, list) and len(o) != len(o_ar):
            out.append(_issue(PARITY_OPTIONS, card, ERROR,
                              f"English has {len(o)} options and Arabic has {len(o_ar)}."))


def check_deck(cards: Iterable[dict], target_minutes: Optional[int] = None) -> List[DeckIssue]:
    """Run every grammar rule on an ordered list of card dicts. Never raises on odd data."""
    cards = list(cards)
    if not cards:
        return [DeckIssue(HOOK_FIRST, "", ERROR, "The deck has no cards.")]
    segs = [segment_of(c) for c in cards]
    out: List[DeckIssue] = []
    _check_opening(cards, segs, out)
    _check_examples(cards, segs, out)
    _check_interaction_gap(cards, segs, out)
    _check_required(cards, segs, out)
    _check_ending(cards, segs, out)
    _check_notes(cards, out)
    _check_timing(cards, target_minutes, out)
    _check_words(cards, out)
    _check_parity(cards, out)
    return out


def deck_cards_from_model(deck) -> tuple:
    """Return ``(cards, target_minutes)`` for a ``decks.Deck``, in deck order."""
    from services.card_quality_rules import card_from_model

    cards = []
    for dc in deck.deck_cards.select_related("card").order_by("order", "id"):
        row = card_from_model(dc.card)
        row["speaker_notes"], row["speaker_notes_ar"] = dc.speaker_notes, dc.speaker_notes_ar
        cards.append(row)
    settings = getattr(deck, "settings", None)
    return cards, getattr(settings, "target_minutes", None)


def check_deck_model(deck) -> List[DeckIssue]:
    cards, target = deck_cards_from_model(deck)
    return check_deck(cards, target)
