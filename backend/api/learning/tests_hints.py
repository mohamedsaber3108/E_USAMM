"""P27-04a: hint ladder backend. Hint endpoint, server-side hint count, weights, shadow mode, registry."""

import io
import os
import re
from pathlib import Path

from django.core.management import call_command
from django.test import SimpleTestCase, override_settings
from rest_framework.test import APIClient

from api.courses.models import Card, CardAttempt
from api.courses.tests_journey_service import JourneyServiceBase, User
from api.knowledge.models import Concept
from api.learning.models import ConceptMastery, ConceptMasteryShadow, HintUse
from services import card_public, card_quality_rules, hint_strategy, hint_weights, learner_data_registry

BACKEND = Path(__file__).resolve().parents[2]


def step(n, status="approved", reviewed_by="rev@example.com"):
    return {"text": f"hint {n}", "text_ar": f"تلميح {n}", "status": status, "reviewed_by": reviewed_by}


def url(slug, card, tail):
    return f"/api/v1/courses/{slug}/journey/card/{card.id}/{tail}/"


ON = dict(JOURNEY_V2_ENABLED=True, HINT_LADDERS_ENABLED=True)


class HintBase(JourneyServiceBase):
    def setUp(self):
        super().setUp()
        self.client = APIClient()
        self.client.force_authenticate(self.learner)
        self.concept = Concept.objects.create(name_en="Supply")
        self.set_details({"correctAnswer": 1, "hints": [step(1), step(2), step(3)], "worked_step": step(4)})
        Card.objects.filter(pk=self.a2.pk).update(concept=self.concept)
        self.a2.refresh_from_db()

    def set_details(self, details):
        Card.objects.filter(pk=self.a2.pk).update(details=details)
        self.a2.refresh_from_db()

    def hint(self, client=None):
        return (client or self.client).post(url(self.course.slug, self.a2, "hint"), {}, format="json")

    def attempt(self, answer=1, **extra):
        body = {"answer": answer, **extra}
        return self.client.post(url(self.course.slug, self.a2, "attempt"), body, format="json")


