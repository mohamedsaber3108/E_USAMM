from io import StringIO

from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase

from api.gamification.models import XPRule
from services.gamification_service import XP_REWARDS


def seed():
    call_command("seed_xp_rules", stdout=StringIO())


class XPRuleSeedTests(TestCase):
    def test_seed_equals_xp_rewards(self):
        seed()
        for verb, xp in XP_REWARDS.items():
            self.assertEqual(XPRule.lookup(verb, {}).xp, xp, verb)

    def test_seed_equals_card_xp_map(self):
        # Values copied from CardActionView._complete xp_map (api/courses/views.py).
        expected = {
            ("knowledge", None): 10,
            ("quiz", True): 20,
            ("quiz", False): 10,
            ("action", None): 15,
            ("discussion", None): 15,
            ("power", None): 5,
            ("practice", None): 12,
            ("challenge", True): 30,
            ("challenge", False): 20,
        }
        seed()
        for (card_type, correct), xp in expected.items():
            cond = {"card_type": card_type}
            if correct is not None:
                cond["correct"] = correct
            self.assertEqual(XPRule.lookup("legacy_card_complete", cond).xp, xp)
        self.assertEqual(XPRule.objects.count(), len(XP_REWARDS) + len(expected))

    def test_seed_twice_same_rows(self):
        seed()
        first = list(XPRule.objects.values_list("id", "verb", "conditions_hash", "xp"))
        seed()
        self.assertEqual(
            first, list(XPRule.objects.values_list("id", "verb", "conditions_hash", "xp"))
        )

    def test_seed_keeps_admin_edit(self):
        seed()
        rule = XPRule.lookup("daily_login", {})
        rule.xp = 7
        rule.save()
        seed()
        self.assertEqual(XPRule.objects.get(pk=rule.pk).xp, 7)


class XPRuleModelTests(TestCase):
    def test_duplicate_verb_conditions_refused(self):
        XPRule.objects.create(verb="v", conditions={"card_type": "quiz", "correct": True}, xp=1)
        with self.assertRaises(IntegrityError), transaction.atomic():
            XPRule.objects.create(
                verb="v", conditions={"correct": True, "card_type": "quiz"}, xp=2
            )

    def test_same_verb_different_conditions_allowed(self):
        XPRule.objects.create(verb="v", conditions={}, xp=1)
        XPRule.objects.create(verb="v", conditions={"card_type": "quiz"}, xp=2)
        self.assertEqual(XPRule.objects.count(), 2)

    def test_inactive_rule_ignored_by_lookup(self):
        XPRule.objects.create(verb="v", conditions={}, xp=1, active=False)
        self.assertIsNone(XPRule.lookup("v", {}))

    def test_unknown_condition_key_refused(self):
        with self.assertRaises(ValidationError):
            XPRule.objects.create(verb="v", conditions={"bogus": 1}, xp=1)
