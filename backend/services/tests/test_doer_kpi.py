"""P27-05: doer-effect KPI. Ratio math, empty course, WARN never FAIL, flag off writes nothing, gate count."""

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase, override_settings

from api.admin_ai import course_health
from api.admin_ai.models import CourseHealthReport
from api.analytics.models import LearningEvent
from api.courses.models import (
    Card, CardAttempt, CardBeatProgress, CardProgress, Course, CourseCategory, CourseEnrollment, Domain,
)
from services import doer_kpi
from services import quality_bar as qb

User = get_user_model()
ON = {"DOER_KPI_ENABLED": True}


class RatioMathTest(SimpleTestCase):
    def test_ratio(self):
        self.assertEqual(doer_kpi.ratio(1, 1), 0.5)
        self.assertEqual(doer_kpi.ratio(3, 1), 0.75)
        self.assertEqual(doer_kpi.ratio(0, 4), 0.0)
        self.assertEqual(doer_kpi.ratio(4, 0), 1.0)

    def test_no_activity_is_none_not_zero(self):
        self.assertIsNone(doer_kpi.ratio(0, 0))
        self.assertFalse(doer_kpi.is_low(None))

    def test_threshold_default_and_bad_values(self):
        self.assertEqual(doer_kpi.threshold(), 0.5)
        for bad in (None, "x", True, -1, 2):
            with override_settings(DOER_RATIO_THRESHOLD=bad):
                self.assertEqual(doer_kpi.threshold(), 0.5)
        with override_settings(DOER_RATIO_THRESHOLD=0.8):
            self.assertTrue(doer_kpi.is_low(0.7))
            self.assertFalse(doer_kpi.is_low(0.8))

    def test_flag_is_off_by_default_and_needs_exact_true(self):
        self.assertFalse(doer_kpi.enabled())
        with override_settings(DOER_KPI_ENABLED="true"):
            self.assertFalse(doer_kpi.enabled())
        with override_settings(**ON):
            self.assertTrue(doer_kpi.enabled())


class Base(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="d@t.com", password="Str0ng-Test-Pass!42")
        domain = Domain.objects.create(name="D", slug="d", icon="x")
        cat = CourseCategory.objects.create(name="C", slug="c", domain=domain)
        self.course = Course.objects.create(
            title="T", slug="doer-1", description="d", category=cat, difficulty="beginner",
            duration_hours=1, instructor=self.user, status="published",
        )
        self.enr = CourseEnrollment.objects.create(user=self.user, course=self.course, status="active")
        self.n = 0

    def card(self, card_type, **kw):
        self.n += 1
        if card_type == "quiz":
            kw.setdefault("details", {"options": ["a", "b"], "correctAnswer": 0})
        return Card.objects.create(
            course=self.course, card_id=f"c{self.n}", card_type=card_type, title="t", content="c", order=self.n, **kw
        )

    def read(self, card):
        return CardProgress.objects.create(enrollment=self.enr, card=card, is_completed=True)

    def do(self, card, graded=True, times=1):
        for _ in range(times):
            CardAttempt.objects.create(
                enrollment=self.enr, card=card, is_correct=True if graded else None, score=None
            )


