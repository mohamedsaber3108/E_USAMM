"""Adaptive daily drill endpoint (GET /api/v1/practice/v2/daily/)."""

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from api.practice.models import ItemInstance, ItemTemplate, PracticeAttemptV2
from api.practice.pilot_templates import PILOT_TEMPLATES
from services.practice_validator import validate_template

URL = "/api/v1/practice/v2/daily/"


def published(i):
    row = {k: v for k, v in PILOT_TEMPLATES[i].items() if k != "course_slug"}
    t = ItemTemplate(**row)
    t.validation_report = validate_template(t)
    t.status = "published"
    t.save()
    return t


@override_settings(PRACTICE_V2_ENABLED=True)
class DailyDrillTests(TestCase):
    def setUp(self):
        cache.clear()
        User = get_user_model()
        self.me = User.objects.create_user(email="d@example.com", password="pw-not-real-123")
        self.other = User.objects.create_user(email="o@example.com", password="pw-not-real-123")
        self.c = APIClient()
        self.c.force_authenticate(self.me)
        self.tpls = [published(i) for i in range(8)]

    def attempt(self, tpl, correct, user=None, days_ago=0, n=1):
        inst = ItemInstance.objects.create(template=tpl, user=user or self.me, attempt_no=n, answer_key={})
        a = PracticeAttemptV2.objects.create(
            user=user or self.me, instance=inst, correct=correct, idempotency_key="k-%s-%s" % (tpl.pk, n),
        )
        PracticeAttemptV2.objects.filter(pk=a.pk).update(created_at=timezone.now() - timedelta(days=days_ago, minutes=1))
        return a

    def test_flag_off_404_and_anonymous_refused(self):
        with override_settings(PRACTICE_V2_ENABLED=False):
            self.assertEqual(self.c.get(URL).status_code, 404)
        self.assertIn(APIClient().get(URL).status_code, (401, 403))
        self.assertIn(APIClient().post(URL, {}, format="json").status_code, (401, 403))

    def test_default_size_is_five_and_setting_changes_it(self):
        body = self.c.get(URL).json()
        self.assertEqual((len(body["items"]), body["size"], body["completed"]), (5, 5, 0))
        with override_settings(PRACTICE_DAILY_DRILL_SIZE="3"):
            self.assertEqual(len(self.c.get(URL).json()["items"]), 3)
        with override_settings(PRACTICE_DAILY_DRILL_SIZE="junk"):
            self.assertEqual(len(self.c.get(URL).json()["items"]), 5)

    def test_items_are_distinct_published_and_carry_no_key(self):
        ItemTemplate.objects.create(code="draft-one", family="numeric_calc", title="D", stem="x")
        items = self.c.get(URL).json()["items"]
        codes = [i["code"] for i in items]
        self.assertEqual(len(set(codes)), len(codes))
        self.assertNotIn("draft-one", codes)
        self.assertEqual(set(items[0]), {"code", "family", "estimated_seconds", "title", "reason", "done"})
        self.assertTrue(all(i["reason"] == "new" for i in items))

    def test_recent_results_steer_the_pick(self):
        # Many misses on one template, hits on another: the missed one is in the 'needs practice' state.
        weak, strong = self.tpls[0], self.tpls[1]
        for n in range(1, 6):
            self.attempt(weak, False, days_ago=2, n=n)
            self.attempt(strong, True, days_ago=2, n=n)
        with override_settings(PRACTICE_DAILY_DRILL_SIZE="20", PRACTICE_NO_REPEAT_WINDOW="0"):
            items = self.c.get(URL).json()["items"]
        order = [i["code"] for i in items]
        reasons = {i["code"]: i["reason"] for i in items}
        self.assertEqual(reasons[weak.code], "needs_practice")
        self.assertEqual(reasons[strong.code], "stretch")
        # the extremes are not the first pick: something nearer the target comes first
        self.assertNotIn(order[0], (weak.code, strong.code))

    def test_recent_templates_are_skipped(self):
        for n, t in enumerate(self.tpls[:5], start=1):
            self.attempt(t, True, days_ago=1, n=n)
        with override_settings(PRACTICE_DAILY_DRILL_SIZE="3"):
            codes = [i["code"] for i in self.c.get(URL).json()["items"]]
        self.assertTrue(set(codes).isdisjoint({t.code for t in self.tpls[:5]}))

    def test_other_learners_history_is_ignored(self):
        for n in range(1, 6):
            self.attempt(self.tpls[0], False, user=self.other, days_ago=2, n=n)
        with override_settings(PRACTICE_DAILY_DRILL_SIZE="20", PRACTICE_NO_REPEAT_WINDOW="0"):
            items = self.c.get(URL).json()["items"]
        self.assertTrue(all(i["reason"] == "new" for i in items))

    def test_list_is_stable_during_the_day_and_done_is_marked(self):
        first = self.c.get(URL).json()["items"]
        target = ItemTemplate.objects.get(code=first[0]["code"])
        self.attempt(target, True, days_ago=0)
        second = self.c.get(URL).json()
        self.assertEqual([i["code"] for i in second["items"]], [i["code"] for i in first])
        self.assertEqual(second["completed"], 1)
        self.assertTrue(second["items"][0]["done"])

    def test_state_rows_are_not_counted_as_attempts(self):
        inst = ItemInstance.objects.create(template=self.tpls[0], user=self.me, attempt_no=1, answer_key={})
        row = PracticeAttemptV2.objects.create(user=self.me, instance=inst, idempotency_key="state:%d" % inst.pk, hints_used=2)
        PracticeAttemptV2.objects.filter(pk=row.pk).update(created_at=timezone.now() - timedelta(days=2))
        with override_settings(PRACTICE_DAILY_DRILL_SIZE="20", PRACTICE_NO_REPEAT_WINDOW="0"):
            items = self.c.get(URL).json()["items"]
        self.assertTrue(all(i["reason"] == "new" for i in items))

    def test_a_reveal_counts_as_a_miss(self):
        inst = ItemInstance.objects.create(template=self.tpls[0], user=self.me, attempt_no=1, answer_key={})
        row = PracticeAttemptV2.objects.create(
            user=self.me, instance=inst, idempotency_key="state:%d" % inst.pk, revealed_solution=True,
        )
        PracticeAttemptV2.objects.filter(pk=row.pk).update(created_at=timezone.now() - timedelta(days=2))
        with override_settings(PRACTICE_DAILY_DRILL_SIZE="20", PRACTICE_NO_REPEAT_WINDOW="0"):
            reasons = {i["code"]: i["reason"] for i in self.c.get(URL).json()["items"]}
        self.assertEqual(reasons[self.tpls[0].code], "needs_practice")
