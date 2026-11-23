"""Regression test for audit EDU-002: Masar must suggest courses, never auto-enrol."""

from types import SimpleNamespace
from unittest import mock

from django.test import SimpleTestCase
from rest_framework.test import APIRequestFactory, force_authenticate

from api.ai_coach.views import CoachChatView


class MasarDoesNotAutoEnrolTests(SimpleTestCase):
    def _call(self, reply_text):
        course_a = SimpleNamespace(title="SQL for Beginners", slug="sql-for-beginners")
        course_b = SimpleNamespace(title="Excel Essentials", slug="excel-essentials")
        ai = mock.Mock()
        ai.coach_respond_with_course_detection.return_value = {"response": reply_text}
        ctx = mock.Mock()
        ctx.get_coach_context.return_value = {}
        user = SimpleNamespace(id=1, pk=1, is_authenticated=True, is_active=True)

        request = APIRequestFactory().post(
            "/api/v1/ai-coach/chat/", {"message": "I want to learn data"}, format="json"
        )
        force_authenticate(request, user=user)
        with mock.patch("api.ai_coach.views.get_ai_service", return_value=ai), mock.patch(
            "api.ai_coach.views.get_ai_context_service", return_value=ctx
        ), mock.patch("api.ai_coach.views.Course") as course_model, mock.patch(
            "api.ai_coach.views.CourseEnrollment"
        ) as enrollment_model:
            course_model.objects.filter.return_value = [course_a, course_b]
            response = CoachChatView.as_view()(request)
        return response, enrollment_model

    def test_mentioned_courses_are_suggested_not_enrolled(self):
        response, enrollment_model = self._call(
            "Start with SQL for Beginners, then take Excel Essentials."
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [c["slug"] for c in response.data["suggested_courses"]],
            ["sql-for-beginners", "excel-essentials"],
        )
        self.assertEqual(response.data["auto_enrolled"], [])
        self.assertFalse(response.data["bundle_created"])
        enrollment_model.objects.get_or_create.assert_not_called()
        enrollment_model.objects.create.assert_not_called()

    def test_no_mention_no_suggestion(self):
        response, enrollment_model = self._call("Keep practising every day.")
        self.assertEqual(response.data["suggested_courses"], [])
        enrollment_model.objects.get_or_create.assert_not_called()
