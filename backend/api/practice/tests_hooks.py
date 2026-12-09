"""P14 T14: the mastery and event hook after a graded v2 attempt."""

from unittest import mock

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase, override_settings

from api.analytics.models import LearningEvent
from api.knowledge.models import Concept
from api.learning.models import ConceptMastery
from api.practice import hooks
from api.practice.models import ItemInstance, PracticeAttemptV2
from api.practice.tests_ratings import published
from services import concept_mastery


class WeightedMasteryTests(SimpleTestCase):
    def test_default_weight_is_unchanged(self):
        a = concept_mastery.compute([{"id": 1, "score": 1.0}, {"id": 2, "score": 0.0}])
        b = concept_mastery.compute([{"id": 1, "score": 1.0, "weight": 1.0}, {"id": 2, "score": 0.0, "weight": 1.0}])
        self.assertEqual(a["p"], b["p"])

    def test_low_weight_moves_p_less(self):
        full = concept_mastery.compute([{"id": 1, "score": 0.0}, {"id": 2, "score": 1.0}])["p"]
        light = concept_mastery.compute([{"id": 1, "score": 0.0, "weight": 0.3}, {"id": 2, "score": 1.0}])["p"]
        self.assertGreater(light, full)  # the newest wrong answer pulls p down less when it weighs less

    def test_zero_weight_cannot_divide_by_zero(self):
        self.assertEqual(concept_mastery.compute([{"id": 1, "score": 1.0, "weight": 0}])["n"], 1)


class HookTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(email="h@example.com", password="pw-not-real-123")
        self.concept = Concept.objects.create(name_en="Loops")
        self.tpl = published(0, [self.concept])
        self.inst = ItemInstance.objects.create(template=self.tpl, user=self.user, attempt_no=1, answer_key={})
        self.attempt = PracticeAttemptV2.objects.create(
            user=self.user, instance=self.inst, correct=True, score=1.0, idempotency_key="h1",
        )

    def test_off_by_default_does_nothing(self):
        self.assertEqual(hooks.after_graded_attempt(self.user, self.attempt, self.inst), {"mastery": 0, "event": False})
        self.assertFalse(ConceptMastery.objects.exists())

    @override_settings(PRACTICE_MASTERY_HOOK="1")
    def test_on_writes_weighted_mastery_once_per_attempt(self):
        with mock.patch("services.learning_events._enabled", return_value=True):
            first = hooks.after_graded_attempt(self.user, self.attempt, self.inst)
            second = hooks.after_graded_attempt(self.user, self.attempt, self.inst)
        self.assertEqual(first, {"mastery": 1, "event": True})
        self.assertFalse(second["event"])  # same dedupe key
        row = ConceptMastery.objects.get(user=self.user, concept=self.concept)
        self.assertEqual(row.attempts, 1)  # repeated id changes nothing
        self.assertEqual(row.recent[0]["weight"], 0.3)
        self.assertEqual(LearningEvent.objects.filter(actor=self.user).count(), 1)

    @override_settings(PRACTICE_MASTERY_HOOK="1")
    def test_a_fault_never_raises(self):
        with mock.patch("services.concept_mastery.record_attempt", side_effect=RuntimeError("down")), \
                mock.patch("services.learning_events.emit", side_effect=RuntimeError("down")):
            self.assertEqual(hooks.after_graded_attempt(self.user, self.attempt, self.inst), {"mastery": 0, "event": False})

    @override_settings(PRACTICE_MASTERY_HOOK="1", PRACTICE_MASTERY_WEIGHT="junk")
    def test_bad_weight_falls_back(self):
        self.assertEqual(hooks.mastery_weight(), 0.3)
