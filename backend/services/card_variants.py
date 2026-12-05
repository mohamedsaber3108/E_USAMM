"""Card variant registry and ``details`` validators (P02 task 1).

Pure Python. No Django, no I/O, no LLM. A card has a *family* (``card_type``)
and an optional *variant*. A blank variant means the family default, so
every existing card stays valid without any data change.

Public API
----------
- ``resolve_variant(family, variant)``  -> variant name (blank -> default)
- ``validate_details(family, variant, details)`` -> list of error strings
  (empty list = valid). Works the same for ``details`` and ``details_ar``.
- ``server_only_keys(family, variant)`` -> keys a learner-safe read must strip
- ``icap_level(family, variant)``       -> passive/active/constructive/interactive
- ``normalize_options_feedback(details)`` -> per-option feedback list

shortcut: only the variants named in P02 task 1 have a real schema. Other
registered variants (code_challenge, scenario, ...) only need ``details`` to
be an object until their own task adds a validator.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable, Optional

import unicodedata

# Size caps (P02 review lows). Authors and AI generators stay far below these.
MAX_LIST_ITEMS = 50      # options, items, left, right, categories, lines, blanks
MAX_TEXT_CHARS = 2000    # any one option, item text, line
MAX_TEMPLATE_CHARS = 4000
MAX_ID_CHARS = 64
MAX_ACCEPTED_PER_BLANK = 20
MAX_ACCEPTED_CHARS = 200
TATWEEL = "\u0640"


def norm_text(s: str, case_sensitive: bool = False) -> str:
    """Compare form of typed text: NFKC, Arabic-Indic digits to 0-9, no tatweel,
    no combining marks (tashkeel, accents), single spaces, casefolded."""
    s = unicodedata.normalize("NFKC", s).replace(TATWEEL, "")
    s = "".join(
        str(unicodedata.digit(ch)) if unicodedata.category(ch) == "Nd" else ch for ch in s
    )
    s = "".join(ch for ch in unicodedata.normalize("NFD", s) if unicodedata.category(ch) != "Mn")
    s = " ".join(s.split())
    return s if case_sensitive else s.casefold()


PLACEHOLDER_RE = re.compile(r"\{\{\s*([A-Za-z0-9_-]+)\s*\}\}")

PASSIVE = "passive"
ACTIVE = "active"
CONSTRUCTIVE = "constructive"
INTERACTIVE = "interactive"
ICAP_LEVELS = (PASSIVE, ACTIVE, CONSTRUCTIVE, INTERACTIVE)

FAMILIES = ("knowledge", "quiz", "action", "discussion", "power")

# Keys the learner must not see before answering. For graded quiz variants
# this includes the explanation texts: they are returned by the attempt
# response (ADR-P02-005), not by the card read.
_MCQ_SERVER_ONLY = ("correctAnswer", "explanation", "wrongAnswerExplanations")


@dataclass(frozen=True)
class Variant:
    family: str
    name: str
    icap: str
    server_only: tuple = ()
    validator: Optional[Callable[[object], list]] = None
    is_default: bool = False


# --------------------------------------------------------------------------
# small helpers
# --------------------------------------------------------------------------

def _is_int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _is_text(v) -> bool:
    return isinstance(v, str) and bool(v.strip())


def _is_short(v, limit=MAX_TEXT_CHARS) -> bool:
    return isinstance(v, str) and len(v) <= limit


def _too_many(v) -> bool:
    return isinstance(v, list) and len(v) > MAX_LIST_ITEMS


def _need_dict(details) -> list:
    return [] if isinstance(details, dict) else ["details must be an object"]


def _check_id_items(details: dict, key: str, errors: list, minimum: int = 2) -> list:
    """Validate ``[{id, text}]``; return the list of ids (possibly partial)."""
    items = details.get(key)
    if not isinstance(items, list) or len(items) < minimum:
        errors.append(f"{key} must be a list of at least {minimum} items")
        return []
    if _too_many(items):
        errors.append(f"{key} has more than {MAX_LIST_ITEMS} items")
        return []
    ids = []
    for i, it in enumerate(items):
        if not isinstance(it, dict) or not _is_text(it.get("id")) or not _is_text(it.get("text")):
            errors.append(f"{key}[{i}] needs non-empty string id and text")
            continue
        if not _is_short(it["id"], MAX_ID_CHARS) or not _is_short(it["text"]):
            errors.append(f"{key}[{i}] id or text is too long")
            continue
        ids.append(it["id"])
    if len(set(ids)) != len(ids):
        errors.append(f"{key} ids must be unique")
    return ids


def normalize_options_feedback(details: dict) -> list:
    """Return one feedback entry per option (``None`` = no text).

    Generators write N-1 strings for N options and skip the correct option
    (plan conflict 3). Insert ``None`` at ``correctAnswer``. A list that
    already has N entries is kept. Raises ``ValueError`` on any other shape.
    """
    options = details.get("options")
    if not isinstance(options, list):
        raise ValueError("options must be a list")
    n = len(options)
    raw = details.get("wrongAnswerExplanations")
    if raw is None:
        return [None] * n
    if not isinstance(raw, list):
        raise ValueError("wrongAnswerExplanations must be a list")
    if not all(x is None or isinstance(x, str) for x in raw):
        raise ValueError("wrongAnswerExplanations entries must be strings or null")
    if len(raw) == n:
        return list(raw)
    if len(raw) == n - 1:
        correct = details.get("correctAnswer")
        if not _is_int(correct) or not 0 <= correct < n:
            raise ValueError("correctAnswer is needed to align N-1 explanations")
        out = list(raw)
        out.insert(correct, None)
        return out
    raise ValueError(
        f"wrongAnswerExplanations has {len(raw)} entries for {n} options (need {n - 1} or {n})"
    )


# --------------------------------------------------------------------------
# validators: each returns a list of error strings
# --------------------------------------------------------------------------

def _validate_concept(d) -> list:
    errors = _need_dict(d)
    if errors:
        return errors
    for k in ("explanation", "example", "whyItMatters"):
        if k in d and not isinstance(d[k], str):
            errors.append(f"{k} must be a string")
    if "visualElements" in d and not isinstance(d["visualElements"], (list, dict)):
        errors.append("visualElements must be a list or object")
    if not errors and not any(
        d.get(k) for k in ("explanation", "example", "whyItMatters", "visualElements")
    ):
        errors.append("concept needs explanation, example, whyItMatters or visualElements")
    return errors


def _validate_mcq(d) -> list:
    errors = _need_dict(d)
    if errors:
        return errors
    options = d.get("options")
    if not isinstance(options, list) or len(options) < 2:
        return ["options must be a list of at least 2 strings"]
    if _too_many(options):
        return [f"options has more than {MAX_LIST_ITEMS} entries"]
    if not all(_is_text(o) and _is_short(o) for o in options):
        errors.append(f"every option must be a non-empty string of at most {MAX_TEXT_CHARS} characters")
    ca = d.get("correctAnswer")
    if not _is_int(ca) or not 0 <= ca < len(options):
        errors.append("correctAnswer must be an index into options")
    if "explanation" in d and not isinstance(d["explanation"], str):
        errors.append("explanation must be a string")
    if not errors:
        try:
            normalize_options_feedback(d)
        except ValueError as exc:
            errors.append(str(exc))
    return errors


def _validate_order_steps(d) -> list:
    errors = _need_dict(d)
    if errors:
        return errors
    ids = _check_id_items(d, "items", errors)
    order = d.get("correctOrder")
    if not isinstance(order, list) or not all(isinstance(x, str) for x in order):
        errors.append("correctOrder must be a list of item ids")
    elif ids and sorted(order) != sorted(ids):
        errors.append("correctOrder must list every item id exactly once")
    return errors


def _validate_match(d) -> list:
    errors = _need_dict(d)
    if errors:
        return errors
    left = _check_id_items(d, "left", errors)
    right = _check_id_items(d, "right", errors)
    pairs = d.get("correctPairs")
    if not isinstance(pairs, dict) or not pairs:
        errors.append("correctPairs must be an object of leftId -> rightId")
    elif left and right:
        if sorted(pairs) != sorted(left):
            errors.append("correctPairs must have one entry per left id")
        if any(v not in right for v in pairs.values()):
            errors.append("correctPairs values must be right ids")
    return errors


def _validate_categorize(d) -> list:
    errors = _need_dict(d)
    if errors:
        return errors
    cats = _check_id_items(d, "categories", errors)
    items = _check_id_items(d, "items", errors, minimum=1)
    mapping = d.get("correctMapping")
    if not isinstance(mapping, dict) or not mapping:
        errors.append("correctMapping must be an object of itemId -> categoryId")
    elif cats and items:
        if sorted(mapping) != sorted(items):
            errors.append("correctMapping must have one entry per item id")
        if any(v not in cats for v in mapping.values()):
            errors.append("correctMapping values must be category ids")
    return errors


def _validate_fill_blank(d) -> list:
    errors = _need_dict(d)
    if errors:
        return errors
    template = d.get("template")
    answers = d.get("answers")
    if not _is_text(template):
        return ["template must be a string with {{id}} placeholders"]
    if len(template) > MAX_TEMPLATE_CHARS:
        return [f"template is longer than {MAX_TEMPLATE_CHARS} characters"]
    if not isinstance(answers, dict) or not answers:
        return ["answers must be an object of blankId -> [accepted strings]"]
    if len(answers) > MAX_LIST_ITEMS:
        return [f"answers has more than {MAX_LIST_ITEMS} blanks"]
    placeholders = PLACEHOLDER_RE.findall(template)
    if not placeholders:
        errors.append("template has no {{id}} placeholder")
    if len(set(placeholders)) != len(placeholders):
        errors.append("template placeholders must be unique")
    if sorted(set(placeholders)) != sorted(answers):
        errors.append("answers must match the template placeholders exactly")
    for k, v in answers.items():
        if not isinstance(v, list) or not v or not all(_is_text(x) for x in v):
            errors.append(f"answers[{k}] must be a non-empty list of strings")
        elif len(v) > MAX_ACCEPTED_PER_BLANK or not all(_is_short(x, MAX_ACCEPTED_CHARS) for x in v):
            errors.append(f"answers[{k}] has too many or too long accepted strings")
        elif any(not norm_text(x) for x in v):
            errors.append(f"answers[{k}] has an accepted string that is empty after normalising")
    if "caseSensitive" in d and not isinstance(d["caseSensitive"], bool):
        errors.append("caseSensitive must be true or false")
    return errors


def _validate_spot_the_error(d) -> list:
    errors = _need_dict(d)
    if errors:
        return errors
    lines = d.get("lines")
    if not isinstance(lines, list) or len(lines) < 2 or not all(_is_text(x) for x in lines):
        return ["lines must be a list of at least 2 non-empty strings"]
    if _too_many(lines) or not all(_is_short(x) for x in lines):
        return [f"lines: at most {MAX_LIST_ITEMS} lines of {MAX_TEXT_CHARS} characters"]
    idx = d.get("errorIndexes")
    if (
        not isinstance(idx, list)
        or not idx
        or not all(_is_int(i) and 0 <= i < len(lines) for i in idx)
        or len(set(idx)) != len(idx)
    ):
        errors.append("errorIndexes must be unique indexes into lines (at least one)")
    return errors


def _validate_predict(d) -> list:
    errors = _need_dict(d)
    if errors:
        return errors
    if not _is_text(d.get("prompt")):
        errors.append("prompt must be a non-empty string")
    if "options" in d and (
        not isinstance(d["options"], list) or _too_many(d["options"])
        or not all(_is_text(o) and _is_short(o) for o in d["options"])
    ):
        errors.append(f"options must be a list of at most {MAX_LIST_ITEMS} short strings")
    if "outcome" in d and not isinstance(d["outcome"], str):
        errors.append("outcome must be a string")
    return errors


# --------------------------------------------------------------------------
# registry
# --------------------------------------------------------------------------

def _v(family, name, icap, validator=None, server_only=(), default=False):
    return Variant(family, name, icap, tuple(server_only), validator, default)


_VARIANT_LIST = [
    # knowledge
    _v("knowledge", "concept", PASSIVE, _validate_concept, default=True),
    _v("knowledge", "visual_explainer", PASSIVE),
    _v("knowledge", "worked_example", ACTIVE),
    _v("knowledge", "case_study", ACTIVE),
    _v("knowledge", "concept_map", ACTIVE),
    # quiz
    _v("quiz", "mcq", ACTIVE, _validate_mcq, _MCQ_SERVER_ONLY, default=True),
    _v("quiz", "predict", CONSTRUCTIVE, _validate_predict, ("outcome",)),
    _v("quiz", "order_steps", ACTIVE, _validate_order_steps, ("correctOrder", "explanation")),
    _v("quiz", "match", ACTIVE, _validate_match, ("correctPairs", "explanation")),
    _v("quiz", "categorize", ACTIVE, _validate_categorize, ("correctMapping", "explanation")),
    _v("quiz", "fill_blank", ACTIVE, _validate_fill_blank, ("answers", "explanation")),
    _v("quiz", "short_answer", CONSTRUCTIVE, server_only=("rubric", "explanation")),
    _v("quiz", "spot_the_error", CONSTRUCTIVE, _validate_spot_the_error,
       ("errorIndexes", "explanation")),
    # action
    _v("action", "build_artifact", CONSTRUCTIVE, server_only=("rubric",), default=True),
    _v("action", "code_challenge", CONSTRUCTIVE,
       server_only=("solution", "hiddenTests", "tests.hidden")),
    _v("action", "scenario", CONSTRUCTIVE),
    _v("action", "sketch", CONSTRUCTIVE),
    # discussion
    _v("discussion", "reflection", CONSTRUCTIVE, default=True),
    _v("discussion", "debate", INTERACTIVE),
    _v("discussion", "peer_review", INTERACTIVE),
    _v("discussion", "ai_socratic", INTERACTIVE),
    # power
    _v("power", "flashcard_deck", ACTIVE, default=True),
    # No schema yet (shortcut): list every plausible answer key so nothing leaks
    # when the generator adds one. Replace with the real schema in the power task.
    _v("power", "boss_challenge", CONSTRUCTIVE,
       server_only=("rubric", "solution", "correctAnswer", "correctAnswers", "answers")),
    _v("power", "skip_if_known", ACTIVE,
       server_only=("correctAnswer", "correctAnswers", "answers", "correctOrder")),
]

VARIANTS = {(v.family, v.name): v for v in _VARIANT_LIST}
DEFAULT_VARIANTS = {v.family: v.name for v in _VARIANT_LIST if v.is_default}


def _get(family: str, variant: str) -> Variant:
    name = resolve_variant(family, variant)
    return VARIANTS[(family, name)]


def resolve_variant(family: str, variant: Optional[str]) -> str:
    """Blank variant -> family default. Raises ``ValueError`` if unknown."""
    if family not in DEFAULT_VARIANTS:
        raise ValueError(f"unknown card family: {family!r}")
    if not variant:
        return DEFAULT_VARIANTS[family]
    if (family, variant) not in VARIANTS:
        raise ValueError(f"unknown variant {variant!r} for family {family!r}")
    return variant


def icap_level(family: str, variant: Optional[str] = "") -> str:
    return _get(family, variant).icap


def server_only_keys(family: str, variant: Optional[str] = "") -> tuple:
    """Keys (dotted for nested) a learner-safe card read must remove."""
    return _get(family, variant).server_only


def validate_details(family: str, variant: Optional[str], details) -> list:
    """Return a list of error strings; empty means valid.

    The same schema checks ``details`` and ``details_ar``.
    """
    try:
        v = _get(family, variant)
    except ValueError as exc:
        return [str(exc)]
    if v.validator is not None:
        return v.validator(details)
    return _need_dict(details)
