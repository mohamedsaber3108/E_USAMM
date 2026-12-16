"""J02 / P27-02: spaced review queue. Scheduler maths, seeding, today, rate, cap, own-rows-only, flag off."""

from datetime import datetime, timedelta, timezone as dt_timezone
from pathlib import Path
from unittest import mock

from django.contrib.auth import get_user_model
from django.db import connection
from django.test import SimpleTestCase, override_settings
from django.test.utils import CaptureQueriesContext
from rest_framework.test import APIClient

from api.admin_ai.models import FeatureFlag
from api.billing.models import EntitlementOverride, FeatureDefinition
from api.billing.seed_registry import seed_registry
from api.courses.models import Course, CourseEnrollment
from api.courses.tests_journey_service import JourneyServiceBase
from api.learning.models import ReviewItem, ReviewLog
from services import fsrs_scheduler, learner_data_registry, review_seed

User = get_user_model()
BACKEND = Path(__file__).resolve().parents[2]
NOW = datetime(2026, 1, 10, 9, 0, tzinfo=dt_timezone.utc)
TODAY = "/api/v1/learning/review/today/"
SEED = "/api/v1/learning/review/seed/"


def rate_url(item):
    return f"/api/v1/learning/review/{item.id}/rate/"


class SchedulerTests(SimpleTestCase):
    def test_first_good_moves_ten_minutes_then_review_state_in_days(self):
        first = fsrs_scheduler.review(fsrs_scheduler.new_state(NOW), 3, NOW)
        self.assertEqual(first["due"], NOW + timedelta(minutes=10))
        second = fsrs_scheduler.review(first, 3, first["due"])
        self.assertEqual(second["state"], 2)  # Review
        self.assertGreaterEqual(second["due"] - first["due"], timedelta(days=1))

    def test_same_input_gives_the_same_date(self):
        a = fsrs_scheduler.review(fsrs_scheduler.new_state(NOW), 4, NOW)
        b = fsrs_scheduler.review(fsrs_scheduler.new_state(NOW), 4, NOW)
        self.assertEqual(a, b)

    def test_again_is_sooner_than_good_and_easy_is_later_than_good(self):
        base = fsrs_scheduler.review(fsrs_scheduler.review(fsrs_scheduler.new_state(NOW), 3, NOW), 3, NOW + timedelta(minutes=10))
        at = base["due"]
        due = {r: fsrs_scheduler.review(base, r, at)["due"] for r in (1, 3, 4)}
        self.assertLess(due[1], due[3])
        self.assertLess(due[3], due[4])

    def test_bad_rating_is_refused(self):
        for bad in (0, 5, "3", None, True, 2.5):
            with self.assertRaises(ValueError):
                fsrs_scheduler.review(fsrs_scheduler.new_state(NOW), bad, NOW)

    def test_naive_datetime_is_read_as_utc(self):
        state = fsrs_scheduler.new_state(NOW.replace(tzinfo=None))
        out = fsrs_scheduler.review(state, 3, NOW.replace(tzinfo=None))
        self.assertEqual(out["due"], NOW + timedelta(minutes=10))

    def test_only_the_scheduler_module_imports_fsrs(self):
        hits = []
        for path in BACKEND.rglob("*.py"):
            if ".venv" in path.parts or path.name == "fsrs_scheduler.py":
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            if "\nimport fsrs" in text or "\nfrom fsrs" in text:
                hits.append(str(path))
        self.assertEqual(hits, [])


class ReviewBase(JourneyServiceBase):
    def setUp(self):
        super().setUp()
        self.enterContext(override_settings(
            REVIEW_QUEUE_ENABLED=True, REVIEW_QUEUE_COURSES=[self.course.slug], REVIEW_ITEMS_PER_DAY=10,
        ))
        self.client = APIClient()
        self.client.force_authenticate(self.learner)

    def seed(self, *cards, at=NOW):
        for card in cards:
            self.done(card, correct=True)
        return review_seed.seed_for_user(self.learner, now=at)

    def clock(self, at=NOW):
        return mock.patch("api.learning.views_review.timezone.now", return_value=at)

    def other(self):
        user = User.objects.create_user(email="o@t.com", password="Str0ng-Test-Pass!42")
        CourseEnrollment.objects.create(user=user, course=self.course)
        client = APIClient()
        client.force_authenticate(user)
        return user, client


