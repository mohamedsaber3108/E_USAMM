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
        for bad in (0, 5, "3", None, True, 2.5, 3.0):
            with self.assertRaises(ValueError):
                fsrs_scheduler.review(fsrs_scheduler.new_state(NOW), bad, NOW)

    def test_desired_retention_is_set_on_purpose(self):
        self.assertEqual(fsrs_scheduler.DESIRED_RETENTION, 0.9)
        self.assertEqual(fsrs_scheduler._SCHEDULER.desired_retention, 0.9)

    def test_exact_values_for_a_new_card(self):
        """Hard-coded from fsrs 6.3.4 (default weights, no fuzzing). A library change makes this fail."""
        # rating: (state, step, due after, stability, difficulty)
        expected = {
            1: (1, 0, timedelta(minutes=1), 0.212, 6.4133),
            2: (1, 0, timedelta(minutes=5, seconds=30), 1.2931, 5.112170705601056),
            3: (1, 1, timedelta(minutes=10), 2.3065, 2.118103970459016),
            4: (2, None, timedelta(days=8), 8.2956, 1.0),
        }
        for rating, (state, step, delta, stability, difficulty) in expected.items():
            out = fsrs_scheduler.review(fsrs_scheduler.new_state(NOW), rating, NOW)
            self.assertEqual((out["state"], out["step"], out["due"]), (state, step, NOW + delta), rating)
            self.assertAlmostEqual(out["stability"], stability, places=6, msg=rating)
            self.assertAlmostEqual(out["difficulty"], difficulty, places=6, msg=rating)

    def test_exact_values_for_a_review_card(self):
        first = fsrs_scheduler.review(fsrs_scheduler.new_state(NOW), 3, NOW)
        base = fsrs_scheduler.review(first, 3, first["due"])
        self.assertEqual((base["state"], base["due"]), (2, datetime(2026, 1, 12, 9, 10, tzinfo=dt_timezone.utc)))
        self.assertAlmostEqual(base["stability"], 2.3065, places=6)
        self.assertAlmostEqual(base["difficulty"], 2.111214235785395, places=6)
        at = base["due"]
        expected = {
            1: (3, 0, datetime(2026, 1, 12, 9, 20, tzinfo=dt_timezone.utc), 0.6077016626638644, 7.392238132342694),
            2: (2, None, datetime(2026, 1, 20, 9, 10, tzinfo=dt_timezone.utc), 7.517359325415191, 4.748284761594571),
            3: (2, None, datetime(2026, 1, 23, 9, 10, tzinfo=dt_timezone.utc), 10.971048263078135, 2.1043313908464483),
            4: (2, None, datetime(2026, 1, 31, 9, 10, tzinfo=dt_timezone.utc), 18.534332441919037, 1.0),
        }
        for rating, (state, step, due, stability, difficulty) in expected.items():
            out = fsrs_scheduler.review(base, rating, at)
            self.assertEqual((out["state"], out["step"], out["due"]), (state, step, due), rating)
            self.assertAlmostEqual(out["stability"], stability, places=6, msg=rating)
            self.assertAlmostEqual(out["difficulty"], difficulty, places=6, msg=rating)

    def test_values_equal_the_library_called_directly(self):
        """The same inputs through the library itself (retention 0.9, no fuzzing) give the same numbers."""
        from fsrs import Card, Rating, Scheduler

        lib = Scheduler(desired_retention=0.9, enable_fuzzing=False)
        for rating in (1, 2, 3, 4):
            card, _ = lib.review_card(Card(due=NOW), Rating(rating), review_datetime=NOW)
            out = fsrs_scheduler.review(fsrs_scheduler.new_state(NOW), rating, NOW)
            self.assertEqual(
                (out["state"], out["step"], out["due"], out["stability"], out["difficulty"]),
                (int(card.state), card.step, card.due, card.stability, card.difficulty),
            )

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

    def test_seed_spreads_cards_over_days_by_the_new_card_cap(self):
        cards = [self.a1, self.a2, self.b1, self.b2]
        with override_settings(REVIEW_NEW_PER_DAY=2):
            self.assertEqual(self.seed(*cards), 4)
        due = {i.source_id: i.due_at for i in ReviewItem.objects.all()}
        tomorrow = datetime(2026, 1, 11, 0, 0, tzinfo=dt_timezone.utc)
        # Same order as the answers: two due now, the next two on the next learner day. No randomness.
        self.assertEqual([due[c.id] for c in cards], [NOW, NOW, tomorrow, tomorrow])
        with override_settings(REVIEW_NEW_PER_DAY=2), self.clock(NOW + timedelta(minutes=1)):
            body = self.client.get(TODAY).json()
        self.assertEqual((len(body["items"]), body["total_due"], body["backlog"]), (2, 2, 0))

    def test_seed_day_follows_the_learner_timezone(self):
        self.learner.timezone = "Asia/Riyadh"  # UTC+3: the learner's next day starts 21:00 UTC
        self.learner.save()
        with override_settings(REVIEW_NEW_PER_DAY=1):
            self.seed(self.a1, self.a2)
        due = [i.due_at for i in ReviewItem.objects.order_by("id")]
        self.assertEqual(due, [NOW, datetime(2026, 1, 10, 21, 0, tzinfo=dt_timezone.utc)])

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

    def test_new_cap_limits_the_list_and_counts_the_backlog(self):
        self.seed(self.a1, self.a2, self.b1, self.b2)
        with override_settings(REVIEW_NEW_PER_DAY=3), self.clock(NOW + timedelta(minutes=1)):
            body = self.client.get(TODAY).json()
        self.assertEqual(len(body["items"]), 3)
        self.assertEqual(body["caps"], {"new": 3, "reviews": 30})
        self.assertEqual(body["remaining"], {"new": 3, "reviews": 30})
        self.assertEqual((body["total_due"], body["new_due"], body["review_due"], body["backlog"]), (4, 4, 0, 1))
        self.assertEqual(body["next_available_at"], "2026-01-11T00:00:00Z")

    def test_caps_default_to_10_new_and_30_reviews_and_bad_values_fall_back(self):
        self.seed(self.a2)
        for bad in (0, -1, "5", None, True):
            with override_settings(REVIEW_NEW_PER_DAY=bad, REVIEW_REVIEWS_PER_DAY=bad), self.clock(NOW):
                self.assertEqual(self.client.get(TODAY).json()["caps"], {"new": 10, "reviews": 30})

    def test_remaining_counts_drop_after_ratings_and_reset_on_the_next_day(self):
        self.seed(self.a1, self.a2)
        first = ReviewItem.objects.order_by("id").first()
        with self.clock(NOW):
            self.client.post(rate_url(first), {"rating": 3}, format="json")
            self.assertEqual(self.client.get(TODAY).json()["remaining"], {"new": 9, "reviews": 30})
        with self.clock(NOW + timedelta(days=1)):
            self.assertEqual(self.client.get(TODAY).json()["remaining"], {"new": 10, "reviews": 30})

    def test_one_busy_course_does_not_starve_another_inside_the_cap(self):
        second = Course.objects.create(
            title="Second", slug="second-course", description="d", category=self.course.category,
            difficulty="beginner", duration_hours=1, instructor=self.teacher, status="published",
        )
        base = {"user": self.learner, "source_type": "card", "state": 2, "reps": 3}
        for n in range(12):  # course A: 12 older items
            ReviewItem.objects.create(course=self.course, source_id=100 + n, due_at=NOW - timedelta(days=9, minutes=n), **base)
        for n in range(3):  # course B: 3 newer items
            ReviewItem.objects.create(course=second, source_id=200 + n, due_at=NOW - timedelta(days=1, minutes=n), **base)
        with override_settings(REVIEW_QUEUE_COURSES=["*"], REVIEW_REVIEWS_PER_DAY=4), self.clock(NOW):
            body = self.client.get(TODAY).json()
            again = self.client.get(TODAY).json()
        self.assertEqual([i["course"] for i in body["items"]], [self.course.slug, "second-course"] * 2)
        self.assertEqual(body["items"], again["items"])  # stable order
        self.assertEqual((body["total_due"], body["backlog"], body["review_due"]), (15, 11, 15))

    def test_titles_fall_back_to_a_plain_label(self):
        ReviewItem.objects.create(
            user=self.learner, course=self.course, source_type="card", source_id=987654, state=1, due_at=NOW
        )
        with self.clock(NOW):
            self.assertEqual(self.client.get(TODAY).json()["items"][0]["title"], "Card 987654")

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
        self.assertLessEqual(len(few), 10)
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
            for bad in (0, 5, "3", None, True, 3.0, 2.5):
                self.assertEqual(self.rate(item, bad).status_code, 400)
        self.assertEqual(ReviewLog.objects.count(), 0)

    def test_bad_idempotency_key_is_400(self):
        self.seed(self.a2)
        item = ReviewItem.objects.get()
        with self.clock(NOW):
            r = self.client.post(rate_url(item), {"rating": 3}, format="json", HTTP_IDEMPOTENCY_KEY="bad key!")
        self.assertEqual((r.status_code, r.json()["code"]), (400, "bad_key"))

    def test_item_not_due_is_409_with_due_at_and_state_and_schedule_does_not_move(self):
        """Two submissions on one card: the second does not apply again (sequential logic path; see the lock test)."""
        self.seed(self.a2)
        item = ReviewItem.objects.get()
        with self.clock(NOW):
            self.assertEqual(self.rate(item, 3).status_code, 200)
            saved = ReviewItem.objects.get()
            r = self.rate(item, 3)  # double click
        self.assertEqual(r.status_code, 409)
        body = r.json()
        self.assertEqual((body["code"], body["id"], body["state"], body["reps"]), ("not_due", item.id, saved.state, 1))
        self.assertEqual(body["due_at"], saved.due_at.isoformat().replace("+00:00", "Z"))
        saved.refresh_from_db()
        self.assertEqual((saved.reps, saved.due_at), (1, NOW + timedelta(minutes=10)))
        self.assertEqual(ReviewLog.objects.count(), 1)

    def test_same_idempotency_key_returns_the_same_result_and_writes_nothing(self):
        self.seed(self.a2)
        item = ReviewItem.objects.get()
        with self.clock(NOW), mock.patch("api.learning.views_review.learning_events.emit_many") as emit:
            first = self.client.post(rate_url(item), {"rating": 3}, format="json", HTTP_IDEMPOTENCY_KEY="k-1")
            retry = self.client.post(rate_url(item), {"rating": 3}, format="json", HTTP_IDEMPOTENCY_KEY="k-1")
            other = self.client.post(rate_url(item), {"rating": 3}, format="json", HTTP_IDEMPOTENCY_KEY="k-2")
        self.assertEqual((first.status_code, retry.status_code, other.status_code), (200, 200, 409))
        self.assertEqual(first.json(), retry.json())
        self.assertEqual((ReviewLog.objects.count(), ReviewItem.objects.get().reps), (1, 1))
        self.assertEqual(emit.call_count, 1)

    def test_idempotent_retry_still_works_after_the_item_moved_on(self):
        self.seed(self.a2)
        item = ReviewItem.objects.get()
        with self.clock(NOW):
            first = self.client.post(rate_url(item), {"rating": 3}, format="json", HTTP_IDEMPOTENCY_KEY="k-1")
        with self.clock(NOW + timedelta(minutes=10)):
            self.assertEqual(self.rate(item, 3).status_code, 200)  # second rating, new key-less call
            retry = self.client.post(rate_url(item), {"rating": 3}, format="json", HTTP_IDEMPOTENCY_KEY="k-1")
        self.assertEqual(retry.json(), first.json())
        self.assertEqual(ReviewLog.objects.count(), 2)

    def test_one_users_key_does_not_replay_for_another_user(self):
        self.seed(self.a2)
        item = ReviewItem.objects.get()
        _, other_client = self.other()
        with self.clock(NOW):
            self.client.post(rate_url(item), {"rating": 3}, format="json", HTTP_IDEMPOTENCY_KEY="k-1")
            r = other_client.post(rate_url(item), {"rating": 3}, format="json", HTTP_IDEMPOTENCY_KEY="k-1")
        self.assertEqual(r.status_code, 404)

    def test_new_card_cap_is_429_with_remaining_and_next_day(self):
        self.seed(self.a1, self.a2)
        first, second = ReviewItem.objects.order_by("id")
        with override_settings(REVIEW_NEW_PER_DAY=1), self.clock(NOW):
            self.assertEqual(self.rate(first, 3).status_code, 200)
            r = self.rate(second, 3)
        self.assertEqual(r.status_code, 429)
        body = r.json()
        self.assertEqual(body["code"], "daily_new_cap")
        self.assertEqual(body["remaining"], {"new": 0, "reviews": 30})
        self.assertEqual(body["next_available_at"], "2026-01-11T00:00:00Z")
        self.assertEqual(r["Retry-After"], str(15 * 3600))
        second.refresh_from_db()
        self.assertEqual((second.reps, ReviewLog.objects.count()), (0, 1))
        with override_settings(REVIEW_NEW_PER_DAY=1), self.clock(NOW + timedelta(days=1)):
            self.assertEqual(self.rate(second, 3).status_code, 200)  # next learner day

    def test_review_cap_is_429_and_does_not_block_new_cards(self):
        base = {"user": self.learner, "course": self.course, "source_type": "card", "state": 2, "reps": 2, "due_at": NOW,
                "stability": 5.0, "difficulty": 5.0, "last_review_at": NOW - timedelta(days=5)}
        one = ReviewItem.objects.create(source_id=501, **base)
        two = ReviewItem.objects.create(source_id=502, **base)
        self.seed(self.a1)
        fresh = ReviewItem.objects.get(source_id=self.a1.id)
        with override_settings(REVIEW_REVIEWS_PER_DAY=1), self.clock(NOW):
            self.assertEqual(self.rate(one, 3).status_code, 200)
            r = self.rate(two, 3)
            self.assertEqual((r.status_code, r.json()["code"]), (429, "daily_review_cap"))
            self.assertEqual(self.rate(fresh, 3).status_code, 200)  # a new card has its own cap
            body = self.client.get(TODAY).json()
        self.assertEqual(body["remaining"], {"new": 9, "reviews": 0})
        self.assertEqual([i["id"] for i in body["items"]], [])

    def test_cap_day_is_the_learners_own_day(self):
        self.learner.timezone = "Asia/Riyadh"  # NOW is 12:00 there; the day ends 21:00 UTC
        self.learner.save()
        self.seed(self.a1, self.a2)
        first, second = ReviewItem.objects.order_by("id")
        with override_settings(REVIEW_NEW_PER_DAY=1), self.clock(NOW):
            self.rate(first, 3)
            r = self.rate(second, 3)
        self.assertEqual(r.json()["next_available_at"], "2026-01-10T21:00:00Z")
        with override_settings(REVIEW_NEW_PER_DAY=1), self.clock(datetime(2026, 1, 10, 21, 5, tzinfo=dt_timezone.utc)):
            self.assertEqual(self.rate(second, 3).status_code, 200)

    def test_rate_throttle_per_learner(self):
        from django.core.cache import cache

        from api.learning.views_review import ReviewRateThrottle

        self.seed(self.a2)
        item = ReviewItem.objects.get()
        cache.clear()
        try:
            with mock.patch.object(ReviewRateThrottle, "fallback_rate", "2/min"), mock.patch.dict(
                ReviewRateThrottle.THROTTLE_RATES, {"review_rate": None}
            ), self.clock(NOW):
                codes = [self.rate(item, 0).status_code for _ in range(3)]
        finally:
            cache.clear()
        self.assertEqual(codes, [400, 400, 429])

    def test_again_is_recorded_and_no_streak_or_xp_row_is_written(self):
        from api.gamification.models import DailyStreak, XPTransaction

        self.seed(self.a2)
        item = ReviewItem.objects.get()
        before = (DailyStreak.objects.count(), XPTransaction.objects.count())  # the answered card itself may give XP
        with self.clock(NOW):
            self.assertEqual(self.rate(item, 1).status_code, 200)
        self.assertEqual((DailyStreak.objects.count(), XPTransaction.objects.count()), before)
        self.assertEqual(ReviewLog.objects.get().rating, 1)

    def test_row_lock_locks_only_the_review_row_on_postgres(self):
        """On Postgres the SQL is FOR UPDATE OF the review table with no join. SQLite has no row lock: skipped."""
        if connection.vendor != "postgresql":
            self.skipTest(f"{connection.vendor} has no SELECT FOR UPDATE; logic path covered by the 409 tests")
        self.seed(self.a2)
        item = ReviewItem.objects.get()
        with self.clock(NOW), CaptureQueriesContext(connection) as ctx:
            self.assertEqual(self.rate(item, 3).status_code, 200)
        locks = [q["sql"] for q in ctx.captured_queries if "FOR UPDATE" in q["sql"] and "learning_reviewitem" in q["sql"]]
        self.assertTrue(locks)
        self.assertTrue(all("FOR UPDATE OF" in s and "JOIN" not in s for s in locks), locks)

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
