"""Seam after a graded v2 attempt (P14 T14). Not a model.

Two calls, both optional: the P02 concept-mastery service (weight
PRACTICE_MASTERY_WEIGHT, default 0.3) and the P03 learning-event writer.
Off unless PRACTICE_MASTERY_HOOK is on. A missing service or any fault is
logged and swallowed: grading never fails because of this hook.
Idempotent by attempt id: mastery ignores a repeated id, the event has a dedupe key.
"""

import logging

from django.conf import settings
from django.db import transaction

logger = logging.getLogger(__name__)

_ON = ("1", "true", "yes", "on")


def hook_enabled():
    return str(getattr(settings, "PRACTICE_MASTERY_HOOK", "0")).strip().lower() in _ON


def mastery_weight():
    try:
        return min(1.0, max(0.01, float(getattr(settings, "PRACTICE_MASTERY_WEIGHT", "0.3"))))
    except (TypeError, ValueError):
        return 0.3


def after_graded_attempt(user, attempt, instance):
    """Call once per stored attempt, inside the attempt's transaction. Returns what it did."""
    done = {"mastery": 0, "event": False}
    if not hook_enabled():
        return done
    template = instance.template
    score = float(attempt.score)
    try:
        from services import concept_mastery
    except ImportError:  # service absent: no-op
        concept_mastery = None
    if concept_mastery is not None:
        try:
            with transaction.atomic():
                for concept in template.concepts.all():
                    concept_mastery.record_attempt(
                        user, concept, f"pv2:{attempt.pk}", score,
                        confidence=attempt.confidence, weight=mastery_weight(),
                    )
                    done["mastery"] += 1
        except Exception:  # noqa: BLE001 - must never break grading
            logger.exception("practice v2: mastery hook failed")
            done["mastery"] = 0
    try:
        from services import learning_events
    except ImportError:
        return done
    try:
        event = learning_events.emit(
            user, "answered", "practice_instance", instance.pk,
            result={"score": score, "success": bool(attempt.correct)},
            dedupe_key=f"pv2:{user.pk}:{attempt.pk}",
        )
        done["event"] = event is not None
    except Exception:  # noqa: BLE001
        logger.exception("practice v2: event hook failed")
    return done