class SeedTests(ReviewBase):
    def test_seed_makes_rows_for_correct_cards_only_and_twice_adds_nothing(self):
        self.done(self.a1, correct=False)
        self.assertEqual(self.seed(self.a2, self.b1), 2)
        self.assertEqual(ReviewItem.objects.filter(user=self.learner).count(), 2)
        self.assertFalse(ReviewItem.objects.filter(source_id=self.a1.id).exists())
        self.assertEqual(review_seed.seed_for_user(self.learner, now=NOW), 0)
        self.assertEqual(ReviewItem.objects.count(), 2)

    def test_seed_skips_a_course_that_is_not_allowed(self):
        with override_settings(REVIEW_QUEUE_COURSES=[]):  # flag on + empty list = nobody
            self.assertEqual(self.seed(self.a2), 0)
        with override_settings(REVIEW_QUEUE_COURSES=["other-slug"]):
            self.assertEqual(review_seed.seed_for_user(self.learner, now=NOW), 0)
        self.assertEqual(ReviewItem.objects.count(), 0)

    def test_seed_uses_only_the_learners_own_progress(self):
        user, _ = self.other()
        self.seed(self.a2)
        self.assertEqual(ReviewItem.objects.filter(user=user).count(), 0)
        self.assertEqual(review_seed.seed_for_user(user, now=NOW), 0)

    def test_seed_endpoint_is_idempotent(self):
        self.done(self.a2, correct=True)
        self.assertEqual(self.client.post(SEED).json(), {"seeded": 1})
        self.assertEqual(self.client.post(SEED).json(), {"seeded": 0})
        self.assertEqual(ReviewItem.objects.count(), 1)


class FlagTests(ReviewBase):
    def test_flag_off_is_404_and_anonymous_is_401(self):
        self.seed(self.a2)
        item = ReviewItem.objects.get()
        with override_settings(REVIEW_QUEUE_ENABLED=False):
            self.assertEqual(self.client.get(TODAY).status_code, 404)
            self.assertEqual(self.client.post(SEED).status_code, 404)
            self.assertEqual(self.client.post(rate_url(item), {"rating": 3}, format="json").status_code, 404)
            anon = APIClient()
            self.assertEqual(anon.get(TODAY).status_code, 401)  # never learns the flag state
        self.assertEqual(ReviewLog.objects.count(), 0)

    def test_flag_on_with_course_not_listed_shows_nothing_and_cannot_rate(self):
        self.seed(self.a2)
        item = ReviewItem.objects.get()
        with override_settings(REVIEW_QUEUE_COURSES=[]), self.clock(NOW + timedelta(hours=1)):
            self.assertEqual(self.client.get(TODAY).json()["items"], [])
            self.assertEqual(self.client.post(rate_url(item), {"rating": 3}, format="json").status_code, 404)


