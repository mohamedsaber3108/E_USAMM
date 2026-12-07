"""P14 T13: Elo ratings, item stats, calibration, and the daily drill with and without ratings."""

from datetime import timedelta
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.management import call_command
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import SimpleTestCase, TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from api.knowledge.models import Concept
from api.practice.models import ItemInstance, ItemStats, ItemTemplate, LearnerSkillRating, PracticeAttemptV2
from api.practice.pilot_templates import PILOT_TEMPLATES
from services import practice_rating as pr
from services.practice_validator import validate_template


def published(i, concepts=()):
    row = {k: v for k, v in PILOT_TEMPLATES[i].items() if k != "course_slug"}
    t = ItemTemplate(**row)
    t.validation_report = validate_template(t)
    t.status = "published"
    t.save()
    t.concepts.set(concepts)
    return t


class EloMathTests(SimpleTestCase):
    def test_equal_ratings_expect_half(self):
        self.assertAlmostEqual(pr.expected(1000, 1000), 0.5)

    def test_higher_rating_expects_more(self):
        self.assertGreater(pr.expected(1200, 1000), 0.5)
        self.assertLess(pr.expected(800, 1000), 0.5)

    def test_up_on_a_win_down_on_a_loss(self):
        self.assertGreater(pr.new_rating(1000, 0, 0.5, 1), 1000)
        self.assertLess(pr.new_rating(1000, 0, 0.5, 0), 1000)

    def test_k_decays_after_30_attempts(self):
        self.assertEqual(pr.k_for(0), 32)
        self.assertEqual(pr.k_for(29), 32)
        self.assertEqual(pr.k_for(30), 16)
        self.assertAlmostEqual(pr.new_rating(1000, 30, 0.5, 1) - 1000, 8)

    @override_settings(PRACTICE_ELO_K="x", PRACTICE_ELO_START="junk")
    def test_bad_settings_fall_back(self):
        self.assertEqual(pr.k_for(0), 32.0)
        self.assertEqual(pr.start_rating(), 1000.0)


class RecordAttemptTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(email="r@example.com", password="pw-not-real-123")
        self.c1 = Concept.objects.create(name_en="Loops")
        self.c2 = Concept.objects.create(name_en="Rates")
        self.tpl = published(0, [self.c1, self.c2])

    def test_win_raises_learner_and_lowers_item(self):
        self.assertEqual(pr.record_attempt(self.user, self.tpl, True), 2)
        for row in LearnerSkillRating.objects.filter(user=self.user):
            self.assertEqual((row.rating, row.attempts), (1016.0, 1))
        stats = ItemStats.objects.get(template=self.tpl)
        self.assertEqual((stats.rating, stats.rating_attempts), (984.0, 1))

    def test_loss_lowers_learner_and_raises_item(self):
        pr.record_attempt(self.user, self.tpl, False)
        self.assertEqual(LearnerSkillRating.objects.get(user=self.user, concept=self.c1).rating, 984.0)
        self.assertEqual(ItemStats.objects.get(template=self.tpl).rating, 1016.0)

    def test_template_without_concepts_changes_nothing(self):
        bare = published(1)
        self.assertEqual(pr.record_attempt(self.user, bare, True), 0)
        self.assertFalse(LearnerSkillRating.objects.exists())

    @override_settings(PRACTICE_ADAPTIVE="0")
    def test_off_writes_nothing(self):
        self.assertEqual(pr.record_attempt(self.user, self.tpl, True), 0)
        self.assertFalse(LearnerSkillRating.objects.exists() or ItemStats.objects.exists())

    def test_learner_rating_for_uses_only_known_concepts(self):
        self.assertEqual(pr.learner_rating_for({1: 1100.0, 2: 900.0}, [1, 2]), 1000.0)
        self.assertEqual(pr.learner_rating_for({1: 1100.0}, [1, 2]), 1100.0)
        self.assertIsNone(pr.learner_rating_for({}, [1]))


