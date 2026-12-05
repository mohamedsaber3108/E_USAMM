"""P02 task 8: concept mastery rule (pure) and the journey attempt wiring."""

from django.test import SimpleTestCase, override_settings
from rest_framework.test import APIClient

from api.courses.models import Card
from api.courses.tests_journey_service import JourneyServiceBase
from api.knowledge.models import Concept
from api.learning.models import ConceptMastery
from services import concept_mastery as cm


def h(*scores, conf=None):
    """History newest first from scores; ids are 1..n."""
    return [{"id": i + 1, "score": s, "confidence": conf} for i, s in enumerate(scores)]


class RuleTests(SimpleTestCase):
    def test_empty(self):
        self.assertEqual(cm.compute([])["p"], 0.0)

    def test_all_right_three_is_mastered(self):
        r = cm.compute(h(1, 1, 1))
        self.assertEqual((r["p"], r["mastered"]), (1.0, True))

    def test_all_wrong(self):
        r = cm.compute(h(0, 0, 0, 0))
        self.assertEqual((r["p"], r["mastered"]), (0.0, False))

    def test_under_three_attempts_stores_p_but_not_mastered(self):
        r = cm.compute(h(1, 1))
        self.assertEqual((r["p"], r["mastered"], r["n"]), (1.0, False, 2))

    def test_mixed_exact_value(self):
        # newest right, then wrong, then right: weights 1, .8, .64
        r = cm.compute(h(1, 0, 1))
        self.assertAlmostEqual(r["p"], (1 + 0.64) / (1 + 0.8 + 0.64))
        self.assertFalse(r["mastered"])

    def test_threshold_edges(self):
        # p exactly 0.8: single weight set, scores 0.8 x3 -> p 0.8 mastered
        self.assertTrue(cm.compute(h(0.8, 0.8, 0.8))["mastered"])
        self.assertFalse(cm.compute(h(0.79, 0.79, 0.79))["mastered"])

    def test_ninth_attempt_drops_oldest(self):
        nine = h(1, 1, 1, 1, 1, 1, 1, 1, 0)  # the oldest (9th) is a miss
        eight = h(1, 1, 1, 1, 1, 1, 1, 1)
        self.assertEqual(cm.compute(nine)["p"], cm.compute(eight)["p"])
        self.assertEqual(cm.compute(nine)["n"], 8)

    def test_duplicate_id_counts_once(self):
        dup = [{"id": 1, "score": 1, "confidence": None}, {"id": 1, "score": 0, "confidence": None}]
        r = cm.compute(dup)
        self.assertEqual((r["n"], r["p"]), (1, 1.0))

    def test_wrong_with_high_confidence_flags_and_weighs_more(self):
        plain = cm.compute([{"id": 1, "score": 0, "confidence": None}, {"id": 2, "score": 1, "confidence": None}])
        sure = cm.compute([{"id": 1, "score": 0, "confidence": 4}, {"id": 2, "score": 1, "confidence": None}])
        self.assertFalse(plain["misconception"])
        self.assertTrue(sure["misconception"])
        self.assertLess(sure["p"], plain["p"])
        self.assertTrue(cm.compute(h(0, conf=3))["misconception"])
        self.assertFalse(cm.compute(h(0, conf=2))["misconception"])

    def test_right_with_confidence_one_counts_less(self):
        base = [{"id": 1, "score": 1, "confidence": 1}, {"id": 2, "score": 0, "confidence": None}]
        neutral = [{"id": 1, "score": 1, "confidence": None}, {"id": 2, "score": 0, "confidence": None}]
        self.assertLess(cm.compute(base)["p"], cm.compute(neutral)["p"])

    def test_right_with_high_confidence_and_wrong_low_are_neutral(self):
        self.assertEqual(cm.compute(h(1, conf=4))["p"], 1.0)
        self.assertEqual(cm.compute(h(0, conf=1))["misconception"], False)

    def test_score_is_clamped(self):
        self.assertEqual(cm.compute(h(5))["p"], 1.0)
        self.assertEqual(cm.compute(h(-2))["p"], 0.0)

    @override_settings(CONCEPT_MASTERY_MIN_ATTEMPTS=1, CONCEPT_MASTERY_THRESHOLD=0.5)
    def test_numbers_come_from_settings(self):
        self.assertTrue(cm.compute(h(1))["mastered"])


