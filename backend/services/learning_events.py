"""Write learning events (ADR-P03-001).

emit() is the only write path. It never raises into the caller and does nothing
while the `learning_events` flag is off.

Callers that want "only after the main write commits" wrap the call in
transaction.on_commit(); emit() itself writes at once (inside a savepoint).

context and result accept only the allow-listed keys below. A value must be a
bool, a finite number, a UUID, or a short token string (letters, digits and
_ . : - only, so a sentence cannot pass). Nested dicts, lists, None and long
or spaced strings are refused. The "session" key must be a learning-session UUID
(never the Django session key).

A dedupe_key must contain the actor id as a whole segment (for example
"done:<actor.pk>:lesson5"); emit() refuses it otherwise. Callers pass
request.user as actor.
"""

import logging
import math
import re
import uuid

from django.db import IntegrityError, transaction

logger = logging.getLogger(__name__)

ALLOWED_KEYS = frozenset({
    "course", "lesson", "card", "concept", "session", "seed", "difficulty",
    "score", "success", "duration_sec", "hint_level", "rating",
    "source", "h5p_package_id", "verb_id", "score_scaled",  # P27-01, used by the self_reported verb
})
VERBS = frozenset({
    "attempted", "answered", "completed", "mastered", "reviewed", "hinted",
    "asked_ai", "started_sim", "decided",
    # P27-01: learner-reported outside evidence (H5P xAPI). It must never feed mastery, BKT, FSRS, XP,
    # certificates or gating; only the doer KPI may read it (tests_p27_flags.py checks this).
    "self_reported",
})

MAX_TOKEN_LEN = 32  # enum strings; a UUID in text form (36) is also allowed
MAX_NUMBER = 2 ** 53
_TOKEN = re.compile(r"^[A-Za-z0-9_.:\-]+$")
_UUID_TEXT = re.compile(
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
)
MAX_OBJECT_TYPE_LEN = 40
MAX_OBJECT_ID_LEN = 64
MAX_DEDUPE_KEY_LEN = 100


class InvalidEventData(ValueError):
    """Raised by validate_payload(); emit() catches it."""


def _clean_value(key, value):
    if key == "session":
        # Must be a learning-session UUID (hyphenated text or uuid.UUID), never
        # request.session.session_key (32 chars, no hyphens).
        if isinstance(value, uuid.UUID):
            return str(value)
        if isinstance(value, str) and _UUID_TEXT.match(value):
            return value
        raise InvalidEventData("session: must be a UUID")
    if isinstance(value, bool):
        return value
    if isinstance(value, uuid.UUID):
        return str(value)
    if isinstance(value, (int, float)):
        if isinstance(value, float) and not math.isfinite(value):
            raise InvalidEventData(f"{key}: number is not finite")
        if abs(value) > MAX_NUMBER:
            raise InvalidEventData(f"{key}: number too large")
        return value
    if isinstance(value, str):
        if _UUID_TEXT.match(value):
            return value
        if len(value) <= MAX_TOKEN_LEN and _TOKEN.match(value):
            return value
        raise InvalidEventData(f"{key}: string is not a short token")
    raise InvalidEventData(f"{key}: type {type(value).__name__} not allowed")


def validate_payload(payload):
    """Return a clean copy of a context or result dict, or raise InvalidEventData."""
    if payload is None:
        return {}
    if not isinstance(payload, dict):
        raise InvalidEventData("payload must be a dict")
    clean = {}
    for key, value in payload.items():
        if key not in ALLOWED_KEYS:
            raise InvalidEventData(f"key not allowed: {str(key)[:40]!r}")
        clean[key] = _clean_value(key, value)
    return clean


def _token_field(name, value, max_len):
    if isinstance(value, uuid.UUID):
        value = str(value)
    elif isinstance(value, int) and not isinstance(value, bool):
        value = str(value)
    if not isinstance(value, str) or not value or len(value) > max_len:
        raise InvalidEventData(f"{name}: bad value")
    if not _TOKEN.match(value):
        raise InvalidEventData(f"{name}: bad characters")
    return value


def _enabled():
    from api.admin_ai.flags import is_enabled

    return is_enabled("learning_events")


def emit_many(actor, events):
    """Record several events with ONE flag check (one query while the flag is off).

    events is a list of dicts holding the emit() arguments after actor. Never raises.
    """
    try:
        if not events or not _enabled():
            return []
        return [emit(actor, flag_checked=True, **e) for e in events]
    except Exception as exc:  # noqa: BLE001 - never break the caller
        logger.warning("learning events not stored: reason=%s", type(exc).__name__)
        return []


def emit(actor, verb, object_type, object_id, context=None, result=None,
         dedupe_key=None, timestamp=None, flag_checked=False):
    """Record one event. Returns the LearningEvent, or None if nothing was written.

    None means: flag off, bad input, duplicate dedupe_key, or a storage error.
    Never raises. A failure is logged with the verb and object type only.
    flag_checked=True skips the flag lookup (used by emit_many).
    """
    try:
        if not flag_checked and not _enabled():
            return None
        from api.analytics.models import LearningEvent

        if verb not in VERBS:
            raise InvalidEventData("unknown verb")
        if actor is None or getattr(actor, "pk", None) is None:
            raise InvalidEventData("actor required")
        fields = {
            "actor": actor,
            "verb": verb,
            "object_type": _token_field("object_type", object_type, MAX_OBJECT_TYPE_LEN),
            "object_id": _token_field("object_id", object_id, MAX_OBJECT_ID_LEN),
            "context": validate_payload(context),
            "result": validate_payload(result),
        }
        if timestamp is not None:
            fields["timestamp"] = timestamp
        if dedupe_key is not None:
            fields["dedupe_key"] = _token_field("dedupe_key", dedupe_key, MAX_DEDUPE_KEY_LEN)
            # The key must carry the actor id as a whole segment, so one
            # learner's key cannot block another learner's event.
            if not re.search(
                r"(?<![A-Za-z0-9])" + re.escape(str(actor.pk)) + r"(?![A-Za-z0-9])",
                fields["dedupe_key"],
            ):
                raise InvalidEventData("dedupe_key: must contain the actor id")
            if LearningEvent.objects.filter(dedupe_key=fields["dedupe_key"]).exists():
                return None
        try:
            with transaction.atomic():  # savepoint: a clash must not poison the caller's transaction
                event = LearningEvent.objects.create(**fields)
        except IntegrityError:
            return None  # lost a race on dedupe_key
        # P03-S2-T03: badge rules read the stored events. No-op while its flag is off.
        from services import achievement_rules

        achievement_rules.evaluate(actor, verb)
        return event
    except Exception as exc:  # noqa: BLE001 - emit must never break the caller
        logger.warning(
            "learning event not stored: verb=%s object_type=%s reason=%s",
            verb if isinstance(verb, str) and len(verb) <= 20 else "?",
            object_type if isinstance(object_type, str) and len(object_type) <= 40 else "?",
            type(exc).__name__,
        )
        return None
