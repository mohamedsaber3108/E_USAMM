"""Chat failure gives a typed 503 ai_unavailable, with no traceback. AI calls are mocked."""

import json
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIRequestFactory, force_authenticate

from api.ai_coach.views import CoachChatView
from services.ai_service import COACH_FALLBACK_TEXT

User = get_user_model()


class CoachChatUnavailableTests(TestCase):
    def setUp(self):
        self.learner = User.objects.create_user(email="l@t.com", password="pw12345!")

    def _chat(self, **ai_kwargs):
        ai = mock.Mock()
        ai.coach_respond_with_course_detection.configure_mock(**ai_kwargs)
        ctx = mock.Mock()
        ctx.get_coach_context.return_value = {}
        request = APIRequestFactory().post("/api/v1/ai-coach/chat/", {"message": "hi"}, format="json")
        force_authenticate(request, user=self.learner)
        with mock.patch("api.ai_coach.views.get_ai_service", return_value=ai), mock.patch(
            "api.ai_coach.views.get_ai_context_service", return_value=ctx
        ):
            response = CoachChatView.as_view()(request)
        response.render()
        return response

    def _assert_typed_503(self, response):
        self.assertEqual(response.status_code, 503)
        body = json.loads(response.content)
        self.assertEqual(set(body), {"code", "detail"})
        self.assertEqual(body["code"], "ai_unavailable")
        text = response.content.decode()
        self.assertNotIn("Traceback", text)
        self.assertNotIn("boom", text)

    def test_exception_gives_503(self):
        self._assert_typed_503(self._chat(side_effect=RuntimeError("boom")))

    def test_fallback_text_gives_503(self):
        self._assert_typed_503(self._chat(return_value={"response": COACH_FALLBACK_TEXT}))

    def test_empty_reply_gives_503(self):
        self._assert_typed_503(self._chat(return_value={"response": ""}))

    def test_good_reply_still_200(self):
        response = self._chat(return_value={"response": "Try a course."})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["response"], "Try a course.")
