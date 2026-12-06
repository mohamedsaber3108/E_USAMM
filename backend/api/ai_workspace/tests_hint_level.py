"""The server picks the hint level. The client can only lower it. No answer key reaches the prompt."""

from datetime import timedelta
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from api.ai_workspace.models import WorkspaceSession
from services.card_public import SERVER_ONLY_KEYS
from api.courses.models import Card, CardAttempt, Course, CourseCategory, CourseEnrollment, Domain

User = get_user_model()
KEYS = ["KEY-ANS-111", "KEY-SOL-222", "KEY-EXP-333", "KEY-RUB-444", "KEY-OUT-555"]
DETAILS = {
    "question": "Q?", "options": ["a", "b", "c"],
    "correctAnswer": KEYS[0], "solution": KEYS[1], "expected_output": KEYS[2],
    "rubric": KEYS[3], "hidden_tests": [KEYS[4]],
}


class HintLevelTests(TestCase):
    def setUp(self):
        domain = Domain.objects.create(name="Tech", slug="tech", icon="x")
        cat = CourseCategory.objects.create(name="Prog", slug="prog", domain=domain)
        teacher = User.objects.create_user(email="t@t.com", password="Str0ng-Test-Pass!42")
        self.course = Course.objects.create(
            title="Open", slug="open", description="d", category=cat, difficulty="beginner",
            duration_hours=1, instructor=teacher, status="published",
        )
        self.card = Card.objects.create(
            course=self.course, card_id="qz", card_type="quiz", title="Quiz", content="c",
            order=1, details=dict(DETAILS), details_ar=dict(DETAILS),
        )
        self.user = User.objects.create_user(email="l@t.com", password="Str0ng-Test-Pass!42")
        self.enrollment = CourseEnrollment.objects.create(user=self.user, course=self.course)
        self.client = APIClient()
        self.client.force_authenticate(self.user)
        cache.clear()  # throttle counters live in the cache

    def _attempts(self, n):
        for _ in range(n):
            CardAttempt.objects.create(enrollment=self.enrollment, card=self.card)

    def _hint(self, body=None):
        ai = mock.Mock()
        ai._call_api.return_value = "a hint"
        with mock.patch("api.ai_workspace.views.get_ai_service", return_value=ai):
            r = self.client.post(f"/api/v1/workspace/{self.card.id}/hint/", body or {}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        kwargs = ai._call_api.call_args.kwargs
        return r.json(), kwargs["prompt"] + "\n" + kwargs["system_prompt"]

    def test_client_cannot_raise_level_on_first_attempt(self):
        for asked in (3, 2, 99, "3", True):
            data, _ = self._hint({"level": asked})
            self.assertEqual(data["level"], 1, asked)

    def test_level_rises_with_attempts(self):
        self.assertEqual(self._hint()[0]["level"], 1)
        self._attempts(1)
        self.assertEqual(self._hint()[0]["level"], 2)
        self._attempts(2)
        self.assertEqual(self._hint()[0]["level"], 3)

    def test_level_rises_with_time_since_first_attempt(self):
        self._attempts(1)
        CardAttempt.objects.update(created_at=timezone.now() - timedelta(seconds=1000))
        self.assertEqual(self._hint()[0]["level"], 3)

    def test_client_can_lower_level(self):
        self._attempts(3)
        self.assertEqual(self._hint({"level": 1})[0]["level"], 1)
        self.assertEqual(self._hint({"level": 2})[0]["level"], 2)
        self.assertEqual(self._hint({"level": 3})[0]["level"], 3)

    def test_other_users_attempts_do_not_count(self):
        other = User.objects.create_user(email="o@t.com", password="Str0ng-Test-Pass!42")
        enr = CourseEnrollment.objects.create(user=other, course=self.course)
        for _ in range(5):
            CardAttempt.objects.create(enrollment=enr, card=self.card)
        self.assertEqual(self._hint()[0]["level"], 1)

    def test_prompt_has_no_answer_key(self):
        self._attempts(3)
        for body in ({}, {"level": 3}):
            _, text = self._hint(body)
            self.assertIn("options", text)
            for key in KEYS:  # marker values only; plain words like "solution" may be system text
                self.assertNotIn(key, text)

    def test_prompt_has_no_server_only_marker(self):
        """Every server-only key carries a unique marker; none may reach the prompt."""
        markers = {k: f"MRK-{i}-{k.upper()}-ZZ" for i, k in enumerate(sorted(SERVER_ONLY_KEYS))}
        details = {"question": "PUBLIC-Q?", "options": ["opt-a", "opt-b"], **markers}
        # Quiz uses the allow-list; code uses strip_server_only.
        for card_type in ("quiz", "code"):
            card = Card.objects.create(
                course=self.course, card_id=f"m-{card_type}", card_type=card_type, title="T",
                content="c", order=5, details=dict(details), details_ar=dict(details),
            )
            for lang in ("en", "ar"):
                ai = mock.Mock()
                ai._call_api.return_value = "a hint"
                with mock.patch("api.ai_workspace.views.get_ai_service", return_value=ai):
                    r = self.client.post(
                        f"/api/v1/workspace/{card.id}/hint/?lang={lang}", {"level": 3}, format="json"
                    )
                self.assertEqual(r.status_code, 200, r.content)
                kw = ai._call_api.call_args.kwargs
                text = kw["prompt"] + "\n" + kw["system_prompt"]
                self.assertIn("PUBLIC-Q?", text)
                for key, marker in markers.items():
                    self.assertNotIn(marker, text, f"{card_type}/{lang}: {key}")

    def test_attempts_counter_alone_sets_level(self):
        """No CardAttempt rows, so the time branch cannot apply: only session.attempts counts."""
        session = WorkspaceSession.objects.create(user=self.user, card=self.card, course=self.course)
        self.assertFalse(CardAttempt.objects.exists())
        for attempts, level in ((0, 1), (1, 2), (2, 2), (3, 3), (7, 3)):
            session.attempts = attempts
            session.save(update_fields=["attempts"])
            self.assertEqual(self._hint()[0]["level"], level, attempts)

    def test_hint_is_throttled_per_user(self):
        cache.clear()
        ai = mock.Mock()
        ai._call_api.return_value = "a hint"
        url = f"/api/v1/workspace/{self.card.id}/hint/"
        with mock.patch("api.ai_workspace.views.get_ai_service", return_value=ai):
            for i in range(20):
                self.assertEqual(self.client.post(url, {}, format="json").status_code, 200, i)
            self.assertEqual(self.client.post(url, {}, format="json").status_code, 429)
            # Another user has their own counter.
            other = User.objects.create_user(email="o2@t.com", password="Str0ng-Test-Pass!42")
            c2 = APIClient()
            c2.force_authenticate(other)
            self.assertEqual(c2.post(url, {}, format="json").status_code, 200)
        self.assertEqual(ai._call_api.call_count, 21)

    def test_level_is_logged(self):
        self._attempts(1)
        with self.assertLogs("api.ai_workspace.views", level="INFO") as cm:
            self._hint({"level": 3})
        line = [m for m in cm.output if "hint level chosen" in m][0]
        self.assertIn(f"user={self.user.id}", line)
        self.assertIn(f"card={self.card.id}", line)
        self.assertIn("requested=3", line)
        self.assertIn("level=2", line)
