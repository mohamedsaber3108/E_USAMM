"""C2 (P20-A1 T8): staff funnel and heatmap. Aggregates only, small groups hidden, flag off = 404."""

from datetime import datetime, time, timedelta, timezone as dt_timezone
from unittest import mock
from zoneinfo import ZoneInfo

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from api.access.models import Grant
from api.analytics.models import LearningEvent
from api.courses.models import (
    Card, CardAttempt, Course, CourseCategory, CourseEnrollment, CourseModule, Lesson, LessonProgress,
)

User = get_user_model()
CAIRO = ZoneInfo("Africa/Cairo")
FUNNEL = "/api/v1/analytics/admin/funnel/"
HEAT = "/api/v1/analytics/admin/heatmap/"
ON = dict(OPS_SEGMENTS_ENABLED=True)
PW = "pw-not-secret-1"


def mk(n, **kw):
    return User.objects.create_user(email=f"fn{n}@example.test", password=PW, **kw)


class Base(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.root = mk(100, is_staff=True, is_superuser=True)
        cls.plain_staff = mk(101, is_staff=True)
        cls.coded_staff = mk(102, is_staff=True)
        Grant.objects.create(user=cls.coded_staff, code="analytics.report.view")
        cls.learner = mk(103)

    def get(self, url, user=None, **params):
        c = APIClient()
        if user is not None:
            c.force_authenticate(user)
        return c.get(url, params)


@override_settings(**ON)
class PermissionTests(Base):
    def test_anonymous_is_refused(self):
        for url in (FUNNEL, HEAT):
            self.assertIn(self.get(url).status_code, (401, 403))

    def test_learner_and_staff_without_the_code_get_403(self):
        for url in (FUNNEL, HEAT):
            self.assertEqual(self.get(url, self.learner).status_code, 403)
            self.assertEqual(self.get(url, self.plain_staff).status_code, 403)

    def test_staff_with_the_code_and_superuser_get_200(self):
        for url in (FUNNEL, HEAT):
            self.assertEqual(self.get(url, self.coded_staff).status_code, 200)
            self.assertEqual(self.get(url, self.root).status_code, 200)


class FlagTests(Base):
    def test_flag_off_by_default_is_404_for_staff_but_permission_comes_first(self):
        for url in (FUNNEL, HEAT):
            self.assertEqual(self.get(url, self.root).status_code, 404)
            self.assertEqual(self.get(url, self.coded_staff).status_code, 404)
            self.assertEqual(self.get(url, self.learner).status_code, 403)
            self.assertIn(self.get(url).status_code, (401, 403))


    def test_flag_is_defined_in_settings_and_defaults_off(self):
        from django.conf import settings
        self.assertTrue(hasattr(settings, "OPS_SEGMENTS_ENABLED"))
        self.assertIs(settings.OPS_SEGMENTS_ENABLED, False)

    def test_settings_override_turns_it_on(self):
        with override_settings(**ON):
            for url in (FUNNEL, HEAT):
                self.assertEqual(self.get(url, self.root).status_code, 200)

    def test_anonymous_gets_exactly_401(self):
        for url in (FUNNEL, HEAT):
            self.assertEqual(self.get(url).status_code, 401)


@override_settings(**ON)
class RangeTests(Base):
    def test_bad_and_too_long_ranges_are_400(self):
        for url in (FUNNEL, HEAT):
            for params in ({"from": "nope"}, {"from": "2026-12-10", "to": "2026-12-01"},
                           {"from": "2026-01-01", "to": "2026-12-01"}, {"to": "2026-13-45"}):
                r = self.get(url, self.root, **params)
                self.assertEqual(r.status_code, 400, msg=f"{url} {params}")

    def test_longest_allowed_range_is_90_days(self):
        ok = self.get(FUNNEL, self.root, **{"from": "2026-01-01", "to": "2026-03-31"})
        self.assertEqual(ok.status_code, 200)
        too_long = self.get(FUNNEL, self.root, **{"from": "2026-01-01", "to": "2026-04-01"})
        self.assertEqual(too_long.status_code, 400)

    def test_default_range_is_30_days(self):
        r = self.get(HEAT, self.root).json()
        a, b = datetime.fromisoformat(r["from"]), datetime.fromisoformat(r["to"])
        self.assertEqual((b - a).days + 1, 30)


@override_settings(**ON)
class FunnelTests(Base):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cat = CourseCategory.objects.create(name="C", slug="c")
        course = Course.objects.create(title="T", slug="t", category=cat, instructor=cls.root,
                                       status="published", duration_hours=1)
        card = Card.objects.create(course=course, card_id="k1", card_type="knowledge", title="K", content="c")
        module = CourseModule.objects.create(course=course, title="M", position=1)
        lesson = Lesson.objects.create(module=module, title="L", position=1)
        now = timezone.now()
        cls.joined = [mk(i) for i in range(1, 7)]  # 6 signups
        for i, u in enumerate(cls.joined):
            User.objects.filter(pk=u.pk).update(last_login=now)  # all 6 activated
            if i == 5:
                continue  # the sixth stops after activation
            enr = CourseEnrollment.objects.create(user=u, course=course)
            CardAttempt.objects.create(enrollment=enr, card=card)  # 5 first cards
            LessonProgress.objects.create(enrollment=enr, lesson=lesson, status="completed")  # 5 lessons
            if i < 2:
                CourseEnrollment.objects.filter(pk=enr.pk).update(status="completed")  # 2 completions
        # outside the range, staff and suspended people never count
        old = mk(20)
        User.objects.filter(pk=old.pk).update(date_joined=now - timedelta(days=200), last_login=now)
        mk(21, is_staff=True)
        mk(22, is_active=False)

    def test_step_math_and_suppression(self):
        steps = {s["step"]: s for s in self.get(FUNNEL, self.root).json()["steps"]}
        self.assertEqual([steps[k]["count"] for k in ("signup", "activation", "first_card", "first_lesson")],
                         [7, 6, 5, 5])  # 6 + the base-class learner who never signed in
        self.assertEqual(steps["first_card"]["rate_of_signup"], round(5 / 7, 3))
        self.assertEqual(steps["activation"]["rate_of_signup"], round(6 / 7, 3))
        # 2 completions are under the minimum group of 5: hidden, with no number and no rate
        self.assertEqual(steps["course_complete"], {"step": "course_complete", "count": None,
                                                    "rate_of_signup": None, "suppressed": True})

    def test_small_cohort_hides_every_step(self):
        today = timezone.localtime(timezone.now(), CAIRO).date()
        far = (today - timedelta(days=150)).isoformat()
        r = self.get(FUNNEL, self.root, **{"from": far, "to": far}).json()
        self.assertTrue(all(s["suppressed"] and s["count"] is None for s in r["steps"]))

    def test_response_holds_no_person_data(self):
        text = self.get(FUNNEL, self.root).content.decode()
        self.assertNotIn("example.test", text)
        self.assertNotIn("email", text)

    def test_query_count_is_bounded(self):
        c = APIClient()
        c.force_authenticate(self.root)
        with self.assertNumQueries(9):  # one count per step + 2 per return window (E0-8), nothing per learner
            self.assertEqual(c.get(FUNNEL).status_code, 200)


@override_settings(**ON)
class HeatmapTests(Base):
    @staticmethod
    def _at(days_back_to_monday_offset, hour, minute=0):
        today = timezone.localtime(timezone.now(), CAIRO).date()
        monday = today - timedelta(days=7)
        monday -= timedelta(days=monday.weekday())  # a Monday 7 to 13 days back, so its Sunday is already past
        day = monday + timedelta(days=days_back_to_monday_offset)
        return datetime.combine(day, time(hour, minute), tzinfo=CAIRO)

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.people = [mk(i) for i in range(1, 6)]  # 5 learners
        n = 0
        for u in cls.people:  # Monday 10:15 Cairo, 2 events each: 10 events from 5 learners
            for _ in range(2):
                n += 1
                LearningEvent.objects.create(actor=u, verb="reviewed", object_type="card",
                                             object_id=str(n), result={}, timestamp=cls._at(0, 10, 15))
        for u in cls.people:  # Sunday 23:30 Cairo, 1 event each (a different weekday and hour)
            n += 1
            LearningEvent.objects.create(actor=u, verb="reviewed", object_type="card",
                                         object_id=str(n), result={}, timestamp=cls._at(6, 23, 30))
        for u in cls.people[:3]:  # Tuesday 08:00 Cairo: only 3 learners, so hidden
            n += 1
            LearningEvent.objects.create(actor=u, verb="reviewed", object_type="card",
                                         object_id=str(n), result={}, timestamp=cls._at(1, 8))
        staff = mk(30, is_staff=True)  # staff events never count
        LearningEvent.objects.create(actor=staff, verb="reviewed", object_type="card", object_id="s",
                                     result={}, timestamp=cls._at(2, 12))

    def test_buckets_use_cairo_weekday_and_hour(self):
        grid = self.get(HEAT, self.root).json()["grid"]
        self.assertEqual((len(grid), len(grid[0])), (7, 24))
        self.assertEqual(grid[0][10], 10)  # Monday 10:xx
        self.assertEqual(grid[6][23], 5)  # Sunday 23:xx (UTC would say 21:xx)
        self.assertEqual(grid[2][12], 0)  # staff only: nothing

    FROZEN = None  # subclasses set an aware datetime to pin timezone.now()

    @classmethod
    def setUpClass(cls):
        if cls.FROZEN:
            cls._clock = mock.patch("django.utils.timezone.now", return_value=cls.FROZEN)
            cls._clock.start()
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        if cls.FROZEN:
            cls._clock.stop()

    def test_small_cells_are_hidden(self):
        r = self.get(HEAT, self.root).json()
        self.assertIsNone(r["grid"][1][8])
        self.assertEqual(r["suppressed_cells"], 1)

    def test_events_outside_the_range_are_left_out(self):
        today = timezone.localtime(timezone.now(), CAIRO).date()
        r = self.get(HEAT, self.root, **{"from": (today + timedelta(days=1)).isoformat(),
                                         "to": (today + timedelta(days=2)).isoformat()}).json()
        self.assertEqual(sum(sum(x or 0 for x in row) for row in r["grid"]), 0)

    def test_response_holds_no_person_data(self):
        text = self.get(HEAT, self.root).content.decode()
        for needle in ("example.test", "email", "actor", "object_id"):
            self.assertNotIn(needle, text)

    def test_query_count_is_bounded(self):
        c = APIClient()
        c.force_authenticate(self.root)
        with self.assertNumQueries(1):  # one grouped query for the whole grid
            self.assertEqual(c.get(HEAT).status_code, 200)


def _frozen_heatmap_cases():
    # The same tests with the clock pinned to every weekday, near the Cairo day change (22:59Z) and midday.
    for day in range(14, 21):
        for hh, mm in ((22, 59), (10, 0)):
            name = f"HeatmapFrozen_Dec{day}_{hh}{mm:02d}Z"
            frozen = datetime(2026, 12, day, hh, mm, tzinfo=dt_timezone.utc)
            globals()[name] = type(name, (HeatmapTests,), {"FROZEN": frozen})


_frozen_heatmap_cases()