@override_settings(JOURNEY_V2_ENABLED=True)
class AttemptWiringTests(JourneyServiceBase):
    def setUp(self):
        super().setUp()
        self.client = APIClient()
        self.client.force_authenticate(self.learner)
        self.concept = Concept.objects.create(name_en="Supply")
        Card.objects.filter(pk=self.a2.pk).update(concept=self.concept)
        self.url = f"/api/v1/courses/{self.course.slug}/journey/card/{self.a2.id}/attempt/"
        self.client.post(
            f"/api/v1/courses/{self.course.slug}/journey/card/{self.a1.id}/attempt/", {}, format="json"
        )

    def post(self, body):
        return self.client.post(self.url, body, format="json")

    def test_graded_attempt_returns_mastery_delta_and_old_keys(self):
        r = self.post({"answer": 1})
        body = r.json()
        self.assertEqual(r.status_code, 200)
        for key in ("card_id", "is_correct", "score", "feedback", "attempts", "lesson",
                    "next_card_id", "per_option_feedback", "explanation_ar"):
            self.assertIn(key, body)
        md = body["mastery_delta"]
        self.assertEqual((md["concept_id"], md["p_before"], md["p_after"], md["attempts"]),
                         (self.concept.id, 0.0, 1.0, 1))
        row = ConceptMastery.objects.get(user=self.learner, concept=self.concept)
        self.assertEqual((row.p_mastery, row.attempts, len(row.recent)), (1.0, 1, 1))

    def test_second_attempt_moves_p(self):
        self.post({"answer": 1})
        md = self.post({"answer": 0}).json()["mastery_delta"]
        self.assertLess(md["delta"], 0)
        self.assertEqual(ConceptMastery.objects.filter(user=self.learner).count(), 1)

    def test_confident_wrong_sets_flag(self):
        md = self.post({"answer": 0, "confidence": 4}).json()["mastery_delta"]
        self.assertTrue(md["misconception"])
        self.assertTrue(ConceptMastery.objects.get(user=self.learner).misconception_flag)

    def test_bad_confidence_is_400_and_writes_nothing(self):
        for bad in (0, 5, "3", True, 2.5):
            self.assertEqual(self.post({"answer": 1, "confidence": bad}).status_code, 400)
        self.assertFalse(ConceptMastery.objects.exists())

    def test_card_without_concept_gives_null_and_no_row(self):
        r = self.client.post(
            f"/api/v1/courses/{self.course.slug}/journey/card/{self.b1.id}/attempt/", {}, format="json"
        )
        self.assertEqual(r.status_code, 423)  # lesson 2 still locked; use a1 again instead
        r = self.client.post(
            f"/api/v1/courses/{self.course.slug}/journey/card/{self.a1.id}/attempt/", {}, format="json"
        )
        self.assertEqual(r.status_code, 200)
        self.assertIsNone(r.json()["mastery_delta"])
        self.assertFalse(ConceptMastery.objects.exists())

    def test_record_attempt_same_id_twice_changes_nothing(self):
        cm.record_attempt(self.learner, self.concept, 99, 1.0)
        md = cm.record_attempt(self.learner, self.concept, 99, 0.0)
        self.assertEqual((md["delta"], md["attempts"]), (0.0, 1))

    def test_flag_off_path_unchanged(self):
        with override_settings(JOURNEY_V2_ENABLED=False):
            self.assertEqual(self.post({"answer": 1}).status_code, 404)
        self.assertFalse(ConceptMastery.objects.exists())

    def test_unique_user_concept(self):
        from django.db import IntegrityError, transaction

        ConceptMastery.objects.create(user=self.learner, concept=self.concept)
        with self.assertRaises(IntegrityError), transaction.atomic():
            ConceptMastery.objects.create(user=self.learner, concept=self.concept)
