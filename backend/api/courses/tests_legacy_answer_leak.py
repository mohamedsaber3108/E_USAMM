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

    def reveal(self, card, client=None):
        return (client or self.client).post(f"/api/v1/cards/{card.id}/reveal/")

    def complete(self, card, answer, **extra):
        return self.client.post(f"/api/v1/cards/{card.id}/complete/", {"user_answer": answer}, format="json", **extra)

    def test_complete_returns_result_after_answer(self):
        self.reveal(self.quiz)
        r = self.complete(self.quiz, 0)
        self.assertEqual(r.status_code, 200, r.content)
        body = r.json()
        self.assertIs(body["correct"], False)
        self.assertEqual(body["correct_answer"], 1)
        self.assertEqual(body["explanation"], "why")
        self.assertEqual(body["wrongAnswerExplanations"], ["x", "y", "z"])

    # --- round 2: every learner path, allow-list, complete hardening ---

    def make_leaky_quiz(self, **kw):
        details = {
            "question": "Q?", "options": ["a", "b"], "correct_answer": 0, "answer": "a", "answers": ["a"],
            "unknown_new_key": "SECRET-NEW",
            "items": [{"label": "l", "correctAnswer": 1, "solution": "SECRET-DICT"}],
        }
        base = dict(course=self.course, card_id="lk", card_type="quiz", title="L", content="c",
                    order=11, details=details, is_preview=True)
        base.update(kw)
        return Card.objects.create(**base)

    def assert_clean(self, payload):
        text = json.dumps(payload)
        for bad in ("correct_answer", '"answer"', '"answers"', "SECRET-NEW", "SECRET-DICT", "correctAnswer"):
            self.assertNotIn(bad, text)

    def test_quiz_allow_list_on_content(self):
        card = self.make_leaky_quiz()
        r = self.client.get(f"/api/v1/courses/{self.course.slug}/content/")
        row = next(c for c in r.json()["cards"] if c["id"] == card.id)
        self.assert_clean(row["details"])
        self.assertEqual(row["details"]["options"], ["a", "b"])
        self.assertEqual(row["details"]["items"], [{"label": "l"}])

    def test_preview_endpoint_and_course_detail_are_clean(self):
        self.make_leaky_quiz()
        anon = APIClient()
        r = anon.get(f"/api/v1/courses/{self.course.slug}/preview/")
        self.assertEqual(r.status_code, 200, r.content)
        self.assert_clean(r.json())
        d = anon.get(f"/api/v1/courses/{self.course.slug}/")
        self.assertEqual(d.status_code, 200, d.content)
        self.assertTrue(d.json().get("preview_cards"))
        self.assert_clean(d.json()["preview_cards"])

    def test_serializers_without_request_fail_closed(self):
        from api.courses.serializers import CardSerializer, CardWithProgressSerializer

        card = self.make_leaky_quiz()
        self.assert_clean(CardSerializer(card, context={}).data)
        self.assert_clean(CardWithProgressSerializer(card, context={}).data)

    def test_card_with_progress_serializer_is_clean_for_learner(self):
        from types import SimpleNamespace

        from api.courses.serializers import CardWithProgressSerializer

        card = self.make_leaky_quiz()
        request = SimpleNamespace(user=self.learner, META={}, GET={})
        enrollment = CourseEnrollment.objects.get(user=self.learner, course=self.course)
        data = CardWithProgressSerializer(card, context={"request": request, "enrollment": enrollment}).data
        self.assert_clean(data["details"])

    def test_guided_course_is_clean(self):
        Course.objects.filter(pk=self.course.pk).update(learning_mode="guided")
        Card.objects.filter(pk__in=[self.quiz.pk, self.know.pk]).update(order=50)
        card = self.make_leaky_quiz(order=1)
        r = self.client.get(f"/api/v1/courses/{self.course.slug}/content/")
        rows = {c["id"]: c for c in r.json()["cards"]}
        self.assertFalse(rows[card.id]["locked"])
        self.assert_clean(rows[card.id]["details"])
        self.assertIsNone(rows[self.quiz.id]["details"])

    def test_complete_needs_the_card_opened_first(self):
        r = self.complete(self.quiz, 1)
        self.assertEqual(r.status_code, 409)
        self.assertNotIn("correct_answer", r.json())

    def test_complete_rejects_bad_answers(self):
        self.reveal(self.quiz)
        for bad in (True, False, 3, 99, -1, "1", 1.5):
            r = self.complete(self.quiz, bad)
            self.assertEqual(r.status_code, 400, bad)
            self.assertNotIn("correct_answer", r.json())

    def test_double_complete_returns_stored_result_and_no_new_xp(self):
        from api.courses.models import CardProgress
        from api.gamification.models import XPTransaction

        self.reveal(self.quiz)
        first = self.complete(self.quiz, 0)
        self.assertEqual(first.status_code, 200, first.content)
        xp = XPTransaction.objects.filter(user=self.learner, source="card_complete").count()
        second = self.complete(self.quiz, 1)
        self.assertEqual(second.status_code, 200, second.content)
        body = second.json()
        self.assertIs(body["is_correct"], False)
        self.assertEqual(body["correct_answer"], 1)
        self.assertNotIn("gamification", body)
        self.assertEqual(XPTransaction.objects.filter(user=self.learner, source="card_complete").count(), xp)
        progress = CardProgress.objects.get(card=self.quiz)
        self.assertEqual(progress.user_answer, 0)
        self.assertIs(progress.is_correct, False)

    def test_complete_on_a_knowledge_card(self):
        self.reveal(self.know)
        r = self.complete(self.know, "done")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertIsNone(r.json()["correct_answer"])
        self.assertIsNone(r.json()["is_correct"])

    def test_complete_on_a_quiz_without_a_key(self):
        card = Card.objects.create(course=self.course, card_id="nk", card_type="quiz", title="N", content="c",
                                   order=12, details={"question": "Q?", "options": ["a", "b"]})
        self.reveal(card)
        r = self.complete(card, 1)
        self.assertEqual(r.status_code, 200, r.content)
        self.assertIsNone(r.json()["correct_answer"])
        self.assertIsNone(r.json()["is_correct"])

    def test_complete_with_empty_details_ar_uses_english(self):
        card = Card.objects.create(course=self.course, card_id="ea", card_type="quiz", title="E", content="c",
                                   order=13, details=dict(DETAILS), details_ar={})
        self.reveal(card)
        r = self.complete(card, 0, HTTP_ACCEPT_LANGUAGE="ar")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()["explanation"], "why")

    def test_complete_explains_in_arabic(self):
        ar = dict(DETAILS, explanation="لأن", wrongAnswerExplanations=["س", "ص", "ع"])
        card = Card.objects.create(course=self.course, card_id="ar", card_type="quiz", title="A", content="c",
                                   order=14, details=dict(DETAILS), details_ar=ar)
        self.reveal(card)
        r = self.complete(card, 0, HTTP_ACCEPT_LANGUAGE="ar")
        self.assertEqual(r.json()["explanation"], "لأن")
        self.assertEqual(r.json()["wrongAnswerExplanations"], ["س", "ص", "ع"])
        self.assertEqual(r.json()["correct_answer"], 1)

    def test_reveal_has_no_answer(self):
        r = self.client.post(f"/api/v1/cards/{self.quiz.id}/reveal/")
        self.assertNotIn("correct_answer", r.json())

    def test_answer_like_item_keys_are_removed(self):
        from services.card_public import public_details

        for key in ("isRight", "right", "isAnswer", "is_answer", "isCorrect", "ISCORRECT"):
            out = public_details("quiz", {"items": [{"text": "a", key: True}, {"text": "b", key: False}]})
            self.assertEqual(out["items"], [{"text": "a"}, {"text": "b"}], key)
        # A matching card keeps its right-hand column (a list, not a flag).
        out = public_details("quiz", {"left": ["a"], "right": ["x"]})
        self.assertEqual(out["right"], ["x"])

    def test_double_complete_awards_one_xp(self):
        from api.gamification.models import XPTransaction

        self.reveal(self.quiz)
        self.assertEqual(self.complete(self.quiz, 1).status_code, 200)
        self.assertEqual(self.complete(self.quiz, 1).status_code, 200)
        # SQLite ignores select_for_update, so this checks the sequential path only.
        self.assertEqual(XPTransaction.objects.filter(user=self.learner, source="card_complete").count(), 1)

    def test_bad_shapes_do_not_crash(self):
        bad = Card.objects.create(course=self.course, card_id="bs", card_type="quiz", title="B", content="c",
                                  order=20, details=["x"], details_ar="oops")
        opts = Card.objects.create(course=self.course, card_id="bo", card_type="quiz", title="O", content="c",
                                   order=21, details={"question": "Q", "options": "abc", "correctAnswer": 0})
        for lang in ("en", "ar"):
            r = self.client.get(f"/api/v1/courses/{self.course.slug}/content/", HTTP_ACCEPT_LANGUAGE=lang)
            self.assertEqual(r.status_code, 200, r.content)
            row = next(c for c in r.json()["cards"] if c["id"] == bad.id)
            self.assertEqual(row["details"], {})
        for card, answer in ((bad, 0), (opts, 0)):
            self.reveal(card)
            r = self.complete(card, answer)
            self.assertIn(r.status_code, (200, 400), r.content)
