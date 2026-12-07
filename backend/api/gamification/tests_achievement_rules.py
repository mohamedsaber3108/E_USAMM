"""P03-S2-T03: achievements as evidence rules."""

from django.contrib.auth import get_user_model
from django.test import TestCase

from api.admin_ai.models import FeatureFlag
from api.gamification.models import AchievementRule, Badge, UserBadge
from services import achievement_rules
from services.learning_events import emit

User = get_user_model()


def flag(key, on):
    FeatureFlag.objects.update_or_create(key=key, defaults={"enabled": on})


class RuleBase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="ar@t.com", password="pw-Strong-123!")
        self.badge = Badge.objects.create(
            title="Ten cards", description="d", icon="x", criteria_type="evidence_rule",
            criteria_value=1, xp_reward=0)
        self.rule = AchievementRule.objects.create(
            badge=self.badge, verb="answered", object_type="card", success_only=True, min_count=3)
        flag("learning_events", True)
        flag("achievement_rules", True)

    def answer(self, card, ok=True):
        return emit(self.user, "answered", "card", card, result={"success": ok})


class SwitchTests(RuleBase):
    def test_off_awards_nothing(self):
        flag("achievement_rules", False)
        for c in (1, 2, 3):
            self.answer(c)
        self.assertEqual(UserBadge.objects.count(), 0)
        self.assertEqual(achievement_rules.evaluate(self.user), [])

    def test_on_awards_at_threshold(self):
        self.answer(1)
        self.answer(2)
        self.assertEqual(UserBadge.objects.count(), 0)
        self.answer(3)
        self.assertEqual(UserBadge.objects.filter(user=self.user, badge=self.badge).count(), 1)


class RuleTests(RuleBase):
    def test_same_object_counts_once(self):
        for _ in range(5):
            self.answer(1)
        self.assertEqual(UserBadge.objects.count(), 0)

    def test_failed_answers_do_not_count(self):
        for c in (1, 2, 3):
            self.answer(c, ok=False)
        self.assertEqual(UserBadge.objects.count(), 0)

    def test_awarded_once(self):
        for c in (1, 2, 3, 4, 5):
            self.answer(c)
        self.assertEqual(UserBadge.objects.count(), 1)
        self.assertEqual(achievement_rules.evaluate(self.user), [])

    def test_other_learners_events_do_not_count(self):
        other = User.objects.create_user(email="o2@t.com", password="pw-Strong-123!")
        for c in (1, 2, 3):
            emit(other, "answered", "card", c, result={"success": True})
        self.assertEqual(UserBadge.objects.filter(user=self.user).count(), 0)
        self.assertEqual(UserBadge.objects.filter(user=other).count(), 1)

    def test_inactive_rule_or_badge_is_ignored(self):
        self.rule.active = False
        self.rule.save()
        for c in (1, 2, 3):
            self.answer(c)
        self.assertEqual(UserBadge.objects.count(), 0)

    def test_other_object_type_does_not_count(self):
        for c in (1, 2, 3):
            emit(self.user, "answered", "lesson", c, result={"success": True})
        self.assertEqual(UserBadge.objects.count(), 0)

    def test_failure_never_breaks_emit(self):
        from unittest import mock

        with mock.patch("services.achievement_rules._enabled", side_effect=RuntimeError("boom")):
            self.assertIsNotNone(self.answer(9))
