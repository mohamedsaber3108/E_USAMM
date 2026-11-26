"""Regression test for audit EDU-002: Masar must suggest courses, never auto-enrol.

Uses the test database so the assertions are on real row counts. The AI call is mocked
(no network).
"""

from decimal import Decimal
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIRequestFactory, force_authenticate

from api.ai_coach.views import CoachChatView
from api.courses.models import Course, CourseBundle, CourseCategory, CourseEnrollment

User = get_user_model()


class MasarDoesNotAutoEnrolTests(TestCase):
    def setUp(self):
        # Course post_save signals enqueue jobs; there is no Redis in tests.
        patcher = mock.patch("django_rq.get_queue")
        patcher.start()
        self.addCleanup(patcher.stop)

        self.instructor = User.objects.create_user(email="i@t.com", password="pw12345!", first_name="I", last_name="N")
        self.learner = User.objects.create_user(email="l@t.com", password="pw12345!")
        cat = CourseCategory.objects.create(name="Tech", slug="tech")
        self.paid = self._course("SQL for Beginners", "sql-for-beginners", cat, "one_time", "49.00")
        self.paid2 = self._course("Excel Essentials", "excel-essentials", cat, "one_time", "59.00")

    def _course(self, title, slug, cat, ptype, price):
        return Course.objects.create(
            title=title, slug=slug, description="d", category=cat, instructor=self.instructor,
            status="published", duration_hours=2, pricing_type=ptype, price=Decimal(price), currency="EGP",
        )

    def _chat(self, reply_text):
        ai = mock.Mock()
        ai.coach_respond_with_course_detection.return_value = {"response": reply_text}
        ctx = mock.Mock()
        ctx.get_coach_context.return_value = {}
        request = APIRequestFactory().post(
            "/api/v1/ai-coach/chat/", {"message": "I want to learn data"}, format="json"
        )
        force_authenticate(request, user=self.learner)
        with mock.patch("api.ai_coach.views.get_ai_service", return_value=ai), mock.patch(
            "api.ai_coach.views.get_ai_context_service", return_value=ctx
        ):
            return CoachChatView.as_view()(request)

    def test_one_paid_course_named_creates_no_enrolment_and_no_bundle(self):
        enrol_before, bundle_before = CourseEnrollment.objects.count(), CourseBundle.objects.count()
        response = self._chat("I suggest SQL for Beginners to start.")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(CourseEnrollment.objects.count(), enrol_before)
        self.assertEqual(CourseBundle.objects.count(), bundle_before)
        self.assertEqual(CourseEnrollment.objects.filter(user=self.learner).count(), 0)
        self.assertEqual([c["slug"] for c in response.data["suggested_courses"]], ["sql-for-beginners"])
        self.assertIn("SQL for Beginners", response.data["suggested_courses"][0]["reason"])

    def test_two_paid_courses_named_create_no_enrolment_and_no_bundle(self):
        enrol_before, bundle_before = CourseEnrollment.objects.count(), CourseBundle.objects.count()
        response = self._chat("Start with SQL for Beginners.\nThen take Excel Essentials.")
        self.assertEqual(CourseEnrollment.objects.count(), enrol_before)
        self.assertEqual(CourseBundle.objects.count(), bundle_before)
        self.assertEqual(
            sorted(c["slug"] for c in response.data["suggested_courses"]),
            ["excel-essentials", "sql-for-beginners"],
        )
        self.assertEqual(response.data["auto_enrolled"], [])
        self.assertFalse(response.data["bundle_created"])
        for c in response.data["suggested_courses"]:
            self.assertEqual(set(c), {"title", "slug", "reason"})

    def test_no_mention_no_suggestion(self):
        response = self._chat("Keep practising every day.")
        self.assertEqual(response.data["suggested_courses"], [])
        self.assertEqual(CourseEnrollment.objects.count(), 0)
        self.assertEqual(CourseBundle.objects.count(), 0)
