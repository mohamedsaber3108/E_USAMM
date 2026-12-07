"""Achievements as evidence rules (P03-S2-T03).

An AchievementRule says: "this many distinct objects with this verb (and
object type, and success) earns this badge". evaluate() reads the learner's
LearningEvent rows, so a rule can only fire on a fact the server recorded.

Kill switch: the `achievement_rules` flag (default off). While off, evaluate()
does nothing. Called from services.learning_events.emit() after an event is
stored; it never raises into the caller. Awarding goes through
GamificationService.award_badge, which refuses a second award.
"""

import logging

from django.db import transaction

logger = logging.getLogger(__name__)


def _enabled():
    from api.admin_ai.flags import is_enabled

    return is_enabled("achievement_rules")


def evaluate(user, verb=None):
    """Award every badge whose rule the learner now meets. Returns badge ids awarded."""
    try:
        if not _enabled():
            return []
        from api.analytics.models import LearningEvent
        from api.gamification.models import AchievementRule, UserBadge
        from services.gamification_service import get_gamification_service

        rules = AchievementRule.objects.filter(active=True, badge__active=True)
        if verb:
            rules = rules.filter(verb=verb)
        earned = set(UserBadge.objects.filter(user=user).values_list("badge_id", flat=True))
        awarded = []
        for rule in rules.select_related("badge"):
            if rule.badge_id in earned or rule.badge_id in awarded:
                continue
            events = LearningEvent.objects.filter(actor=user, verb=rule.verb)
            if rule.object_type:
                events = events.filter(object_type=rule.object_type)
            if rule.success_only:
                events = events.filter(result__success=True)
            if events.values("object_type", "object_id").distinct().count() < rule.min_count:
                continue
            with transaction.atomic():  # savepoint: a failure must not poison the caller's transaction
                result = get_gamification_service().award_badge(user, rule.badge)
            if result.get("success"):
                awarded.append(rule.badge_id)
        return awarded
    except Exception as exc:  # noqa: BLE001 - must never break the learner's action
        logger.warning("achievement rules not evaluated: reason=%s", type(exc).__name__)
        return []
