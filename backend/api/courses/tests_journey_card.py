"""P02 task 3: learner-safe journey card read."""

from django.test import override_settings
from rest_framework.test import APIClient

from api.courses.models import Card, Course
from api.courses.tests_journey_service import JourneyServiceBase, User
from services.card_public import SERVER_ONLY_KEYS, strip_server_only


def card_url(slug, card):
    return f"/api/v1/courses/{slug}/journey/card/{card.id}/"


@override_settings(JOURNEY_V2_ENABLED=True)
class JourneyCardReadTests(JourneyServiceBase):
    def setUp(self):
        super().setUp()
        self.client = APIClient()
        self.client.force_authenticate(self.learner)
        self.slug = self.course.slug
        self.a2.variant = "mcq"
        self.a2.details = {
            "options": ["A", "B"], "explanation": "why", "correctAnswer": 1, "solution": "s",
            "hidden_tests": ["t"], "rubric": "r",
            "nested": {"options": [{"text": "x", "correctOrder": [1], "blanks_answers": ["z"]}]},
        }
        self.a2.details_ar = {"options": ["ا", "ب"], "correct_answer": 1, "answer": "ب", "correctPairs": [[0, 1]]}
        self.a2.save()

    def get(self, card, client=None):
        return (client or self.client).get(card_url(self.slug, card))

    def test_answer_keys_are_removed_everywhere(self):
        r = self.get(self.a2)
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertEqual((body["id"], body["type"], body["variant"]), (self.a2.id, "quiz", "mcq"))
        self.assertIn("phase", body)
        self.assertEqual(body["details"]["options"], ["A", "B"])
        self.assertEqual(body["details"]["explanation"], "why")
        self.assertEqual(body["details_ar"], {"options": ["ا", "ب"]})
        self.assertEqual(body["details"]["nested"], {"options": [{"text": "x"}]})
        text = r.content.decode()
        for key in SERVER_ONLY_KEYS:
            self.assertNotIn(f'"{key}"', text)

    def test_source_card_is_not_changed(self):
        self.get(self.a2)
        self.a2.refresh_from_db()
        self.assertEqual(self.a2.details["correctAnswer"], 1)

    def test_strip_leaves_other_values(self):
        self.assertEqual(strip_server_only([1, "a", None, {"answer": 1, "k": [{"rubric": 1, "v": 2}]}]), [1, "a", None, {"k": [{"v": 2}]}])

    def test_flag_off_is_404(self):
        with override_settings(JOURNEY_V2_ENABLED=False):
            self.assertEqual(self.get(self.a1).status_code, 404)
            self.assertEqual(self.get(self.a1, APIClient()).status_code, 404)

    def test_anonymous_is_401(self):
        self.assertEqual(self.get(self.a1, APIClient()).status_code, 401)

    def test_v1_course_is_404(self):
        self.course.structure_version = 1
        self.course.save()
        self.assertEqual(self.get(self.a1).status_code, 404)

    def test_not_enrolled_is_403(self):
        other = User.objects.create_user(email="o@t.com", password="Str0ng-Test-Pass!42")
        c = APIClient()
        c.force_authenticate(other)
        self.assertEqual(self.get(self.a1, c).status_code, 403)

    def test_locked_is_423_and_has_no_card_data(self):
        r = self.get(self.b1)
        self.assertEqual(r.status_code, 423)
        self.assertEqual(r.json()["code"], "lesson_locked")
        self.assertNotIn("details", r.json())

    def test_inactive_card_is_404(self):
        self.a1.is_active = False
        self.a1.save()
        self.assertEqual(self.get(self.a1).status_code, 404)

    def test_card_of_another_course_is_404(self):
        other_course = Course.objects.create(
            title="Other", slug="other", description="d", category=self.course.category,
            difficulty="beginner", duration_hours=1, instructor=self.teacher, status="published",
        )
        foreign = Card.objects.create(
            course=other_course, card_id="f1", order=1, title="f", content="c", card_type="knowledge",
        )
        self.assertEqual(self.get(foreign).status_code, 404)