class TodayTests(ReviewBase):
    def test_lists_due_items_with_titles_and_no_answer_data(self):
        self.seed(self.a2)
        with self.clock(NOW):
            body = self.client.get(TODAY).json()
        self.assertEqual(len(body["items"]), 1)
        got = body["items"][0]
        self.assertEqual(got["title"], "a2")
        self.assertEqual(got["course"], self.course.slug)
        self.assertEqual(
            set(got), {"id", "source_type", "source_id", "title", "course", "due_at", "state", "reps"}
        )

    def test_today_is_read_only(self):
        self.seed(self.a2)
        before = (ReviewItem.objects.count(), ReviewLog.objects.count())
        with self.clock(NOW):
            self.client.get(TODAY)
        self.assertEqual((ReviewItem.objects.count(), ReviewLog.objects.count()), before)

    def test_not_yet_due_and_suspended_items_are_hidden(self):
        self.seed(self.a2, self.b1, self.b2)
        ReviewItem.objects.filter(source_id=self.b1.id).update(due_at=NOW + timedelta(days=2))
        ReviewItem.objects.filter(source_id=self.b2.id).update(suspended=True)
        with self.clock(NOW + timedelta(minutes=1)):
            items = self.client.get(TODAY).json()["items"]
        self.assertEqual([i["source_id"] for i in items], [self.a2.id])

    def test_limit_setting_caps_the_list(self):
        self.seed(self.a1, self.a2, self.b1, self.b2)
        with override_settings(REVIEW_ITEMS_PER_DAY=3), self.clock(NOW + timedelta(minutes=1)):
            body = self.client.get(TODAY).json()
        self.assertEqual((body["limit"], len(body["items"])), (3, 3))

    def test_bad_limit_setting_falls_back_to_ten(self):
        self.seed(self.a2)
        for bad in (0, -1, "5", None, True):
            with override_settings(REVIEW_ITEMS_PER_DAY=bad), self.clock(NOW + timedelta(minutes=1)):
                self.assertEqual(self.client.get(TODAY).json()["limit"], 10)

    def test_courses_are_interleaved(self):
        second = Course.objects.create(
            title="Second", slug="second-course", description="d", category=self.course.category,
            difficulty="beginner", duration_hours=1, instructor=self.teacher, status="published",
        )
        user = self.learner
        CourseEnrollment.objects.create(user=user, course=second)
        base = {"user": user, "source_type": "card", "state": 1, "step": 0}
        for n in range(3):
            ReviewItem.objects.create(course=self.course, source_id=100 + n, due_at=NOW + timedelta(minutes=n), **base)
        for n in range(3):
            ReviewItem.objects.create(course=second, source_id=200 + n, due_at=NOW + timedelta(minutes=n, seconds=30), **base)
        with override_settings(REVIEW_QUEUE_COURSES=["*"]), self.clock(NOW + timedelta(hours=1)):
            slugs = [i["course"] for i in self.client.get(TODAY).json()["items"]]
        self.assertEqual(slugs, [self.course.slug, "second-course"] * 3)

    def test_query_count_does_not_grow_with_items(self):
        self.seed(self.a1, self.a2, self.b1, self.b2)
        with self.clock(NOW + timedelta(minutes=1)):
            with CaptureQueriesContext(connection) as few:
                self.client.get(TODAY)
            ReviewItem.objects.filter(source_id=self.a1.id).update(suspended=True)
            with CaptureQueriesContext(connection) as fewer:
                self.client.get(TODAY)
        self.assertLessEqual(len(few), 8)
        self.assertLessEqual(len(few) - len(fewer), 0)

    def test_another_learners_items_never_show(self):
        self.seed(self.a2)
        _, other_client = self.other()
        with self.clock(NOW + timedelta(minutes=1)):
            self.assertEqual(other_client.get(TODAY).json()["items"], [])


