"""P27-05: doer-effect KPI. Share of learner activity that is doing, not reading.

    ratio = doing / (doing + reading)       always between 0 and 1, None when both are 0

doing   = distinct (learner, card) pairs with a graded attempt on a quiz card, an action card
          or a practice card (phase "practice"), plus finished interactive beats, plus
          self-reported outside activity (H5P).
          No double count: a learner's beats on a card where that learner already has a
          counted graded attempt are dropped (same activity). Retries count once. On a
          card without a graded attempt, each finished beat counts once.
reading = completed knowledge cards.

Self-reported events are counted as doing and also returned on their own
(``self_reported``) so staff can see how much of the number is unverified. This is the
only reader allowed to name the ``self_reported`` verb. Nothing here feeds mastery, XP,
certificates or gating.

Read only. Switch: DOER_KPI_ENABLED (off = every writer of this KPI does nothing).
Threshold: settings.DOER_RATIO_THRESHOLD (default 0.5, TODO owner).
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from django.conf import settings
from django.db.models import Q

from services.p27_flags import flag_on

DOING_CARD_TYPES = ("quiz", "action")
PRACTICE_PHASE = "practice"  # Card.phase value; a practice card of any card_type counts as a doing card
DEFAULT_THRESHOLD = 0.5


def enabled() -> bool:
    return flag_on("DOER_KPI_ENABLED")


def threshold() -> float:
    value = getattr(settings, "DOER_RATIO_THRESHOLD", DEFAULT_THRESHOLD)
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 1:
        return DEFAULT_THRESHOLD
    return float(value)


def ratio(doing: int, reading: int) -> Optional[float]:
    """doing / (doing + reading), rounded to 4 places. None when there is no activity at all."""
    total = doing + reading
    if total <= 0:
        return None
    return round(doing / total, 4)


def is_low(value: Optional[float]) -> bool:
    return value is not None and value < threshold()


def _measure(cards, course_id=None) -> Dict[str, Any]:
    from api.analytics.models import LearningEvent
    from api.courses.models import CardAttempt, CardBeatProgress, CardProgress

    graded = Q(is_correct__isnull=False) | Q(score__isnull=False)
    doing_cards = cards.filter(Q(card_type__in=DOING_CARD_TYPES) | Q(phase=PRACTICE_PHASE))
    attempted_pairs = set(
        CardAttempt.objects.filter(graded, card__in=doing_cards).values_list("enrollment_id", "card_id").distinct()
    )
    attempted = len(attempted_pairs)
    # No double count: a beat on a (learner, card) that already has a graded attempt is the same activity.
    beats = sum(
        1
        for pair in CardBeatProgress.objects.filter(card__in=cards).values_list("enrollment_id", "card_id")
        if pair not in attempted_pairs
    )
    self_reported = 0
    if course_id is not None:
        self_reported = LearningEvent.objects.filter(verb="self_reported", context__course=course_id).count()
    reading = CardProgress.objects.filter(card__in=cards.filter(card_type="knowledge"), is_completed=True).count()
    doing = attempted + beats + self_reported
    value = ratio(doing, reading)
    return {
        "doing": doing,
        "reading": reading,
        "self_reported": self_reported,
        "ratio": value,
        "low": is_low(value),
    }


def course_kpi(course) -> Dict[str, Any]:
    """Doer numbers for one course. Reads the database, writes nothing. Works even when the flag is off."""
    return _measure(course.cards.filter(is_active=True), course_id=course.pk)


def lesson_kpi(lesson) -> Dict[str, Any]:
    """Doer numbers for one lesson. Self-reported events carry a course, not a lesson, so they are 0 here."""
    return _measure(lesson.cards.filter(is_active=True))
