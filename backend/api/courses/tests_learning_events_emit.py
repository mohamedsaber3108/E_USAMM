"""P03 T2: learning events emitted by card attempts, legacy complete and lesson completion."""

from unittest import mock

from django.db import connection
from django.test import override_settings
from django.test.utils import CaptureQueriesContext
from rest_framework.test import APIClient

from api.admin_ai.models import FeatureFlag
from api.analytics.models import LearningEvent
from api.courses.tests_journey_api import url
from api.courses.tests_journey_service import JourneyServiceBase
from api.courses import tests_legacy_answer_leak as legacy


def set_flag(on=True):
    FeatureFlag.objects.update_or_create(key="learning_events", defaults={"enabled": on})


@override_settings(JOURNEY_V2_ENABLED=True)
class JourneyEmitTests(JourneyServiceBase):
    def setUp(self):
        super().setUp()
        self.client = APIClient()
        self.client.force_authenticate(self.learner)
        self.slug = self.course.slug

    def attempt(self, card, body=None):
        return self.client.post(url(self.slug, f"card/{card.id}/attempt/"), body or {"answer": 1}, format="json")

    def test_flag_off_writes_no_rows(self):
        self.assertEqual(self.attempt(self.a1).status_code, 200)
        self.assertEqual(self.attempt(self.a2).status_code, 200)
        self.assertEqual(LearningEvent.objects.count(), 0)

    def test_one_row_per_attempt_ids_only(self):
        set_flag()
        r = self.attempt(self.a2, {"answer": 1, "time_spent_sec": 12, "hint_level_used": 2})
        self.assertEqual(r.status_code, 200)
        ev = LearningEvent.objects.get(object_type="card")
        self.assertEqual((ev.actor_id, ev.verb, ev.object_id), (self.learner.id, "answered", str(self.a2.id)))
        self.assertEqual(ev.context["card"], self.a2.id)
        self.assertEqual(ev.result["duration_sec"], 12)
        self.assertEqual(ev.result["hint_level"], 2)
        self.assertIs(ev.result["success"], True)
        # a second attempt is a second row; no answer text anywhere
        self.attempt(self.a2)
        self.assertEqual(LearningEvent.objects.filter(object_type="card").count(), 2)

    def test_answer_text_is_never_stored(self):
        set_flag()
        self.attempt(self.a1, {"answer": "my secret essay text"})
        self.assertNotIn("secret", str([(e.context, e.result) for e in LearningEvent.objects.all()]))

    def test_ungraded_card_is_attempted(self):
        set_flag()
        self.attempt(self.a1, {"answer": "text"})
        self.assertEqual(LearningEvent.objects.get(object_type="card").verb, "attempted")

    def test_lesson_completed_once(self):
        set_flag()
        self.attempt(self.a1)
        self.attempt(self.a2)
        self.attempt(self.a2)  # repeat: no second completed row
        done = LearningEvent.objects.filter(verb="completed")
        self.assertEqual(done.filter(object_type="lesson", object_id=str(self.l1.id)).count(), 1)
        self.assertIn(self.learner.id, [e.actor_id for e in done])

    def test_failing_emit_does_not_fail_the_attempt(self):
        set_flag()
        with mock.patch("services.learning_events.emit", side_effect=RuntimeError("boom")):
            r = self.attempt(self.a2)
        self.assertEqual(r.status_code, 200)
        with mock.patch("services.learning_events._enabled", side_effect=RuntimeError("boom")):
            self.assertEqual(self.attempt(self.a2).status_code, 200)
        with mock.patch("services.learning_events.emit_many", side_effect=RuntimeError("boom")):
            self.assertEqual(self.attempt(self.a2).status_code, 200)

    def test_rejected_attempts_write_nothing(self):
        set_flag()
        self.assertEqual(self.attempt(self.b1).status_code, 423)  # locked
        self.assertEqual(self.attempt(self.a2, {"answer": 9}).status_code, 400)
        self.assertEqual(self.attempt(self.a2, {"answer": True}).status_code, 400)
        self.assertEqual(LearningEvent.objects.count(), 0)

    def test_query_count_grows_by_at_most_one_with_flag_off(self):
        self.attempt(self.a1)  # warm up: finish the lesson so both runs do the same work
        self.attempt(self.a2)
        with CaptureQueriesContext(connection) as before:
            self.attempt(self.a2)
        with mock.patch("services.learning_events.emit_many"):
            with CaptureQueriesContext(connection) as base:
                self.attempt(self.a2)
        self.assertLessEqual(len(before) - len(base), 1)


class LegacyEmitTests(legacy.LegacyAnswerLeakTests):
    """Reuses the legacy fixtures (their own tests rerun here too)."""

    def complete_card(self, card, answer):
        self.client.post(f"/api/v1/cards/{card.id}/reveal/")
        return self.client.post(f"/api/v1/cards/{card.id}/complete/", {"user_answer": answer}, format="json")

    def test_flag_off_writes_no_rows(self):
        self.assertEqual(self.complete_card(self.quiz, 1).status_code, 200)
        self.assertEqual(LearningEvent.objects.count(), 0)

    def test_complete_emits_once_without_answer(self):
        set_flag()
        self.assertEqual(self.complete_card(self.quiz, 1).status_code, 200)
        self.client.post(f"/api/v1/cards/{self.quiz.id}/complete/", {"user_answer": 0}, format="json")
        ev = LearningEvent.objects.get()
        self.assertEqual((ev.verb, ev.object_id, ev.actor_id), ("answered", str(self.quiz.id), self.learner.id))
        self.assertIs(ev.result["success"], True)
        self.assertEqual(ev.context, {"course": self.course.id})

    def test_knowledge_card_is_completed_verb(self):
        set_flag()
        self.assertEqual(self.complete_card(self.know, "ok").status_code, 200)
        self.assertEqual(LearningEvent.objects.get().verb, "completed")

    def test_failing_emit_does_not_fail_complete(self):
        set_flag()
        with mock.patch("services.learning_events._enabled", side_effect=RuntimeError("boom")):
            self.assertEqual(self.complete_card(self.quiz, 1).status_code, 200)
        self.assertEqual(LearningEvent.objects.count(), 0)

    def test_bad_answers_write_nothing(self):
        set_flag()
        self.assertEqual(self.complete_card(self.quiz, 99).status_code, 400)
        self.assertEqual(self.complete_card(self.quiz, True).status_code, 400)
        self.assertEqual(LearningEvent.objects.count(), 0)
