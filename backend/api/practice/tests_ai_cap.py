"""F-03: practice submit counts AI calls against the user and answers 503 when the cap is hit."""

import json
import os
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from api.practice.models import PracticeAttempt, PracticeProblem
from services import ai_budget

User = get_user_model()


def capped_service():
    """A fake AI service that asks the real budget before answering, like invoke_model does."""
    svc = mock.Mock()
    svc._call_api.side_effect = lambda **kw: (
        json.dumps({"score": 80, "feedback": "ok", "strengths": [], "improvements": []})
        if ai_budget.reserve_call() is True
        else ""
    )
    return svc


class PracticeAiCapTests(TestCase):
    def setUp(self):
        PracticeProblem.objects.all().delete()
        self.user = User.objects.create_user("cap@example.com", "pw-12345-xx", first_name="A", last_name="B")
        self.problem = PracticeProblem.objects.create(
            title="P", prompt="Explain X", difficulty="beginner", problem_type="written", xp_reward=20
        )
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def _submit(self):
        with mock.patch("api.practice.views.get_ai_service", return_value=capped_service()):
            return self.client.post(
                f"/api/v1/practice/problems/{self.problem.id}/submit/", {"submission": "my answer"}, format="json"
            )

    def test_cap_hit_gives_typed_503_and_saves_nothing(self):
        with mock.patch.dict(os.environ, {"AI_USER_DAILY_CALL_MAX": "0"}):
            response = self._submit()
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["code"], "ai_unavailable")
        self.assertEqual(PracticeAttempt.objects.count(), 0)

    def test_under_cap_works_and_counts_the_user(self):
        response = self._submit()
        self.assertEqual(response.status_code, 201)
        self.assertEqual(PracticeAttempt.objects.count(), 1)
        from api.admin_ai.models import AIUsageDay

        self.assertEqual(AIUsageDay.objects.get(user_id=self.user.id).calls, 1)
        self.assertIsNone(ai_budget._user_id.get())
