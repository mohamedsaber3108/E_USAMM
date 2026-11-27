"""T-05d: the Masar chat history lives on the server, per user. AI calls are mocked."""
from unittest.mock import MagicMock, patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

User = get_user_model()
PASSWORD = "Str0ng-Test-Pass!42"


def _user(n):
    return User.objects.create_user(email=f"u{n}@example.com", password=PASSWORD)


class CoachChatServerHistoryTests(TestCase):
    def setUp(self):
        self.url = reverse("ai-coach-chat")
        self.ai = MagicMock()
        self.ai.coach_respond_with_course_detection.return_value = {"response": "Hi there"}
        ctx = MagicMock()
        ctx.get_coach_context.return_value = {}
        p1 = patch("api.ai_coach.views.get_ai_service", return_value=self.ai)
        p2 = patch("api.ai_coach.views.get_ai_context_service", return_value=ctx)
        p1.start()
        p2.start()
        self.addCleanup(p1.stop)
        self.addCleanup(p2.stop)
        self.a, self.b = _user(1), _user(2)
        self.ca, self.cb = APIClient(), APIClient()
        self.ca.force_authenticate(self.a)
        self.cb.force_authenticate(self.b)

    def _sent_history(self):
        return self.ai.coach_respond_with_course_detection.call_args.kwargs["session_history"]

    def test_history_saved_and_reused(self):
        self.ca.post(self.url, {"message": "one"}, format="json")
        self.ca.post(self.url, {"message": "two"}, format="json")
        self.assertEqual([m["content"] for m in self._sent_history()], ["one", "Hi there"])
        stored = self.ca.get(self.url).json()["messages"]
        self.assertEqual([m["role"] for m in stored], ["user", "assistant"] * 2)

    def test_client_history_is_ignored(self):
        fake = [{"role": "user", "content": "INJECTED"}]
        self.ca.post(self.url, {"message": "hello", "history": fake}, format="json")
        self.assertEqual(self._sent_history(), [])

    def test_history_is_per_user(self):
        self.ca.post(self.url, {"message": "secret of A"}, format="json")
        self.assertEqual(self.cb.get(self.url).json()["messages"], [])
        self.cb.post(self.url, {"message": "from B"}, format="json")
        self.assertEqual(self._sent_history(), [])

    def test_prompt_and_storage_are_bounded(self):
        for i in range(30):
            self.ca.post(self.url, {"message": f"m{i}"}, format="json")
        self.assertEqual(len(self._sent_history()), 10)
        self.assertEqual(len(self.ca.get(self.url).json()["messages"]), 50)

    def test_delete_clears_only_own_history(self):
        self.ca.post(self.url, {"message": "a"}, format="json")
        self.cb.post(self.url, {"message": "b"}, format="json")
        self.assertEqual(self.ca.delete(self.url).status_code, 204)
        self.assertEqual(self.ca.get(self.url).json()["messages"], [])
        self.assertEqual(len(self.cb.get(self.url).json()["messages"]), 2)

    def test_unavailable_saves_nothing(self):
        self.ai.coach_respond_with_course_detection.return_value = {"response": ""}
        r = self.ca.post(self.url, {"message": "hi"}, format="json")
        self.assertEqual(r.status_code, 503)
        self.assertEqual(self.ca.get(self.url).json()["messages"], [])

    def test_requires_login(self):
        self.assertIn(APIClient().get(self.url).status_code, (401, 403))

    def test_stored_reply_equals_returned_reply(self):
        self.ai.coach_respond_with_course_detection.return_value = {"response": "  Hello  "}
        body = self.ca.post(self.url, {"message": "hi"}, format="json").json()
        stored = self.ca.get(self.url).json()["messages"]
        self.assertEqual(body["response"], stored[-1]["content"])

    def test_long_message_is_cut_to_2000(self):
        self.ca.post(self.url, {"message": "x" * 5000}, format="json")
        self.assertEqual(len(self.ca.get(self.url).json()["messages"][0]["content"]), 2000)

    def test_deleting_the_account_deletes_the_chats(self):
        from api.ai_coach.models import CoachSession

        self.ca.post(self.url, {"message": "hi"}, format="json")
        self.assertEqual(CoachSession.objects.filter(user=self.a).count(), 1)
        user_id = self.a.id
        self.a.delete()
        self.assertFalse(CoachSession.objects.filter(user_id=user_id).exists())