@override_settings(**ON)
class HintEndpointTests(HintBase):
    def test_levels_come_in_order_and_cap_at_the_ladder_end(self):
        got = [self.hint().json() for _ in range(6)]
        self.assertEqual([g["level"] for g in got], [1, 2, 3, 4, 4, 4])
        self.assertEqual([g["kind"] for g in got][:4], ["hint", "hint", "hint", "worked_step"])
        self.assertEqual(got[0]["text"], "hint 1")
        self.assertEqual(got[0]["text_ar"], "تلميح 1")
        self.assertEqual((got[3]["last"], got[0]["last"], got[0]["of"]), (True, False, 4))
        self.assertEqual(HintUse.objects.filter(user=self.learner, card=self.a2).count(), 4)  # no row past the end

    def test_payload_never_holds_the_answer_key_or_later_steps(self):
        body = self.hint().json()
        self.assertEqual(
            set(body),
            {"card_id", "level", "of", "kind", "text", "text_ar", "text_ar_is_fallback", "last"},
        )
        flat = str(body).lower()
        for word in ("correctanswer", "explanation", "hint 2", "hint 3", "hint 4"):
            self.assertNotIn(word, flat)
        self.assertNotIn("variant", body)

    def test_check_order_and_flags(self):
        anon = APIClient()
        with override_settings(HINT_LADDERS_ENABLED=False):
            self.assertEqual(anon.post(url(self.course.slug, self.a2, "hint"), {}, format="json").status_code, 401)
            self.assertEqual(self.hint().status_code, 404)
        self.assertEqual(anon.post(url(self.course.slug, self.a2, "hint"), {}, format="json").status_code, 401)
        with override_settings(JOURNEY_V2_ENABLED=False):
            self.assertEqual(self.hint().status_code, 404)
        other = User.objects.create_user(email="o@t.com", password="Str0ng-Test-Pass!42")
        c = APIClient()
        c.force_authenticate(other)
        self.assertEqual(self.hint(c).status_code, 403)
        self.assertEqual(HintUse.objects.count(), 0)

    def test_get_is_not_allowed(self):
        r = self.client.get(url(self.course.slug, self.a2, "hint"))
        self.assertEqual(r.status_code, 405)

    def test_locked_card_is_423(self):
        Card.objects.filter(pk=self.b1.pk).update(details={"hints": [step(1), step(2)]})
        r = self.client.post(url(self.course.slug, self.b1, "hint"), {}, format="json")
        self.assertEqual(r.status_code, 423)
        self.assertEqual(HintUse.objects.count(), 0)

    def test_draft_and_unreviewed_steps_are_never_served(self):
        self.set_details({
            "hints": [step(1, status="draft"), step(2, reviewed_by=None), step(3, reviewed_by="")],
            "worked_step": step(4, status="draft"),
        })
        self.assertEqual(self.hint().status_code, 404)
        self.assertEqual(HintUse.objects.count(), 0)

    def test_only_approved_reviewed_steps_are_served_in_order(self):
        self.set_details({"hints": [step(1, status="draft"), step(2), step(3, reviewed_by=None)]})
        body = self.hint().json()
        self.assertEqual((body["text"], body["of"]), ("hint 2", 1))

    def test_ladder_restarts_after_a_wrong_attempt_and_levels_can_repeat(self):
        self.assertEqual([self.hint().json()["level"] for _ in range(2)], [1, 2])
        self.assertFalse(self.attempt(answer=0).json()["is_correct"])
        self.assertEqual(self.hint().json()["level"], 1)  # again level 1, no IntegrityError
        self.assertEqual(HintUse.objects.filter(card=self.a2, level=1).count(), 2)

    def test_two_calls_in_a_row_never_skip_a_level(self):
        levels = [self.hint().json()["level"], self.hint().json()["level"]]
        self.assertEqual(levels, [1, 2])

    def test_many_quick_calls_never_skip_repeat_or_overfill(self):
        levels = [self.hint().json()["level"] for _ in range(12)]
        self.assertEqual(levels, [1, 2, 3, 4] + [4] * 8)
        self.assertEqual(
            list(HintUse.objects.filter(card=self.a2).order_by("id").values_list("level", flat=True)), [1, 2, 3, 4]
        )

    def test_count_and_write_run_under_the_enrollment_row_lock_inside_a_transaction(self):
        from unittest import mock

        from django.db import connection
        from django.db.models.query import QuerySet

        from services import hint_ladder

        seen = {"locked": 0, "counted_in_atomic": [], "locked_before_count": []}
        real_lock, real_count = QuerySet.select_for_update, hint_ladder.used_count

        def lock(qs, *a, **k):
            seen["locked"] += 1
            return real_lock(qs, *a, **k)

        def count(user, card):
            seen["counted_in_atomic"].append(connection.in_atomic_block)
            seen["locked_before_count"].append(seen["locked"])
            return real_count(user, card)

        with mock.patch.object(QuerySet, "select_for_update", lock), mock.patch.object(hint_ladder, "used_count", count):
            self.hint()
            self.hint()
        self.assertEqual(seen["locked"], 2)  # one row lock per call
        self.assertEqual(seen["locked_before_count"], [1, 2])  # lock taken before each count
        self.assertTrue(all(seen["counted_in_atomic"]))

    def test_hint_calls_are_throttled_per_user(self):
        from unittest import mock

        from django.core.cache import cache

        from api.core.throttles import JourneyHintThrottle

        cache.clear()
        rates = {**JourneyHintThrottle.THROTTLE_RATES, "journey_hint": "3/min"}
        with mock.patch.object(JourneyHintThrottle, "THROTTLE_RATES", rates):
            codes = [self.hint().status_code for _ in range(4)]
        cache.clear()
        self.assertEqual(codes, [200, 200, 200, 429])

    def test_empty_arabic_text_falls_back_to_english_and_is_marked(self):
        self.set_details({"hints": [step(1), {**step(2), "text_ar": "  "}, {**step(3), "text_ar": None}]})
        got = [self.hint().json() for _ in range(3)]
        self.assertEqual([g["text_ar"] for g in got], ["تلميح 1", "hint 2", "hint 3"])
        self.assertEqual([g["text_ar_is_fallback"] for g in got], [False, True, True])

    def test_card_view_with_flag_off_equals_the_pre_j04a_output(self):
        details = {"hints": [step(1)], "worked_step": step(2), "body": "keep", "correctAnswer": 1}
        with override_settings(HINT_LADDERS_ENABLED=False):
            for card_type in ("knowledge", "quiz"):
                self.assertEqual(
                    card_public.public_details(card_type, details),
                    card_public.strip_server_only(
                        {k: v for k, v in details.items() if card_type != "quiz" or k.lower() in card_public.QUIZ_ALLOWED_KEYS}
                    ),
                )

    def test_provider_failure_falls_back_to_default(self):
        hint_strategy.register_provider("hint_strategy", lambda user: 1 / 0)
        try:
            self.assertEqual(self.hint().status_code, 200)  # a failing provider never breaks the hint
            hint_strategy.register_provider("hint_strategy", lambda user: "wording_b")
            body = self.hint().json()
            self.assertNotIn("variant", body)  # the arm is never shown to the learner
            self.assertNotIn("wording_b", str(body))
        finally:
            hint_strategy._PROVIDERS.pop("hint_strategy", None)