@override_settings(PRACTICE_V2_ENABLED=True)
class AttemptHookTests(TestCase):
    def setUp(self):
        cache.clear()
        self.user = get_user_model().objects.create_user(email="h@example.com", password="pw-not-real-123")
        self.c = APIClient()
        self.c.force_authenticate(self.user)
        self.concept = Concept.objects.create(name_en="Loops")
        numeric = next(i for i, r in enumerate(PILOT_TEMPLATES) if r["family"] == "numeric_calc")
        self.tpl = published(numeric, [self.concept])

    def inst(self):
        r = self.c.post("/api/v1/practice/v2/next/", {"template": self.tpl.code}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        return r.json()["id"]

    def attempt(self, iid, sub, key):
        return self.c.post(
            "/api/v1/practice/v2/instances/%d/attempt/" % iid, {"submission": sub}, format="json", HTTP_IDEMPOTENCY_KEY=key,
        )

    def test_only_the_first_attempt_of_an_instance_moves_ratings(self):
        iid = self.inst()
        bad = {"choice": 99} if self.tpl.family == "mcq_param" else {"value": "-12345.678"}
        self.assertEqual(self.attempt(iid, bad, "k1").status_code, 201)
        row = LearnerSkillRating.objects.get(user=self.user, concept=self.concept)
        self.assertEqual((row.attempts, row.rating < 1000), (1, True))
        self.assertEqual(self.attempt(iid, bad, "k2").status_code, 201)
        row.refresh_from_db()
        self.assertEqual(row.attempts, 1)

    def test_a_replay_does_not_count_twice(self):
        iid = self.inst()
        bad = {"choice": 99} if self.tpl.family == "mcq_param" else {"value": "-12345.678"}
        self.attempt(iid, bad, "same")
        self.attempt(iid, bad, "same")
        self.assertEqual(LearnerSkillRating.objects.get(user=self.user).attempts, 1)

    def test_a_rating_fault_does_not_break_grading(self):
        from unittest import mock

        iid = self.inst()
        bad = {"choice": 99} if self.tpl.family == "mcq_param" else {"value": "-12345.678"}
        with mock.patch("api.practice.views_v2.record_rating", side_effect=RuntimeError("boom")):
            self.assertEqual(self.attempt(iid, bad, "k9").status_code, 201)


class CalibrationTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(email="c@example.com", password="pw-not-real-123")
        self.tpl = published(0)

    def add(self, n, correct, hints=0, spent=1000):
        inst = ItemInstance.objects.create(template=self.tpl, user=self.user, attempt_no=n, answer_key={})
        PracticeAttemptV2.objects.create(
            user=self.user, instance=inst, correct=correct, hints_used=hints, time_spent_ms=spent, idempotency_key="a%d" % n,
        )
        PracticeAttemptV2.objects.create(user=self.user, instance=inst, idempotency_key="state:%d" % inst.pk, hints_used=3)

    def snapshot(self):
        s = ItemStats.objects.get(template=self.tpl)
        return (s.attempts, s.p_correct, s.hint_rate, s.avg_time_ms, s.needs_review)

    def test_numbers_and_state_rows_are_skipped(self):
        for n in range(1, 5):
            self.add(n, n <= 3, hints=1 if n == 1 else 0, spent=2000 if n < 3 else 0)
        out = pr.calibrate(min_attempts=100)
        self.assertEqual(out["flagged"], 0)
        self.assertEqual(self.snapshot(), (4, 0.75, 0.25, 2000, False))

    def test_idempotent(self):
        for n in range(1, 6):
            self.add(n, n % 2 == 0)
        pr.calibrate(min_attempts=3)
        first = self.snapshot()
        pr.calibrate(min_attempts=3)
        self.assertEqual(self.snapshot(), first)

    def test_flags_extremes_but_never_retires(self):
        for n in range(1, 6):
            self.add(n, False)
        out = pr.calibrate(min_attempts=5)
        self.assertEqual(out["flagged"], 1)
        self.assertTrue(ItemStats.objects.get(template=self.tpl).needs_review)
        self.tpl.refresh_from_db()
        self.assertEqual(self.tpl.status, "published")

    def test_not_flagged_below_the_minimum(self):
        for n in range(1, 4):
            self.add(n, False)
        pr.calibrate(min_attempts=20)
        self.assertFalse(ItemStats.objects.get(template=self.tpl).needs_review)

    def test_command_runs(self):
        out = StringIO()
        call_command("calibrate_practice_items", stdout=out)
        self.assertIn("calibrated 1 templates", out.getvalue())


@override_settings(PRACTICE_V2_ENABLED=True)
class DailyDrillWithRatingsTests(TestCase):
    URL = "/api/v1/practice/v2/daily/"

    def setUp(self):
        cache.clear()
        self.user = get_user_model().objects.create_user(email="d2@example.com", password="pw-not-real-123")
        self.c = APIClient()
        self.c.force_authenticate(self.user)
        self.concept = Concept.objects.create(name_en="Rates")
        self.easy = published(0, [self.concept])
        self.hard = published(1, [self.concept])
        ItemStats.objects.create(template=self.easy, rating=700.0)
        ItemStats.objects.create(template=self.hard, rating=1400.0)

    def reasons(self):
        with override_settings(PRACTICE_DAILY_DRILL_SIZE="20", PRACTICE_NO_REPEAT_WINDOW="0"):
            return {i["code"]: i["reason"] for i in self.c.get(self.URL).json()["items"]}

    def order(self):
        with override_settings(PRACTICE_DAILY_DRILL_SIZE="3", PRACTICE_NO_REPEAT_WINDOW="0"):
            return [i["code"] for i in self.c.get(self.URL).json()["items"]]

    def test_without_a_rating_every_item_uses_the_fallback(self):
        self.assertEqual(set(self.reasons().values()), {"new"})

    def test_with_a_rating_the_item_nearest_the_target_comes_first(self):
        # learner 1000 vs easy 700: p=0.85; vs hard 1400: p=0.09. easy is near 0.78; hard is far.
        LearnerSkillRating.objects.create(user=self.user, concept=self.concept, rating=1000.0, attempts=5)
        order = self.order()
        self.assertEqual(order[0], self.easy.code)
        self.assertLess(order.index(self.easy.code), order.index(self.hard.code))

    def test_a_strong_learner_is_pointed_at_the_harder_item(self):
        LearnerSkillRating.objects.create(user=self.user, concept=self.concept, rating=1500.0, attempts=40)
        # vs hard 1400: p=0.64; vs easy 700: p=0.99. hard is nearer 0.78.
        self.assertEqual(self.order()[0], self.hard.code)

    def test_item_without_concept_uses_the_fallback_next_to_rated_items(self):
        self.none = published(2)  # no concept: no rating, so the recent-attempts estimate (new = 0.78)
        LearnerSkillRating.objects.create(user=self.user, concept=self.concept, rating=1000.0, attempts=5)
        self.assertIn(self.none.code, self.order())
        self.assertEqual(self.reasons()[self.none.code], "new")

    @override_settings(PRACTICE_ADAPTIVE="0")
    def test_flag_off_ignores_ratings(self):
        LearnerSkillRating.objects.create(user=self.user, concept=self.concept, rating=1500.0, attempts=40)
        self.assertEqual(set(self.reasons().values()), {"new"})

    def test_done_items_stay_first_while_ratings_move(self):
        self.none = published(2)
        LearnerSkillRating.objects.create(user=self.user, concept=self.concept, rating=1000.0, attempts=5)
        first = self.order()
        inst = ItemInstance.objects.create(template=self.none, user=self.user, attempt_no=1, answer_key={})
        PracticeAttemptV2.objects.create(user=self.user, instance=inst, correct=True, idempotency_key="z1")
        with override_settings(PRACTICE_DAILY_DRILL_SIZE="3", PRACTICE_NO_REPEAT_WINDOW="0"):
            body = self.c.get(self.URL).json()
        self.assertEqual(body["items"][0]["code"], self.none.code)
        self.assertTrue(body["items"][0]["done"])
        self.assertEqual(len(body["items"]), 3)
        self.assertEqual(len({i["code"] for i in body["items"]}), 3)

    def test_response_has_no_rating_numbers(self):
        LearnerSkillRating.objects.create(user=self.user, concept=self.concept, rating=1234.0, attempts=5)
        text = self.c.get(self.URL).content.decode()
        for bad in ("1234", "rating", "p_correct", "answer_key"):
            self.assertNotIn(bad, text)


class MigrationTests(TestCase):
    def test_0007_is_additive_and_depends_on_0006(self):
        executor = MigrationExecutor(connection)
        mig = executor.loader.get_migration("practice", "0007_learner_rating_item_stats")
        self.assertIn(("practice", "0006_practice_attempt_v2"), mig.dependencies)
        self.assertEqual({type(op).__name__ for op in mig.operations}, {"CreateModel"})
