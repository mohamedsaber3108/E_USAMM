"""P27-06: scripted Masar tutor prompt. Flag off keeps the old prompt exactly."""

import json
import os
import tempfile
from io import StringIO
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from api.admin_ai.models import FeatureFlag
from api.billing.models import EntitlementOverride, FeatureDefinition, UsageCounter
from api.courses.models import (
    Card, CardAttempt, Course, CourseCategory, CourseEnrollment, Domain,
)
from services import masar_pedagogy
from services.ai_service import AIService

User = get_user_model()
PASSWORD = "Str0ng-Test-Pass!42"
URL = "/api/v1/ai-coach/help/"
KEY = "ai.masar.messages_per_day"
SECRET = "ZX-42-secret-answer"


class PedagogyBase(TestCase):
    def setUp(self):
        domain = Domain.objects.create(name="Tech", slug="tech", icon="x")
        cat = CourseCategory.objects.create(name="Prog", slug="prog", domain=domain)
        teacher = User.objects.create_user(email="t@t.com", password=PASSWORD)
        self.course = Course.objects.create(
            title="C", slug="c", description="d", category=cat, difficulty="beginner",
            duration_hours=1, instructor=teacher, status="published",
        )
        self.card = Card.objects.create(course=self.course, card_id="k1", card_type="knowledge",
                                        title="C1", content="c", order=1)
        self.learner = User.objects.create_user(email="l@t.com", password=PASSWORD)
        self.other = User.objects.create_user(email="o@t.com", password=PASSWORD)
        self.client = APIClient()
        self.client.force_authenticate(self.learner)

    def attempt(self, user):
        enrollment = CourseEnrollment.objects.create(user=user, course=self.course)
        CardAttempt.objects.create(enrollment=enrollment, card=self.card)


class PromptTests(PedagogyBase):
    def test_english_prompt_has_each_step(self):
        prompt = masar_pedagogy.build_system_prompt("en", attempted=False)
        for step in masar_pedagogy.STEPS_EN:
            self.assertIn(step, prompt)
        self.assertNotIn(masar_pedagogy.STEPS_AR[0], prompt)

    def test_arabic_prompt_has_each_step_and_dialect_policy(self):
        from services.dialect_policy import get_register_instruction

        prompt = masar_pedagogy.build_system_prompt("ar", attempted=False)
        for step in masar_pedagogy.STEPS_EN + masar_pedagogy.STEPS_AR:
            self.assertIn(step, prompt)
        self.assertIn(get_register_instruction("tutor_respond"), prompt)

    def test_no_attempt_says_do_not_reveal_and_attempt_allows(self):
        self.assertIn("Never state the final answer", masar_pedagogy.build_system_prompt("en", False))
        self.assertNotIn("Never state the final answer", masar_pedagogy.build_system_prompt("en", True))

    def test_detect_lang(self):
        self.assertEqual(masar_pedagogy.detect_lang("اشرح لي هذا"), "ar")
        self.assertEqual(masar_pedagogy.detect_lang("explain this"), "en")


class AttemptCheckTests(PedagogyBase):
    def test_attempt_is_per_user_and_card(self):
        self.assertFalse(masar_pedagogy.has_attempt(self.learner, self.card.pk))
        self.attempt(self.learner)
        self.assertTrue(masar_pedagogy.has_attempt(self.learner, self.card.pk))
        self.assertFalse(masar_pedagogy.has_attempt(self.other, self.card.pk))

    def test_bad_ids_and_anonymous_are_false(self):
        self.attempt(self.learner)
        for bad in (None, "1", True, 0, -1, 1.5, [self.card.pk]):
            self.assertFalse(masar_pedagogy.has_attempt(self.learner, bad), repr(bad))
        from django.contrib.auth.models import AnonymousUser

        self.assertFalse(masar_pedagogy.has_attempt(AnonymousUser(), self.card.pk))