@override_settings(**ON)
class ServerCountsHintsTests(HintBase):
    def test_client_sends_0_after_3_hints_counts_as_3_hints(self):
        for _ in range(3):
            self.hint()
        self.attempt(hint_level_used=0)
        self.assertEqual(CardAttempt.objects.get(card=self.a2).hint_level_used, 3)

    def test_client_sends_5_with_no_hints_counts_as_zero(self):
        self.attempt(hint_level_used=5)
        self.assertEqual(CardAttempt.objects.get(card=self.a2).hint_level_used, 0)

    def test_hints_before_the_last_attempt_are_not_counted(self):
        self.hint()
        self.hint()
        self.attempt(answer=0)
        self.attempt(answer=1)
        last = CardAttempt.objects.filter(card=self.a2).order_by("-id").first()
        self.assertEqual(last.hint_level_used, 0)

    def test_worked_step_counts_as_its_own_weight(self):
        self.set_details({"correctAnswer": 1, "hints": [step(1), step(2)], "worked_step": step(3)})
        for _ in range(3):
            self.hint()
        with override_settings(HINT_WEIGHTS_MODE="live"):
            self.attempt()
        row = ConceptMastery.objects.get(user=self.learner, concept=self.concept)
        self.assertAlmostEqual(row.recent[-1]["weight"], hint_weights.weight_for(0, worked=True))
        self.assertEqual(CardAttempt.objects.get(card=self.a2).hint_level_used, 3)

    def test_mode_off_keeps_mastery_numbers_and_writes_no_shadow(self):
        for _ in range(2):
            self.hint()
        with override_settings(HINT_WEIGHTS_MODE="off"):
            self.attempt()
        row = ConceptMastery.objects.get(user=self.learner, concept=self.concept)
        self.assertNotIn("weight", row.recent[-1])
        self.assertEqual(ConceptMasteryShadow.objects.count(), 0)

    def test_live_mode_uses_the_weight(self):
        for _ in range(3):
            self.hint()
        with override_settings(HINT_WEIGHTS_MODE="live"):
            self.attempt()
        row = ConceptMastery.objects.get(user=self.learner, concept=self.concept)
        self.assertAlmostEqual(row.recent[-1]["weight"], hint_weights.weight_for(3))

    def test_shadow_mode_leaves_real_mastery_alone_and_writes_the_weighted_value(self):
        def run(mode):
            ConceptMastery.objects.all().delete()
            CardAttempt.objects.all().delete()
            HintUse.objects.all().delete()
            with override_settings(HINT_WEIGHTS_MODE=mode):
                self.attempt(answer=0)  # wrong, no hints
                for _ in range(3):
                    self.hint()
                self.attempt(answer=1)  # right after 3 hints
            return ConceptMastery.objects.get(user=self.learner, concept=self.concept)

        real_off = run("off").p_mastery
        shadow_real = run("shadow")
        self.assertAlmostEqual(shadow_real.p_mastery, real_off)
        self.assertNotIn("weight", shadow_real.recent[-1])
        shadow = ConceptMasteryShadow.objects.get(user=self.learner, concept=self.concept)
        self.assertAlmostEqual(shadow.p_mastery_old, real_off)
        self.assertLess(shadow.p_mastery_weighted, shadow.p_mastery_old)
        self.assertEqual(shadow.n, 2)
        out = io.StringIO()
        call_command("report_hint_weight_shadow", stdout=out)
        text = out.getvalue()
        self.assertIn("shadow_rows: 1", text)
        self.assertIn("concept_mastered_decisions_that_would_flip: 0", text)
        self.assertIn("module_check_pass_fail_that_would_flip: null (not computed: needs 04b)", text)
        self.assertNotIn("would_flip: 0 (pass", text)
        self.assertNotIn(str(self.learner.email), text)

    @override_settings(HINT_LADDERS_ENABLED=False)
    def test_flag_off_is_the_old_behaviour(self):
        self.assertEqual(self.hint().status_code, 404)
        self.attempt(hint_level_used=2)
        self.assertEqual(CardAttempt.objects.get(card=self.a2).hint_level_used, 2)  # client value still stored
        self.assertEqual(HintUse.objects.count(), 0)
        self.assertEqual(ConceptMasteryShadow.objects.count(), 0)
        with override_settings(HINT_WEIGHTS_MODE="live"):  # a mode alone does nothing without the flag
            self.attempt(answer=1, hint_level_used=3)
        row = ConceptMastery.objects.get(user=self.learner, concept=self.concept)
        self.assertTrue(all("weight" not in e for e in row.recent))


