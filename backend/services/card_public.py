"""Learner-safe view of a card: answer keys and grader data never leave the server.

The key list comes from the variant registry (card_variants). Keys are matched
case-insensitively. Quiz-family cards also use an allow-list on details.
"""

from services.card_variants import VARIANTS
from services.p27_flags import flag_on

# Top-level details keys that hold a hint ladder. Hidden from the learner view while the flag is on.
HINT_LADDER_KEYS = frozenset({"hints", "worked_step", "misconceptions"})

# Legacy and spelling variants kept on top of the registry. Compared lower case.
_EXTRA_SERVER_ONLY = (
    "correct_answer", "correctanswers", "correct_answers", "correctoption", "correct_option",
    "answer", "answers", "solution", "solutions", "hidden_tests", "hiddentests", "blanks_answers",
    "correctorder", "correctpairs", "correctmapping", "errorindexes", "outcome", "rubric",
    "explanation", "explanations", "wronganswerexplanations", "tests.hidden",
    "is_correct", "iscorrect", "correct",
    "isright", "isanswer", "is_answer",
)
# "right" is also the right-hand column of a matching card, so it is removed only
# when its value is a bool (an answer flag on an option), not when it is a list.
_BOOL_ONLY_KEYS = frozenset({"right"})


def registry_server_only_keys() -> frozenset:
    """Union of every variant's server-only keys, as registered (original case)."""
    return frozenset(k for v in VARIANTS.values() for k in v.server_only)


def _lower_set(keys) -> frozenset:
    return frozenset(k.lower() for k in keys)


# Plain keys are removed at any depth. Dotted keys (tests.hidden) are removed at that path.
_ALL = _lower_set(registry_server_only_keys()) | _lower_set(_EXTRA_SERVER_ONLY)
SERVER_ONLY_KEYS = frozenset(k for k in _ALL if "." not in k)
SERVER_ONLY_PATHS = frozenset(tuple(k.split(".")) for k in _ALL if "." in k)

# Top-level details keys a quiz-family card may show (lower case).
# Non-answer display keys: title, question, text; the rest carry the question body.
QUIZ_ALLOWED_KEYS = frozenset({
    "prompt", "options", "template", "items", "left", "right", "categories", "lines",
    "title", "question", "text",
})


def strip_server_only(value, _path=()):
    """Return a copy of value without server-only keys at any depth (dicts and lists)."""
    if isinstance(value, dict):
        out = {}
        for k, v in value.items():
            low = str(k).lower()
            if low in SERVER_ONLY_KEYS or _path + (low,) in SERVER_ONLY_PATHS:
                continue
            if low in _BOOL_ONLY_KEYS and isinstance(v, bool):
                continue
            out[k] = strip_server_only(v, _path + (low,))
        return out
    if isinstance(value, list):
        return [strip_server_only(v, _path) for v in value]
    return value


def public_details(card_type, details):
    """Learner-safe details. Non-dict input gives {}. Quiz cards use the allow-list first."""
    details = details if isinstance(details, dict) else {}
    if card_type == "quiz":
        details = {k: v for k, v in details.items() if str(k).lower() in QUIZ_ALLOWED_KEYS}
    if flag_on("HINT_LADDERS_ENABLED"):  # P27-04a: ladder steps come only from the hint endpoint, in order
        details = {k: v for k, v in details.items() if str(k).lower() not in HINT_LADDER_KEYS}
    return strip_server_only(details)


def _details(card, details):
    return public_details(card.card_type, details)


def active_experience(card):
    """The published CardExperience row of a card, or None.

    None when the flag EXPERIENCE_ENGINE_ENABLED is off, the card has no row, or the row is a draft.
    """
    from django.conf import settings
    from django.core.exceptions import ObjectDoesNotExist

    if not getattr(settings, "EXPERIENCE_ENGINE_ENABLED", False):
        return None
    try:
        exp = card.experience
    except ObjectDoesNotExist:
        return None
    return exp if exp.status == "published" else None


def public_experience(card):
    """P17 T6: the learner view of a published scene, or None (see active_experience).

    The scene comes from scene_spec.learner_view: server-only blocks and answer-like keys are removed.
    """
    exp = active_experience(card)
    if exp is None:
        return None
    from services.scene_spec import learner_view

    return {"version": exp.version, "spec": learner_view(exp.spec)}


def public_card(card):
    """Card fields a learner may see. details and details_ar are stripped.

    A published scene adds one key, "experience", only when the flag is on. Otherwise the response is unchanged.
    """
    data = _public_card_base(card)
    experience = public_experience(card)
    if experience is not None:
        data["experience"] = experience
    return data


def _public_card_base(card):
    return {
        "id": card.id,
        "card_id": card.card_id,
        "title": card.title,
        "title_ar": card.title_ar,
        "type": card.card_type,
        "variant": card.variant,
        "phase": card.phase,
        "content": card.content,
        "content_ar": card.content_ar,
        "details": _details(card, card.details),
        "details_ar": _details(card, card.details_ar),
    }
