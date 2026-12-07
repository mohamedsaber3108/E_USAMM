"""P02 slice 2 (T06, T07, T08): guided player extras behind LEARN_MASTERY_UX_ENABLED."""

from django.test import override_settings
from rest_framework.test import APIClient

from api.courses.models import Card
from api.courses.tests_journey_service import JourneyServiceBase
from api.knowledge.models import Concept
from api.learning.models import ConceptMastery


def url(slug, tail):
    return f"/api/v1/courses/{slug}/journey/{tail}"


@override_settings(JOURNEY_V2_ENABLED=True)
class LearnMasteryUxTests(JourneyServiceBase):
    def setUp(self):
        super().setUp()
        self.client = APIClient()
        self.client.force_authenticate(self.learner)
        self.slug = self.course.slug
        self.concept = Concept.objects.create(name_en="Supply")
        # a1 teaches the concept, a2 (quiz) checks it
        Card.objects.filter(pk__in=[self.a1.pk, self.a2.pk]).update(concept=self.concept)
        self.a2.refresh_from_db()
        self.a2.details = {"options": ["A", "B"], "correctAnswer": 1, "explanation": "because"}
        self.a2.variant = "mcq"
        self.a2.save()
        self.client.post(url(self.slug, f"card/{self.a1.id}/attempt/"), {}, format="json")

    def wrong(self):
        return self.client.post(url(self.slug, f"card/{self.a2.id}/attempt/"), {"answer": 0}, format="json").json()

    def outline(self):
        return self.client.get(url(self.slug, "outline/")).json()

    # T06 feedback contract
    @override_settings(LEARN_MASTERY_UX_ENABLED=True)
    def test_on_wrong_answer_links_back_to_teaching_card(self):
        body = self.wrong()
        self.assertEqual(body["review_card_id"], self.a1.id)
        self.assertEqual(body["next_step"]["target_id"], self.a1.id)
        self.assertEqual(body["next_step"]["type"], "retry")
        self.assertIn("mastery_delta", body)

    @override_settings(LEARN_MASTERY_UX_ENABLED=True)
    def test_correct_answer_has_no_review_link(self):
        body = self.client.post(
            url(self.slug, f"card/{self.a2.id}/attempt/"), {"answer": 1}, format="json"
        ).json()
        self.assertIsNone(body["review_card_id"])
        self.assertIsNone(body["next_step"]["target_id"])

    @override_settings(LEARN_MASTERY_UX_ENABLED=False)
    def test_off_no_review_link_and_outline_flag_false(self):
        body = self.wrong()
        self.assertIsNone(body["review_card_id"])
        self.assertIsNone(body["next_step"]["target_id"])
        self.assertIs(self.outline()["mastery_ux"], False)

    @override_settings(LEARN_MASTERY_UX_ENABLED=True)
    def test_on_outline_flag_true(self):
        self.assertIs(self.outline()["mastery_ux"], True)

    @override_settings(LEARN_MASTERY_UX_ENABLED=True)
    def test_review_card_is_readable_and_has_no_answer_key(self):
        r = self.client.get(url(self.slug, f"card/{self.a1.id}/"))
        self.assertEqual(r.status_code, 200)
        self.assertNotIn("correctAnswer", str(r.json()))

    @override_settings(LEARN_MASTERY_UX_ENABLED=True)
    def test_card_without_concept_has_no_review_link(self):
        Card.objects.filter(pk=self.a2.pk).update(concept=None)
        self.assertIsNone(self.wrong()["review_card_id"])

    # T07 confidence tap (server rule already exists; the tap reaches it)
    @override_settings(LEARN_MASTERY_UX_ENABLED=True)
    def test_confidence_tap_reaches_mastery_rule(self):
        body = self.client.post(
            url(self.slug, f"card/{self.a2.id}/attempt/"), {"answer": 0, "confidence": 4}, format="json"
        ).json()
        self.assertTrue(body["mastery_delta"]["misconception"])

    # T08 skip-if-known
    def known(self, p, attempts=3):
        ConceptMastery.objects.create(user=self.learner, concept=self.concept, p_mastery=p, attempts=attempts)

    def worked(self):
        Card.objects.filter(pk=self.b1.pk).update(phase="worked_example", concept=self.concept)

    @override_settings(LEARN_MASTERY_UX_ENABLED=True)
    def test_known_concept_marks_worked_example_optional(self):
        self.worked()
        self.known(0.9)
        self.assertEqual(self.outline()["optional_card_ids"], [self.b1.id])

    @override_settings(LEARN_MASTERY_UX_ENABLED=True)
    def test_below_threshold_or_no_attempts_is_not_optional(self):
        self.worked()
        self.known(0.84)
        self.assertEqual(self.outline()["optional_card_ids"], [])
        ConceptMastery.objects.all().update(p_mastery=0.95, attempts=0)
        self.assertEqual(self.outline()["optional_card_ids"], [])

    @override_settings(LEARN_MASTERY_UX_ENABLED=True)
    def test_only_worked_examples_are_optional(self):
        self.known(0.95)
        self.assertEqual(self.outline()["optional_card_ids"], [])

    @override_settings(LEARN_MASTERY_UX_ENABLED=False)
    def test_off_nothing_is_optional(self):
        self.worked()
        self.known(0.95)
        self.assertEqual(self.outline()["optional_card_ids"], [])

    @override_settings(LEARN_MASTERY_UX_ENABLED=True)
    def test_other_learners_mastery_does_not_count(self):
        from api.courses.tests_journey_service import User

        self.worked()
        other = User.objects.create_user(email="x@t.com", password="Str0ng-Test-Pass!42")
        ConceptMastery.objects.create(user=other, concept=self.concept, p_mastery=0.99, attempts=5)
        self.assertEqual(self.outline()["optional_card_ids"], [])
