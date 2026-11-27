"""T-05c: coach views count AI calls against the user and answer 503 when no real answer comes."""

import json
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIRequestFactory, force_authenticate

from api.ai_coach.models import CoachSession
from api.ai_coach.views import CoachChatView, CoachSessionViewSet
from services import ai_budget
from services.ai_service import COACH_FALLBACK_TEXT

User = get_user_model()
PASSWORD = "Str0ng-Test-Pass!42"


class CoachCapTests(TestCase):
    def setUp(self):
        self.learner = User.objects.create_user(email="l@t.com", password=PASSWORD)

    def test_chat_counts_against_the_user(self):
        seen = []
        ai = mock.Mock()
        ai.coach_respond_with_course_detection.side_effect = lambda **kw: seen.append(ai_budget._user_id.get()) or {"response": "hello"}
        ctx = mock.Mock()
        ctx.get_coach_context.return_value = {}
        request = APIRequestFactory().post("/api/v1/ai-coach/chat/", {"message": "hi"}, format="json")
        force_authenticate(request, user=self.learner)
        with mock.patch("api.ai_coach.views.get_ai_service", return_value=ai), mock.patch(
            "api.ai_coach.views.get_ai_context_service", return_value=ctx
        ):
            response = CoachChatView.as_view()(request)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(seen, [self.learner.id])
        self.assertIsNone(ai_budget._user_id.get())

    def _send(self, reply):
        session = CoachSession.objects.create(user=self.learner)
        seen = []

        def fake(_self, *args):
            seen.append(ai_budget._user_id.get())
            return reply

        request = APIRequestFactory().post(f"/api/v1/ai-coach/sessions/{session.pk}/message/", {"message": "hi"}, format="json")
        force_authenticate(request, user=self.learner)
        with mock.patch.object(CoachSessionViewSet, "_get_ai_response", fake):
            response = CoachSessionViewSet.as_view({"post": "send_message"})(request, pk=session.pk)
        response.render()
        session.refresh_from_db()
        return response, seen, session

    def test_session_message_capped_gives_typed_503_and_saves_nothing(self):
        response, seen, session = self._send(COACH_FALLBACK_TEXT)
        self.assertEqual(response.status_code, 503)
        self.assertEqual(json.loads(response.content)["code"], "ai_unavailable")
        self.assertEqual(seen, [self.learner.id])
        self.assertEqual(session.messages, [])

    def test_session_message_with_answer_is_200(self):
        response, seen, session = self._send("a real answer")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(session.messages), 2)