@override_settings(**ON)
class LearnerViewAndRulesTests(HintBase):
    def test_ladder_is_hidden_from_the_card_view_only_while_the_flag_is_on(self):
        knowledge = {"hints": [step(1)], "worked_step": step(2), "body": "keep"}
        self.assertEqual(card_public.public_details("knowledge", knowledge), {"body": "keep"})
        with override_settings(HINT_LADDERS_ENABLED=False):
            self.assertIn("hints", card_public.public_details("knowledge", knowledge))
        r = self.client.get(f"/api/v1/courses/{self.course.slug}/journey/card/{self.a2.id}/")
        self.assertEqual(r.status_code, 200)
        self.assertNotIn("hint 1", r.content.decode())
        self.assertNotIn("worked_step", r.content.decode())

    def test_card_shape_rule(self):
        def warn(details):
            return card_quality_rules.check_hint_ladders([{"card_id": "x", "details": details}])

        self.assertEqual(warn({"hints": [step(1), step(2)]}), [])
        self.assertEqual(warn({"correctAnswer": 1}), [])
        for bad in (
            {"hints": [step(1)]},
            {"hints": [step(n) for n in range(4)]},
            {"hints": [step(1), {"text": "x", "text_ar": ""}]},
            {"hints": [step(1), step(2)], "worked_step": {"text": "x"}},
            {"hints": "no"},
        ):
            self.assertEqual(len(warn(bad)), 1, bad)

    def test_learner_rows_are_registered_and_deleted_with_the_user(self):
        self.hint()
        self.attempt()
        ConceptMasteryShadow.objects.create(user=self.learner, concept=self.concept)
        rows = learner_data_registry.collect_learner_rows(self.learner)
        self.assertEqual(rows["learning.HintUse"].count(), 1)
        self.assertEqual(rows["learning.ConceptMasteryShadow"].count(), 1)
        self.learner.delete()
        self.assertEqual(HintUse.objects.count(), 0)
        self.assertEqual(ConceptMasteryShadow.objects.count(), 0)

    def test_one_learner_never_sees_another_learners_hint_count(self):
        self.hint()
        other = User.objects.create_user(email="o2@t.com", password="Str0ng-Test-Pass!42")
        from api.courses.models import CourseEnrollment

        CourseEnrollment.objects.create(user=other, course=self.course)
        c = APIClient()
        c.force_authenticate(other)
        self.assertEqual(self.hint(c).json()["level"], 1)