class CourseKpiTest(Base):
    def test_empty_course(self):
        kpi = doer_kpi.course_kpi(self.course)
        self.assertEqual((kpi["doing"], kpi["reading"], kpi["ratio"], kpi["low"]), (0, 0, None, False))

    def test_ratio_counts_distinct_graded_attempts_and_completed_reading(self):
        q, a = self.card("quiz"), self.card("action")
        self.do(q, times=3)  # retries count once
        self.do(a)
        self.do(self.card("quiz"), graded=False)  # ungraded: not counted
        self.read(self.card("knowledge"))
        self.read(self.card("knowledge"))
        CardProgress.objects.create(enrollment=self.enr, card=self.card("knowledge"), is_completed=False)
        kpi = doer_kpi.course_kpi(self.course)
        self.assertEqual((kpi["doing"], kpi["reading"], kpi["ratio"]), (2, 2, 0.5))
        self.assertFalse(kpi["low"])

    def test_beats_count_as_doing_and_inactive_cards_are_ignored(self):
        scene = self.card("action")
        CardBeatProgress.objects.create(enrollment=self.enr, card=scene, beat_index=0)
        CardBeatProgress.objects.create(enrollment=self.enr, card=scene, beat_index=1)
        gone = self.card("knowledge", is_active=False)
        self.read(gone)
        self.read(self.card("knowledge"))
        kpi = doer_kpi.course_kpi(self.course)
        self.assertEqual((kpi["doing"], kpi["reading"]), (2, 1))

    def test_self_reported_counts_as_doing_and_is_shown_apart(self):
        self.read(self.card("knowledge"))
        without = doer_kpi.course_kpi(self.course)
        self.assertEqual((without["self_reported"], without["ratio"]), (0, 0.0))
        LearningEvent.objects.create(
            actor=self.user, verb="self_reported", object_type="h5p", object_id="1",
            context={"course": self.course.pk, "source": "h5p"},
        )
        LearningEvent.objects.create(  # another course: ignored
            actor=self.user, verb="self_reported", object_type="h5p", object_id="2", context={"course": 99999},
        )
        with_events = doer_kpi.course_kpi(self.course)
        self.assertEqual(with_events["self_reported"], 1)
        self.assertEqual((with_events["doing"], with_events["reading"], with_events["ratio"]), (1, 1, 0.5))

    def test_graded_attempt_on_practice_phase_card_counts(self):
        self.do(self.card("knowledge", phase="practice"))
        self.do(self.card("knowledge", phase="explain"))  # not a doing card: ignored
        self.read(self.card("knowledge"))
        kpi = doer_kpi.course_kpi(self.course)
        self.assertEqual((kpi["doing"], kpi["reading"], kpi["ratio"]), (1, 1, 0.5))

    def test_attempt_and_beat_on_same_card_count_once(self):
        scene = self.card("action")
        self.do(scene)
        CardBeatProgress.objects.create(enrollment=self.enr, card=scene, beat_index=0)
        CardBeatProgress.objects.create(enrollment=self.enr, card=scene, beat_index=1)
        other = self.card("action")  # beats only, no attempt: each beat counts
        CardBeatProgress.objects.create(enrollment=self.enr, card=other, beat_index=0)
        self.assertEqual(doer_kpi.course_kpi(self.course)["doing"], 2)

    def test_threshold_is_read_from_settings(self):
        self.do(self.card("quiz"))
        for _ in range(2):
            self.read(self.card("knowledge"))  # ratio 0.3333
        self.assertEqual(doer_kpi.threshold(), 0.5)
        self.assertTrue(doer_kpi.course_kpi(self.course)["low"])
        with override_settings(DOER_RATIO_THRESHOLD=0.2):
            self.assertEqual(doer_kpi.threshold(), 0.2)
            self.assertFalse(doer_kpi.course_kpi(self.course)["low"])
        with override_settings(DOER_RATIO_THRESHOLD=0.9):
            self.assertTrue(doer_kpi.course_kpi(self.course)["low"])

    def test_lesson_kpi_reads_only_that_lesson(self):
        from api.courses.models import CourseModule, Lesson

        module = CourseModule.objects.create(course=self.course, title="M", position=1)
        lesson = Lesson.objects.create(module=module, title="L", position=1)
        self.read(self.card("knowledge", lesson=lesson))
        self.read(self.card("knowledge"))
        self.assertEqual(doer_kpi.lesson_kpi(lesson)["reading"], 1)