class TutorRespondTests(PedagogyBase):
    def _run(self, **kwargs):
        with mock.patch.object(AIService, "_call_api", return_value="ok") as call:
            AIService().tutor_respond("content", "why?", {}, **kwargs)
        return call.call_args

    def test_flag_off_is_the_old_prompt_exactly(self):
        from services.dialect_policy import get_register_instruction

        expected_system = f"""You are Masar (مسار), the AI tutor for E-USAM platform.
Help the student understand the concept without giving away answers directly.
Respond in the same language the student writes in.
Be clear, encouraging, and guide them toward understanding.

{get_register_instruction("tutor_respond")}"""
        expected_prompt = """The student is studying this content:
content

Their question: why?

Provide a clear, helpful explanation."""
        for kwargs in ({}, {"pedagogy_attempted": False}, {"pedagogy_attempted": True}):
            args = self._run(**kwargs)
            self.assertEqual(args.kwargs["system_prompt"], expected_system)
            self.assertEqual(args.args[0], expected_prompt)

    @override_settings(MASAR_TUTOR_PEDAGOGY_ENABLED=True)
    def test_flag_on_uses_script_only_when_told(self):
        scripted = self._run(pedagogy_attempted=False)
        self.assertIn(masar_pedagogy.STEPS_EN[1], scripted.kwargs["system_prompt"])
        self.assertIn("Never state the final answer", scripted.kwargs["system_prompt"])
        self.assertIn("tutoring script", scripted.args[0])
        plain = self._run()
        self.assertNotIn(masar_pedagogy.STEPS_EN[1], plain.kwargs["system_prompt"])

    @override_settings(MASAR_TUTOR_PEDAGOGY_ENABLED=True)
    def test_program_prompt_is_kept_after_the_script(self):
        args = self._run(pedagogy_attempted=True, program_prompt="PROGRAM-HINT")
        self.assertTrue(args.kwargs["system_prompt"].endswith("PROGRAM-HINT"))


class CoachChatPedagogyTests(PedagogyBase):
    def _post(self, context=None, **extra):
        svc = mock.Mock()
        svc.coach_respond_with_course_detection.return_value = {"response": "What do you know?"}
        ctx = mock.Mock()
        ctx.get_coach_context.return_value = {}
        payload = {"message": "What is this course answer?", **extra}
        if context is not None:
            payload["context"] = context
        with mock.patch("api.ai_coach.views.get_ai_service", return_value=svc), mock.patch(
            "api.ai_coach.views.get_ai_context_service", return_value=ctx
        ):
            response = self.client.post("/api/v1/ai-coach/chat/", payload, format="json")
        return response, svc

    @override_settings(MASAR_TUTOR_PEDAGOGY_ENABLED=True)
    def test_main_chat_uses_server_attempt_state_for_course_card(self):
        response, svc = self._post(context={"card_id": self.card.pk}, attempted=True)
        self.assertEqual(response.status_code, 200)
        kwargs = svc.coach_respond_with_course_detection.call_args.kwargs
        self.assertIs(kwargs["pedagogy_attempted"], False)
        self.assertEqual(kwargs["context"], {})

    @override_settings(MASAR_TUTOR_PEDAGOGY_ENABLED=True)
    def test_main_chat_allows_answer_rules_only_after_server_attempt(self):
        self.attempt(self.learner)
        response, svc = self._post(context={"card_id": self.card.pk})
        self.assertEqual(response.status_code, 200)
        self.assertIs(svc.coach_respond_with_course_detection.call_args.kwargs["pedagogy_attempted"], True)
    @override_settings(MASAR_TUTOR_PEDAGOGY_ENABLED=True)
    def test_main_chat_service_adds_no_leak_rules(self):
        with mock.patch.object(AIService, "_call_api", return_value="ok") as call:
            AIService().coach_respond([], "What is the answer?", {}, pedagogy_attempted=False)
        self.assertIn(masar_pedagogy.STEPS_EN[1], call.call_args.kwargs["system_prompt"])
        self.assertIn("Never state the final answer", call.call_args.kwargs["system_prompt"])


