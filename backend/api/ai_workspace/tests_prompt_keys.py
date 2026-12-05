"""Chat and hint prompts never carry server-only card keys. Evaluate grades but does not echo them."""

import json
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from api.courses.models import Card, Course, CourseCategory, Domain

User = get_user_model()
MARKER = "KEY-MARKER-123"
DETAILS = {
    "question": "Q?", "options": ["a", "b", "c"],
    "correctAnswer": MARKER, "answers": [MARKER], "solution": MARKER,
    "explanation": MARKER, "is_correct": MARKER,
    "nested": {"solution": MARKER, "is_correct": MARKER},
}


class PromptKeyTests(TestCase):
    def setUp(self):
        domain = Domain.objects.create(name="Tech", slug="tech", icon="x")
        cat = CourseCategory.objects.create(name="Prog", slug="prog", domain=domain)
        teacher = User.objects.create_user(email="t@t.com", password="Str0ng-Test-Pass!42")
        course = Course.objects.create(
            title="Open", slug="open", description="d", category=cat, difficulty="beginner",
            duration_hours=1, instructor=teacher, status="published",
        )
        self.card = Card.objects.create(
            course=course, card_id="qz", card_type="quiz", title="Quiz", content="c",
            order=1, details=dict(DETAILS), details_ar=dict(DETAILS),
        )
        self.client = APIClient()
        self.client.force_authenticate(User.objects.create_user(email="l@t.com", password="Str0ng-Test-Pass!42"))

    def _run(self, path, body=None, reply="ok", query=""):
        ai = mock.Mock()
        ai._call_api.return_value = reply
        with mock.patch("api.ai_workspace.views.get_ai_service", return_value=ai):
            r = self.client.post(f"/api/v1/workspace/{self.card.id}/{path}/{query}", body or {}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        kwargs = ai._call_api.call_args.kwargs
        return r, kwargs["prompt"] + "\n" + kwargs["system_prompt"]

    def test_chat_prompt_has_no_keys(self):
        _, text = self._run("chat", {"message": "help"})
        self.assertIn("Card Details", text)
        self.assertIn("options", text)
        self.assertNotIn(MARKER, text)

    def test_hint_prompt_has_no_keys(self):
        for query in ("", "?lang=ar"):
            _, text = self._run("hint", {"level": 2}, query=query)
            self.assertIn("options", text)
            self.assertNotIn(MARKER, text)

    def test_quiz_unknown_extra_key_absent_from_prompts(self):
        self.card.details = {**DETAILS, "secretNote": MARKER, "choices": [{"text": "a", "isRight": True}]}
        self.card.details_ar = dict(self.card.details)
        self.card.save()
        _, chat = self._run("chat", {"message": "help"})
        _, hint = self._run("hint", {"level": 1})
        for text in (chat, hint):
            self.assertNotIn(MARKER, text)
            self.assertNotIn("secretNote", text)

    def test_system_prompts_forbid_stating_the_answer(self):
        line = "Never state the correct option or answer."
        _, chat = self._run("chat", {"message": "help"})
        _, hint = self._run("hint", {"level": 1})
        _, hint_ar = self._run("hint", {"level": 1}, query="?lang=ar")
        self.assertIn(line, chat)
        self.assertIn(line, hint)
        self.assertIn("لا تذكر الخيار الصحيح أو الإجابة الصحيحة أبداً", hint_ar)

    def test_evaluate_grades_and_response_has_no_key(self):
        reply = json.dumps({"score": 90, "passed": True, "feedback": "good", "correctAnswer": MARKER})
        r, text = self._run("evaluate", {"answer": "b"}, reply=reply)
        body = r.json()["evaluation"]
        self.assertEqual(body["score"], 90)
        self.assertTrue(body["passed"])
        self.assertNotIn("correctAnswer", body)
        self.assertNotIn(MARKER, r.content.decode())
        # evaluate may keep the key in its own prompt: it grades on the server.
        self.assertIn(MARKER, text)