class WeightTableTests(SimpleTestCase):
    @override_settings(HINT_WEIGHTS={0: 1.0, 1: 0.8, 2: 0.6, 3: 0.4, "worked": 0.3}, HINT_WEIGHT_FLOOR=0.1)
    def test_values_come_from_settings(self):
        self.assertEqual([hint_weights.weight_for(n) for n in range(4)], [1.0, 0.8, 0.6, 0.4])
        self.assertEqual(hint_weights.weight_for(0, worked=True), 0.3)
        self.assertEqual(hint_weights.weight_for(9), 0.4)
        self.assertEqual(hint_weights.weight_for(-1), 1.0)
        self.assertEqual(hint_weights.weight_for(True), 1.0)

    @override_settings(HINT_WEIGHTS={0: 1.0, 1: 0.02, "worked": 5}, HINT_WEIGHT_FLOOR=0.1)
    def test_floor_and_ceiling(self):
        self.assertEqual(hint_weights.weight_for(1), 0.1)
        self.assertEqual(hint_weights.weight_for(0, worked=True), 1.0)

    def test_strategy_default_without_provider(self):
        self.assertEqual(hint_strategy.variant_for(None, "no_such_kind"), "default")

    def test_no_other_module_defines_hint_weight_literals(self):
        pattern = re.compile(r"""["']worked["']\s*:\s*[0-9.]+""")
        hits = []
        for root, dirs, files in os.walk(BACKEND):
            dirs[:] = [d for d in dirs if d not in ("node_modules", "__pycache__", ".git", "migrations")]
            for name in files:
                path = Path(root, name)
                if not name.endswith(".py") or name.startswith("tests") or name.startswith("test_"):
                    continue
                if path.parts[-3:] == ("config", "settings", "base.py"):
                    continue
                if pattern.search(path.read_text(encoding="utf-8", errors="ignore")):
                    hits.append(str(path.relative_to(BACKEND)))
        self.assertEqual(hits, [])


class OutlineHintFlagTests(HintBase):
    """P27-04b: the outline tells the player whether to draw the hint UI."""

    def outline(self):
        return self.client.get(f"/api/v1/courses/{self.course.slug}/journey/outline/")

    @override_settings(JOURNEY_V2_ENABLED=True, HINT_LADDERS_ENABLED=True)
    def test_flag_on_outline_says_true(self):
        self.assertIs(self.outline().json()["hint_ladders"], True)

    @override_settings(JOURNEY_V2_ENABLED=True, HINT_LADDERS_ENABLED=False)
    def test_flag_off_outline_says_false(self):
        self.assertIs(self.outline().json()["hint_ladders"], False)

    def test_hints_affect_credit_only_in_live_mode(self):
        for mode, flag, want in (
            ("off", True, False), ("shadow", True, False), ("live", True, True), ("live", False, False),
        ):
            with override_settings(JOURNEY_V2_ENABLED=True, HINT_LADDERS_ENABLED=flag, HINT_WEIGHTS_MODE=mode):
                self.assertIs(self.outline().json()["hints_affect_credit"], want, (mode, flag))


@override_settings(**ON)
class CardHintsServedTests(HintBase):
    """P27-04b fix-1: a reload gets the steps the server already counted as opened."""

    def card_reply(self):
        return self.client.get(f"/api/v1/courses/{self.course.slug}/journey/card/{self.a2.id}/")

    def test_served_steps_match_the_server_count(self):
        self.assertEqual(self.card_reply().json()["hints_served"], [])
        self.hint()
        self.hint()
        served = self.card_reply().json()["hints_served"]
        self.assertEqual([s["level"] for s in served], [1, 2])
        self.assertEqual(served[0]["text"], "hint 1")
        self.assertNotIn("hint 3", str(served))
        self.assertEqual((served[0]["of"], served[1]["last"]), (4, False))

    def test_flag_off_has_no_key(self):
        with override_settings(HINT_LADDERS_ENABLED=False):
            self.assertNotIn("hints_served", self.card_reply().json())
