"""Learner-safe view of a card: answer keys and grader data never leave the server.

This set is local to the journey card read. The variant registry will own the
list later and this module will then import it from there.
"""

SERVER_ONLY_KEYS = frozenset({
    "correctAnswer", "correct_answer", "solution", "hidden_tests", "rubric",
    "answer", "correctOrder", "correctPairs", "blanks_answers",
})


def strip_server_only(value):
    """Return a copy of value without SERVER_ONLY_KEYS at any depth (dicts and lists)."""
    if isinstance(value, dict):
        return {k: strip_server_only(v) for k, v in value.items() if k not in SERVER_ONLY_KEYS}
    if isinstance(value, list):
        return [strip_server_only(v) for v in value]
    return value


def public_card(card):
    """Card fields a learner may see. details and details_ar are stripped."""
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
        "details": strip_server_only(card.details or {}),
        "details_ar": strip_server_only(card.details_ar or {}),
    }