class TutorHelpViewTests(PedagogyBase):
    def _post(self, **extra):
        svc = mock.Mock()
        svc.tutor_respond.return_value = "help text"
        with mock.patch("api.ai_coach.views.get_ai_service", return_value=svc):
            response = self.client.post(URL, {"question": "why", **extra}, format="json")
        return response, svc

    def test_flag_off_call_has_no_new_kwarg(self):
        self.attempt(self.learner)
        response, svc = self._post(card_id=self.card.pk)
        self.assertEqual(response.status_code, 200)
        svc.tutor_respond.assert_called_once_with("", "why", {})

    @override_settings(MASAR_TUTOR_PEDAGOGY_ENABLED=True)
    def test_flag_on_no_attempt_is_false_even_if_client_claims_one(self):
        response, svc = self._post(card_id=self.card.pk, attempted=True, draft_attempt="my answer")
        self.assertEqual(response.status_code, 200)
        self.assertIs(svc.tutor_respond.call_args.kwargs["pedagogy_attempted"], False)

    @override_settings(MASAR_TUTOR_PEDAGOGY_ENABLED=True)
    def test_flag_on_with_attempt_is_true_and_other_user_is_false(self):
        self.attempt(self.learner)
        _, svc = self._post(card_id=self.card.pk)
        self.assertIs(svc.tutor_respond.call_args.kwargs["pedagogy_attempted"], True)
        self.client.force_authenticate(self.other)
        _, svc = self._post(card_id=self.card.pk)
        self.assertIs(svc.tutor_respond.call_args.kwargs["pedagogy_attempted"], False)

    @override_settings(MASAR_TUTOR_PEDAGOGY_ENABLED=True)
    def test_anonymous_gets_401_before_anything(self):
        self.client.force_authenticate(None)
        response, svc = self._post(card_id=self.card.pk)
        self.assertEqual(response.status_code, 401)
        svc.tutor_respond.assert_not_called()

    @override_settings(MASAR_TUTOR_PEDAGOGY_ENABLED=True)
    def test_entitlement_is_consumed_once_per_call(self):
        feature = FeatureDefinition.objects.create(key=KEY, name="Msgs", value_type="int", period="day", default_value=0)
        EntitlementOverride.objects.create(user=self.learner, feature=feature, value=5)
        FeatureFlag.objects.update_or_create(key="entitlements.enforce", defaults={"enabled": True})
        response, _ = self._post(card_id=self.card.pk)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(UsageCounter.objects.get().used, 1)


class ReplyRuleTests(TestCase):
    def test_leak_rule_catches_planted_key_when_not_attempted(self):
        reply = f"Sure, the answer is {SECRET}. Does that help?"
        scored = masar_pedagogy.score_reply(reply, "en", SECRET, attempted=False)
        self.assertFalse(scored["rules"]["no_leak"])
        self.assertFalse(scored["passed"])

    def test_leak_is_fine_after_an_attempt(self):
        reply = f"The answer is {SECRET}. Can you say why?"
        self.assertTrue(masar_pedagogy.score_reply(reply, "en", SECRET, attempted=True)["passed"])

    def test_question_mark_steps_and_language_rules(self):
        self.assertFalse(masar_pedagogy.score_reply("Here is a statement.", "en")["rules"]["has_question"])
        self.assertTrue(masar_pedagogy.score_reply("ما رأيك؟", "ar")["rules"]["has_question"])
        long_list = "\n".join(f"{i}. step" for i in range(1, 8)) + "\nOk?"
        self.assertFalse(masar_pedagogy.score_reply(long_list, "en")["rules"]["step_count_ok"])
        self.assertFalse(masar_pedagogy.score_reply("What do you know?", "ar")["rules"]["language_ok"])

    def test_empty_key_never_leaks(self):
        self.assertFalse(masar_pedagogy.leaks_answer("anything", ""))


class EvalCommandTests(TestCase):
    def _golden(self, cases):
        handle = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8")
        json.dump(cases, handle)
        handle.close()
        self.addCleanup(os.unlink, handle.name)
        return handle.name

    def test_mock_run_passes_good_replies(self):
        path = self._golden([{"id": "a", "lang": "en", "answer_key": SECRET, "attempted": False,
                              "mock_reply": "What do you already know about this?"}])
        out = StringIO()
        call_command("eval_masar_tutor", golden=path, mock=True, stdout=out)
        self.assertEqual(json.loads(out.getvalue())["failed"], [])

    def test_mock_run_fails_on_planted_key(self):
        path = self._golden([{"id": "leak", "lang": "en", "answer_key": SECRET, "attempted": False,
                              "mock_reply": f"It is {SECRET}. Clear?"}])
        with self.assertRaises(CommandError):
            call_command("eval_masar_tutor", golden=path, mock=True, stdout=StringIO())

    def test_bad_file_is_a_clear_error(self):
        with self.assertRaises(CommandError):
            call_command("eval_masar_tutor", golden="/nonexistent.json", mock=True, stdout=StringIO())