@override_settings(**ON)
class Gate12Test(Base):
    def test_low_share_warns_never_fails(self):
        for _ in range(3):
            self.read(self.card("knowledge"))
        self.do(self.card("quiz"))
        gate = qb.gate_12_doer_ratio(self.course)
        self.assertEqual((gate["gate"], gate["name"], gate["status"]), (12, "doer_ratio", "warn"))
        self.assertEqual(gate["details"]["ratio"], 0.25)

    @override_settings(QUALITY_BAR_MODE="enforce")
    def test_zero_ratio_is_still_warn_in_enforce_mode(self):
        self.read(self.card("knowledge"))
        self.assertEqual(qb.gate_12_doer_ratio(self.course)["status"], "warn")

    def test_good_share_passes(self):
        self.read(self.card("knowledge"))
        self.do(self.card("quiz"))
        self.assertEqual(qb.gate_12_doer_ratio(self.course)["status"], "pass")

    def test_no_activity_is_not_run(self):
        self.assertEqual(qb.gate_12_doer_ratio(self.course)["status"], "not_run")

    def test_error_in_gate_12_is_warn_in_warn_mode_too(self):
        from unittest.mock import patch

        with patch("services.doer_kpi.course_kpi", side_effect=RuntimeError("boom")):
            result = qb.run_quality_bar(self.course)
        gate = [g for g in result["gates"] if g["gate"] == 12][0]
        self.assertEqual(gate["status"], "warn")

    @override_settings(QUALITY_BAR_MODE="enforce")
    def test_error_in_gate_12_is_warn_with_reason_in_enforce_mode(self):
        from unittest.mock import patch

        with patch("services.doer_kpi.course_kpi", side_effect=RuntimeError("boom")):
            result = qb.run_quality_bar(self.course)
        gate = [g for g in result["gates"] if g["gate"] == 12][0]
        self.assertEqual(gate["status"], "warn")
        self.assertTrue(gate["reason"])

    @override_settings(QUALITY_BAR_MODE="enforce")
    def test_other_gates_still_fail_on_crash_in_enforce_mode(self):
        from unittest.mock import patch

        with patch.dict(qb._LIVE, {3: lambda course: 1 / 0}):
            result = qb.run_quality_bar(self.course)
        gate = [g for g in result["gates"] if g["gate"] == 3][0]
        self.assertEqual(gate["status"], "fail")


class GateRegistryTest(Base):
    def test_gate_12_is_registered_and_off_by_default(self):
        self.assertEqual(qb.GATE_NUMBERS, tuple(range(1, 13)))
        self.assertIn(12, qb._LIVE)
        self.assertEqual(qb._LIVE_NAMES[12], "doer_ratio")
        gate = qb.gate_12_doer_ratio(self.course)
        self.assertEqual(gate["status"], "not_run")
        self.assertIn("DOER_KPI_ENABLED", gate["reason"])

    def test_gate_12_never_returns_fail(self):
        self.assertNotIn(
            qb.FAIL,
            [qb.gate_12_doer_ratio(self.course)["status"]],
        )


class CourseHealthDoerTest(Base):
    def setUp(self):
        super().setUp()
        self.read(self.card("knowledge"))
        self.read(self.card("knowledge"))
        self.do(self.card("quiz"))

    @override_settings(COURSE_HEALTH_JOB=True)
    def test_flag_off_writes_no_doer_values(self):
        course_health.run()
        row = CourseHealthReport.objects.get()
        self.assertEqual((row.doer_ratio, row.doer_low, row.doer_self_reported_n), (None, False, 0))

    @override_settings(COURSE_HEALTH_JOB=True, **ON)
    def test_flag_on_writes_ratio_low_and_shows_in_latest(self):
        course_health.run()
        row = CourseHealthReport.objects.get()
        self.assertEqual((row.doer_ratio, row.doer_low), (0.3333, True))
        [out] = course_health.latest()  # low doer share alone is enough to list the course
        self.assertEqual((out["doer_ratio"], out["doer_low"], out["issues"]), (0.3333, True, []))

    @override_settings(COURSE_HEALTH_JOB=True, **ON)
    def test_healthy_doer_share_is_not_listed(self):
        self.do(self.card("action"))
        self.do(self.card("quiz"))
        course_health.run()
        self.assertEqual(course_health.latest(), [])
        self.assertEqual(CourseHealthReport.objects.get().doer_ratio, 0.6)
