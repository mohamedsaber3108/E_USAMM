"""P08-S2-T13: course health job. Switch ON and OFF, one row per course, courses never changed."""

from datetime import timedelta
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import SimpleTestCase, TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from api.admin_ai import course_health
from api.admin_ai.models import CourseHealthReport
from api.courses.models import Card, Course, CourseCategory, CourseEnrollment, Domain

User = get_user_model()
URL = "/api/v1/admin/ai-control/course-health/"
GOOD = {"options": ["a", "b", "c"], "correctAnswer": 1}


class BadQuestionTests(SimpleTestCase):
    def test_good_question(self):
        self.assertFalse(course_health.bad_question(GOOD))

    def test_bad_questions(self):
        cases = [
            None, {}, {"options": ["a"], "correctAnswer": 0},
            {"options": ["a", "b"]}, {"options": ["a", "b"], "correctAnswer": 2},
            {"options": ["a", "b"], "correctAnswer": -1}, {"options": ["a", "b"], "correctAnswer": "1"},
            {"options": ["a", "b"], "correctAnswer": True}, {"options": ["a", "a"], "correctAnswer": 0},
            {"options": ["a", " "], "correctAnswer": 0}, {"options": "ab", "correctAnswer": 0},
        ]
        for details in cases:
            with self.subTest(details=details):
                self.assertTrue(course_health.bad_question(details))


class Base(TestCase):
    def setUp(self):
        domain = Domain.objects.create(name="Tech", slug="tech", icon="x")
        self.cat = CourseCategory.objects.create(name="Prog", slug="prog", domain=domain)
        self.teacher = User.objects.create_user(email="t@t.com", password="Str0ng-Test-Pass!42")

    def course(self, slug, status="published"):
        return Course.objects.create(
            title=slug, slug=slug, description="d", category=self.cat, difficulty="beginner",
            duration_hours=1, instructor=self.teacher, status=status,
        )

    def enroll(self, course, total, completed):
        for i in range(total):
            user = User.objects.create_user(email=f"{course.slug}{i}@t.com", password="Str0ng-Test-Pass!42")
            CourseEnrollment.objects.create(
                user=user, course=course, status="completed" if i < completed else "active"
            )

    def age(self, course, days):
        Course.objects.filter(pk=course.pk).update(updated_at=timezone.now() - timedelta(days=days))


@override_settings(COURSE_HEALTH_JOB=True)
class RunTests(Base):
    def test_one_row_per_published_course_and_healthy_course_has_no_issues(self):
        ok = self.course("ok")
        self.course("draft-one", status="draft")
        self.assertEqual(course_health.run(), 1)
        row = CourseHealthReport.objects.get()
        self.assertEqual((row.course_id, row.issues), (ok.id, []))

    def test_stale_course(self):
        c = self.course("old")
        self.age(c, 200)
        course_health.run()
        row = CourseHealthReport.objects.get()
        self.assertEqual(row.issues, ["stale"])
        self.assertGreaterEqual(row.stale_days, 200)

    def test_weak_completion_needs_enough_enrolments(self):
        few = self.course("few")
        self.enroll(few, 9, 0)
        weak = self.course("weak")
        self.enroll(weak, 10, 1)
        fine = self.course("fine")
        self.enroll(fine, 10, 5)
        course_health.run()
        by = {r.course.slug: r for r in CourseHealthReport.objects.select_related("course")}
        self.assertEqual(by["few"].issues, [])
        self.assertEqual(by["weak"].issues, ["weak_completion"])
        self.assertEqual((by["weak"].enrolled, by["weak"].completed), (10, 1))
        self.assertEqual(by["fine"].issues, [])

    def test_bad_quiz_questions_listed_and_inactive_cards_ignored(self):
        c = self.course("quiz")
        Card.objects.create(course=c, card_id="q1", card_type="quiz", title="q1", content="c", details=GOOD)
        bad = Card.objects.create(course=c, card_id="q2", card_type="quiz", title="q2", content="c", details={"options": ["a"]})
        Card.objects.create(course=c, card_id="q3", card_type="quiz", title="q3", content="c", details={}, is_active=False)
        Card.objects.create(course=c, card_id="k1", card_type="knowledge", title="k1", content="c", details={})
        course_health.run()
        row = CourseHealthReport.objects.get()
        self.assertEqual(row.issues, ["bad_questions"])
        self.assertEqual(row.bad_card_ids, [bad.id])

    def test_run_twice_same_day_keeps_one_row(self):
        self.course("a")
        course_health.run()
        course_health.run()
        self.assertEqual(CourseHealthReport.objects.count(), 1)

    def test_job_never_changes_the_course(self):
        c = self.course("old")
        self.age(c, 300)
        before = Course.objects.filter(pk=c.pk).values().get()
        course_health.run()
        self.assertEqual(Course.objects.filter(pk=c.pk).values().get(), before)


class SwitchTests(Base):
    @override_settings(COURSE_HEALTH_JOB=False)
    def test_off_writes_nothing(self):
        self.course("a")
        self.assertEqual(course_health.run(), 0)
        out = StringIO()
        call_command("run_course_health", stdout=out)
        self.assertIn("off", out.getvalue())
        self.assertEqual(CourseHealthReport.objects.count(), 0)

    @override_settings(COURSE_HEALTH_JOB=True)
    def test_on_command_writes_rows(self):
        self.course("a")
        out = StringIO()
        call_command("run_course_health", stdout=out)
        self.assertIn("wrote 1", out.getvalue())
        self.assertEqual(CourseHealthReport.objects.count(), 1)


class ViewTests(Base):
    def setUp(self):
        super().setUp()
        self.root = User.objects.create_superuser(email="root@t.local", password="pw12345!")

    def test_refused_for_anonymous_and_learner(self):
        self.assertIn(APIClient().get(URL).status_code, (401, 403))
        c = APIClient()
        c.force_authenticate(self.teacher)
        self.assertEqual(c.get(URL).status_code, 403)

    @override_settings(COURSE_HEALTH_JOB=True)
    def test_admin_sees_only_courses_with_issues_worst_first(self):
        ok = self.course("ok")
        old = self.course("old")
        self.age(old, 400)
        worse = self.course("worse")
        self.age(worse, 400)
        Card.objects.create(course=worse, card_id="q1", card_type="quiz", title="q", content="c", details={})
        course_health.run()
        c = APIClient()
        c.force_authenticate(self.root)
        body = c.get(URL).json()
        self.assertTrue(body["enabled"])
        self.assertEqual([r["title"] for r in body["results"]], ["worse", "old"])
        self.assertEqual(body["results"][0]["issues"], ["stale", "bad_questions"])
        self.assertNotIn(ok.id, [r["course_id"] for r in body["results"]])

    @override_settings(COURSE_HEALTH_JOB=False)
    def test_empty_and_off_state(self):
        c = APIClient()
        c.force_authenticate(self.root)
        self.assertEqual(c.get(URL).json(), {"enabled": False, "results": []})