class RateTests(ReviewBase):
    def rate(self, item, rating=3, client=None):
        return (client or self.client).post(rate_url(item), {"rating": rating}, format="json")

    def test_rating_updates_the_item_writes_a_log_and_emits_reviewed(self):
        self.seed(self.a2)
        item = ReviewItem.objects.get()
        with self.clock(NOW), mock.patch("api.learning.views_review.learning_events.emit_many") as emit:
            r = self.rate(item, 3)
        self.assertEqual(r.status_code, 200, r.content)
        item.refresh_from_db()
        self.assertEqual((item.reps, item.due_at), (1, NOW + timedelta(minutes=10)))
        self.assertEqual(item.last_review_at, NOW)
        log = ReviewLog.objects.get()
        self.assertEqual((log.user, log.rating, log.due_before, log.due_after), (self.learner, 3, NOW, item.due_at))
        event = emit.call_args.args[1][0]
        self.assertEqual((event["verb"], event["result"]), ("reviewed", {"rating": 3}))

    def test_again_on_a_review_card_counts_a_lapse(self):
        self.seed(self.a2)
        item = ReviewItem.objects.get()
        t = NOW
        for _ in range(2):  # two Goods: learning steps, then review state
            with self.clock(t):
                self.assertEqual(self.rate(item, 3).status_code, 200)
            item.refresh_from_db()
            t = item.due_at
        self.assertEqual(item.state, 2)
        with self.clock(t):
            self.assertEqual(self.rate(item, 1).status_code, 200)
        item.refresh_from_db()
        self.assertEqual((item.lapses, item.state), (1, 3))  # relearning

    def test_bad_rating_is_400_and_changes_nothing(self):
        self.seed(self.a2)
        item = ReviewItem.objects.get()
        with self.clock(NOW):
            for bad in (0, 5, "3", None, True):
                self.assertEqual(self.rate(item, bad).status_code, 400)
        self.assertEqual(ReviewLog.objects.count(), 0)

    def test_item_not_due_is_409_and_schedule_does_not_move(self):
        self.seed(self.a2)
        item = ReviewItem.objects.get()
        with self.clock(NOW):
            self.assertEqual(self.rate(item, 3).status_code, 200)
            due = ReviewItem.objects.get().due_at
            self.assertEqual(self.rate(item, 3).status_code, 409)  # double click
        self.assertEqual(ReviewItem.objects.get().due_at, due)
        self.assertEqual(ReviewLog.objects.count(), 1)

    def test_other_learners_item_is_404(self):
        self.seed(self.a2)
        item = ReviewItem.objects.get()
        _, other_client = self.other()
        with self.clock(NOW):
            self.assertEqual(self.rate(item, 3, other_client).status_code, 404)
        self.assertEqual(ReviewLog.objects.count(), 0)

    def test_suspended_item_is_404(self):
        self.seed(self.a2)
        ReviewItem.objects.update(suspended=True)
        with self.clock(NOW):
            self.assertEqual(self.rate(ReviewItem.objects.get(), 3).status_code, 404)

    def test_unknown_item_is_404(self):
        with self.clock(NOW):
            self.assertEqual(self.client.post("/api/v1/learning/review/999999/rate/", {"rating": 3}, format="json").status_code, 404)


class EntitlementCapTests(ReviewBase):
    def setUp(self):
        super().setUp()
        seed_registry()
        EntitlementOverride.objects.create(
            user=self.learner, feature=FeatureDefinition.objects.get(key="review.items_per_day"), value=1
        )
        self.seed(self.a1, self.a2)

    def rate(self, item):
        return self.client.post(rate_url(item), {"rating": 3}, format="json")

    def test_enforce_on_second_rating_is_402_and_nothing_is_saved(self):
        FeatureFlag.objects.update_or_create(key="entitlements.enforce", defaults={"enabled": True})
        first, second = ReviewItem.objects.order_by("id")
        with self.clock(NOW):
            self.assertEqual(self.rate(first).status_code, 200)
            r = self.rate(second)
        self.assertEqual(r.status_code, 402)
        self.assertEqual(r.json()["feature"], "review.items_per_day")
        second.refresh_from_db()
        self.assertEqual((second.reps, second.due_at), (0, NOW))
        self.assertEqual(ReviewLog.objects.count(), 1)

    def test_enforce_off_ignores_the_cap(self):
        FeatureFlag.objects.update_or_create(key="entitlements.enforce", defaults={"enabled": False})
        with self.clock(NOW):
            for item in ReviewItem.objects.all():
                self.assertEqual(self.rate(item).status_code, 200)


class LearnerDataTests(ReviewBase):
    def test_rows_are_registered_and_go_with_the_user(self):
        self.seed(self.a2)
        item = ReviewItem.objects.get()
        with self.clock(NOW):
            self.client.post(rate_url(item), {"rating": 3}, format="json")
        rows = learner_data_registry.collect_learner_rows(self.learner)
        self.assertEqual((rows["learning.ReviewItem"].count(), rows["learning.ReviewLog"].count()), (1, 1))
        self.learner.delete()
        self.assertEqual((ReviewItem.objects.count(), ReviewLog.objects.count()), (0, 0))
