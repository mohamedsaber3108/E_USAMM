"""Card Grammar machine checks (P17 T2). Human rules: docs/content/CARD_GRAMMAR.md.

check(spec, glossary=None) returns a list of finding dicts:
  {"rule": str, "severity": "warn", "path": str, "message": str}
An empty list means the scene follows the grammar. Pure Python, mode warn: every
finding has severity "warn" and nothing here blocks publishing.
"""
import logging
import re

from services.scene_spec import MAX_BEATS, MIN_BEATS, validate_scene_spec

logger = logging.getLogger(__name__)

MAX_WORDS = {"en": 25, "ar": 30}
ACTIVE_WINDOW = 3
ACTIVE_BLOCKS = frozenset({"predict_reveal", "micro_check"})
_QUESTION_END = ("?", "\u061f")  # ? and the Arabic question mark


def _finding(rule, path, message):
    return {"rule": rule, "severity": "warn", "path": path, "message": message}


def _words(text):
    return len(text.split()) if isinstance(text, str) else 0


def _is_active(beat):
    """An active moment asks the learner to do something: a check, a click, or a predict/check block."""
    return bool(beat.get("check")) or beat.get("reveal") == "click" or beat.get("block") in ACTIVE_BLOCKS


def _has_term(text, term):
    return bool(term) and re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", text, re.I) is not None


def check(spec, glossary=None):
    """Run the grammar rules on one scene spec.

    glossary: optional list of {"en", "ar", "ar_variants"?}. When an English term is used in
    a beat, the Arabic beat must use the Arabic term or one of its variants.
    """
    errors = validate_scene_spec(spec)
    if errors:
        return [_finding("spec_invalid", "spec", f"Scene fails the validator, grammar not checked ({errors[0]})")]
    beats, elements = spec["beats"], spec["elements"]
    out = []

    if not MIN_BEATS <= len(beats) <= MAX_BEATS:  # validator already enforces this; kept as the grammar's own rule
        out.append(_finding("beat_count", "beats", f"{MIN_BEATS} to {MAX_BEATS} beats expected, got {len(beats)}"))

    for i, beat in enumerate(beats):
        for lang, cap in MAX_WORDS.items():
            n = _words(beat["text"][lang])
            if n > cap:
                out.append(_finding("words_per_beat", f"beats[{i}].text.{lang}", f"{n} words, at most {cap}"))

    first, last = beats[0], beats[-1]
    t = first["text"]
    if not (t["en"].rstrip().endswith(_QUESTION_END) or _is_active(first)):
        out.append(_finding("hook_first", "beats[0]", "First beat should hook: ask a question or start with an active moment"))
    if last.get("check") or last.get("block") in ACTIVE_BLOCKS:
        out.append(_finding("takeaway_last", f"beats[{len(beats) - 1}]", "Last beat should state the takeaway, not ask a check"))

    run = 0
    for i, beat in enumerate(beats):
        run = 0 if _is_active(beat) else run + 1
        if run == ACTIVE_WINDOW:
            out.append(_finding("active_moment", f"beats[{i - ACTIVE_WINDOW + 1}..{i}]",
                                f"{ACTIVE_WINDOW} beats in a row with no active moment"))
            run = 0

    for i, el in enumerate(elements):
        if el["kind"] == "group":
            continue
        for lang in ("en", "ar"):
            label = el["label"][lang].strip()
            if label.lower() == el["id"].lower() or not any(c.isalpha() for c in label):
                out.append(_finding("alt_text", f"elements[{i}].label.{lang}", "Label is not a usable text alternative"))

    for term in glossary or []:
        if not isinstance(term, dict):
            continue
        ar_forms = [term.get("ar"), *(term.get("ar_variants") or [])]
        for i, beat in enumerate(beats):
            if _has_term(beat["text"]["en"], term.get("en") or "") and not any(
                _has_term(beat["text"]["ar"], a) for a in ar_forms if isinstance(a, str)
            ):
                out.append(_finding("glossary", f"beats[{i}].text.ar", f"Use the glossary Arabic term for '{term.get('en')}'"))
    return out


def check_course_cards(cards, glossary=None):
    """Findings for every card that has a published scene, as dicts with the card id added.

    Cards without an `experience` relation (the model arrives in P17 T4) are skipped.
    """
    out = []
    for card in cards:
        exp = getattr(card, "experience", None)
        spec = getattr(exp, "spec", None)
        if not spec or getattr(exp, "status", "published") != "published":
            continue
        for f in check(spec, glossary):
            out.append({**f, "card_id": getattr(card, "id", None)})
    return out
