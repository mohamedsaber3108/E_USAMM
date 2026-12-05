"""Legacy card payloads never carry answer keys for learners (P02 task 15)."""

import json

from django.test import TestCase
from rest_framework.test import APIClient

from django.contrib.auth import get_user_model

from api.courses.models import Card, Course, CourseCategory, CourseEnrollment, Domain

User = get_user_model()
PASSWORD = "Str0ng-Test-Pass!42"

KEYS = ("correctAnswer", "solution", "explanation", "is_correct", "wrongAnswerExplanations")
DETAILS = {
    "question": "Q?", "options": ["a", "b", "c"], "correctAnswer": 1,
    "explanation": "why", "wrongAnswerExplanations": ["x", "y", "z"],
    "nested": {"solution": "s", "is_correct": True},
}


class LegacyAnswerLeakTests(TestCase):
    def setUp(self):
        domain = Domain.objects.create(name="Tech", slug="tech", icon="x")
        cat = CourseCategory.objects.create(name="Prog", slug="prog", domain=domain)
        teacher = User.objects.create_user(email="t@t.com", password=PASSWORD)
        self.course = Course.objects.create(
            title="Open", slug="open", description="d", category=cat, difficulty="beginner",
            duration_hours=1, instructor=teacher, status="published", learning_mode="browse",
        )
        self.learner = User.objects.create_user(email="l@t.com", password=PASSWORD)
        CourseEnrollment.objects.create(user=self.learner, course=self.course)
        self.client = APIClient()
        self.client.force_authenticate(self.learner)
        self.quiz = Card.objects.create(
            course=self.course, card_id="qz", card_type="quiz", title="Quiz", content="c",
            order=9, details=dict(DETAILS), details_ar=dict(DETAILS),
        )
        self.know = Card.objects.create(
            course=self.course, card_id="kn", card_type="knowledge", title="K", content="c",
            order=10, details={"explanation": "lesson text", "example": "e"},
        )

    def quiz_row(self, client):
        r = client.get(f"/api/v1/courses/{self.course.slug}/content/")
        self.assertEqual(r.status_code, 200, r.content)
        return next(c for c in r.json()["cards"] if c["id"] == self.quiz.id), r.json()

    def test_learner_content_has_no_keys(self):
        row, data = self.quiz_row(self.client)
        text = json.dumps(row["details"])
        for k in KEYS:
            self.assertNotIn(k, text)
        self.assertEqual(row["details"]["options"], ["a", "b", "c"])
        know = next(c for c in data["cards"] if c["id"] == self.know.id)
        self.assertEqual(know["details"]["explanation"], "lesson text")

    def test_learner_arabic_has_no_keys(self):
        r = self.client.get(f"/api/v1/courses/{self.course.slug}/content/", HTTP_ACCEPT_LANGUAGE="ar")
        row = next(c for c in r.json()["cards"] if c["id"] == self.quiz.id)
        for k in KEYS:
            self.assertNotIn(k, json.dumps(row["details"]))

    def test_staff_keeps_details(self):
        staff = User.objects.create_user(email="s@t.com", password=PASSWORD, is_staff=True)
        CourseEnrollment.objects.create(user=staff, course=self.course)
        c = APIClient()
        c.force_authenticate(staff)
        r = c.get(f"/api/v1/courses/{self.course.slug}/content/")
        self.assertEqual(r.status_code, 200, r.content)
        row = next(x for x in r.json()["cards"] if x["id"] == self.quiz.id)
        self.assertEqual(row["details"]["correctAnswer"], 1)

    def test_complete_returns_result_after_answer(self):
        r = self.client.post(f"/api/v1/cards/{self.quiz.id}/complete/", {"user_answer": 0}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        body = r.json()
        self.assertIs(body["correct"], False)
        self.assertEqual(body["correct_answer"], 1)
        self.assertEqual(body["explanation"], "why")
        self.assertEqual(body["wrongAnswerExplanations"], ["x", "y", "z"])
        r2 = self.client.post(f"/api/v1/cards/{self.quiz.id}/complete/", {"user_answer": 1}, format="json")
        self.assertIs(r2.json()["correct"], True)

    def test_reveal_has_no_answer(self):
        r = self.client.post(f"/api/v1/cards/{self.quiz.id}/reveal/")
        self.assertNotIn("correct_answer", r.json())
