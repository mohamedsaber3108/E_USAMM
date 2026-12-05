"""F-03: workspace chat, evaluate and hint count AI calls per user and answer 503 when the cap is hit."""

import os
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from api.courses.models import Card, Course, CourseCategory, Domain
from services import ai_budget

User = get_user_model()
PASSWORD = "Str0ng-Test-Pass!42"


def capped_service(reply):
    """A fake AI service that asks the real budget before answering, like invoke_model does."""
    svc = mock.Mock()
    svc._call_api.side_effect = lambda **kw: reply if ai_budget.reserve_call() is True else ""
    return svc


class WorkspaceAiCapTests(TestCase):
    def setUp(self):
        domain = Domain.objects.create(name="Tech", slug="tech", icon="x")
        cat = CourseCategory.objects.create(name="Prog", slug="prog", domain=domain)
        teacher = User.objects.create_user(email="t@t.com", password=PASSWORD)
        course = Course.objects.create(
            title="C", slug="c", description="d", category=cat, difficulty="beginner",
            duration_hours=1, instructor=teacher, status="published",
        )
        self.card = Card.objects.create(
            course=course, card_id="k1", card_type="knowledge", title="Card", content="content", order=1
        )
        self.learner = User.objects.create_user(email="l@t.com", password=PASSWORD)
        self.client = APIClient()
        self.client.force_authenticate(self.learner)

    def _post(self, name, body, reply):
        with mock.patch("api.ai_workspace.views.get_ai_service", return_value=capped_service(reply)):
            return self.client.post(f"/api/v1/workspace/{self.card.id}/{name}/", body, format="json")

    def _cases(self):
        return [
            ("chat", {"message": "hi"}, "a real answer"),
            ("evaluate", {"answer": "my answer"}, '{"score": 80, "feedback": "ok"}'),
            ("hint", {"level": 1}, "a real hint"),
        ]

    def test_cap_hit_gives_typed_503(self):
        for name, body, reply in self._cases():
            with self.subTest(view=name), mock.patch.dict(os.environ, {"AI_USER_DAILY_CALL_MAX": "0"}):
                response = self._post(name, body, reply)
                self.assertEqual(response.status_code, 503)
                self.assertEqual(response.json()["code"], "ai_unavailable")

    def test_under_cap_works(self):
        for name, body, reply in self._cases():
            with self.subTest(view=name):
                response = self._post(name, body, reply)
                self.assertEqual(response.status_code, 200, response.content)
        self.assertIsNone(ai_budget._user_id.get())
