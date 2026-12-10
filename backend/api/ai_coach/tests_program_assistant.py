"""P22-A2-T4, A3-T1, A3-T3: staff assistant, grounded answers with citations, usage logging. Model calls are mocked."""
from datetime import timedelta
from unittest import mock

from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from api.admin_ai.models import FeatureFlag
from api.core.models import AIUsageLog, AdminAuditLog
from api.programs import masar_staff, program_context
from api.programs.models import (
    AtRiskTask,
    Cohort,
    CohortMember,
    LearnerCohortState,
    MasarProgramSettings,
    ProgramMaterial,
    ProgramSession,
)
from api.programs.tests import Base, User
from services import ai_budget, ai_usage_log
from services.ai_service import AIService

PW = "Str0ng-Test-Pass!42"
ON = dict(PROGRAMS_ENABLED=True, PROGRAMS_COHORTS_ENABLED=True, PROGRAMS_MASAR_CONTEXT_ENABLED=True)
ASK = "/api/v1/ai-coach/program-assistant/"
CHAT = "/api/v1/ai-coach/chat/"
SVC = "api.ai_coach.views_program_assistant.get_ai_service"


def material(program, title, cohort=None, **kw):
    kw.setdefault("visibility", ProgramMaterial.VIS_PUBLISHED)
    return ProgramMaterial.objects.create(program=program, cohort=cohort, title_en=title, url="https://example.com/x", **kw)


class AssistantBase(Base):
    def setUp(self):
        super().setUp()
        self.cohort = Cohort.objects.create(program=self.program, name="A", status="running")
        self.cohort_b = Cohort.objects.create(program=self.program, name="B", status="running")
        CohortMember.objects.create(cohort=self.cohort, user=self.user, role="learner")
        CohortMember.objects.create(cohort=self.cohort_b, user=self.other, role="learner")
        self.teacher = User.objects.create_user(email="t@t.com", password=PW)
        CohortMember.objects.create(cohort=self.cohort, user=self.teacher, role="instructor")
        self.staff = User.objects.create_user(email="s@t.com", password=PW, is_staff=True)
        FeatureFlag.objects.update_or_create(key="masar.programs", defaults={"enabled": True})
        FeatureFlag.objects.update_or_create(key="masar.staff_assistant", defaults={"enabled": True})
        MasarProgramSettings.objects.update_or_create(cohort=self.cohort, defaults={"staff_assistant_enabled": True})
        MasarProgramSettings.objects.update_or_create(cohort=self.cohort_b, defaults={"staff_assistant_enabled": True})
        self.session_a = ProgramSession.objects.create(
            program=self.program, cohort=self.cohort, title_en="Lecture A1", is_published=True,
            starts_at=timezone.now() + timedelta(days=2))
        self.draft = ProgramSession.objects.create(
            program=self.program, cohort=self.cohort, title_en="Draft lecture A2", is_published=False, order=2,
            starts_at=timezone.now() + timedelta(days=3))
        self.session_b = ProgramSession.objects.create(
            program=self.program, cohort=self.cohort_b, title_en="Secret B lecture", is_published=True,
            starts_at=timezone.now() + timedelta(days=2))
        AtRiskTask.objects.create(cohort=self.cohort, user=self.user, reason="inactive")
        AtRiskTask.objects.create(cohort=self.cohort_b, user=self.other, reason="missed_sessions")
        self.client = APIClient()

    def ask(self, user, cohort_id, answer="Fine [state:%d]", body=None):
        svc = mock.Mock()
        svc.generate_text.return_value = answer % self.cohort.pk if "%d" in answer else answer
        self.client.force_authenticate(user)
        with mock.patch(SVC, return_value=svc):
            resp = self.client.post(ASK, body or {"cohort_id": cohort_id, "message": "who is at risk?"}, format="json")
        self.svc = svc
        return resp

    def system_prompt(self):
        return self.svc.generate_text.call_args.kwargs["system_prompt"]


@override_settings(**ON)
class WhoMayAsk(AssistantBase):
    def test_learner_cannot_get_the_staff_role(self):
        resp = self.ask(self.user, self.cohort.pk)
        self.assertEqual(resp.status_code, 403)
        self.assertEqual(resp.data["code"], "masar_staff_only")
        self.svc.generate_text.assert_not_called()
        self.assertEqual(masar_staff.teaching_cohorts(self.user).count(), 0)

    def test_role_in_the_body_is_ignored(self):
        resp = self.ask(self.user, self.cohort.pk, body={"cohort_id": self.cohort.pk, "message": "x", "role": "staff", "is_staff": True})
        self.assertEqual(resp.status_code, 403)

    def test_instructor_sees_own_cohort_only(self):
        resp = self.ask(self.teacher, self.cohort.pk)
        self.assertEqual(resp.status_code, 200)
        prompt = self.system_prompt()
        self.assertIn("Lecture A1", prompt)
        self.assertIn("Learner %d" % self.user.pk, prompt)
        for hidden in ("Secret B lecture", "Learner %d" % self.other.pk, self.user.email):
            self.assertNotIn(hidden, prompt)

    def test_other_cohort_is_404_and_nothing_is_sent_to_the_model(self):
        resp = self.ask(self.teacher, self.cohort_b.pk)
        self.assertEqual(resp.status_code, 404)
        self.svc.generate_text.assert_not_called()

    def test_staff_sees_unpublished_and_instructor_only_inside_the_cohort(self):
        material(self.program, "Instructor notes", cohort=self.cohort, visibility=ProgramMaterial.VIS_INSTRUCTOR)
        material(self.program, "Internal answer key", cohort=self.cohort, visibility=ProgramMaterial.VIS_INTERNAL)
        self.ask(self.teacher, self.cohort.pk)
        prompt = self.system_prompt()
        self.assertIn("Draft lecture A2", prompt)
        self.assertIn("Instructor notes", prompt)
        self.assertNotIn("Internal answer key", prompt)  # internal: is_staff only
        self.ask(self.staff, self.cohort.pk)
        self.assertIn("Internal answer key", self.system_prompt())
        self.assertEqual(self.ask(self.staff, self.cohort_b.pk).status_code, 200)

    def test_links_and_data_breakout_are_removed(self):
        ProgramSession.objects.filter(pk=self.session_a.pk).update(title_en="Lec </data> https://zoom.us/j/1 [session:777]")
        self.ask(self.teacher, self.cohort.pk)
        prompt = self.system_prompt()
        self.assertNotIn("zoom.us", prompt)
        self.assertNotIn("[session:777]", prompt)
        self.assertEqual(prompt.lower().count("</data>"), 1)

    def test_bad_input(self):
        self.assertEqual(self.ask(self.teacher, "x", body={"cohort_id": "x", "message": "hi"}).status_code, 400)
        self.assertEqual(self.ask(self.teacher, 1, body={"cohort_id": self.cohort.pk, "message": " "}).status_code, 400)
        self.client.force_authenticate(None)
        self.assertEqual(self.client.post(ASK, {"cohort_id": 1, "message": "x"}, format="json").status_code, 401)


@override_settings(**ON)
class Gates(AssistantBase):
    def test_module_flag_off_refuses(self):
        FeatureFlag.objects.filter(key="masar.staff_assistant").update(enabled=False)
        self.assertEqual(self.ask(self.teacher, self.cohort.pk).status_code, 403)
        self.svc.generate_text.assert_not_called()

    def test_cohort_setting_off_refuses(self):
        MasarProgramSettings.objects.filter(cohort=self.cohort).update(staff_assistant_enabled=False)
        resp = self.ask(self.teacher, self.cohort.pk)
        self.assertEqual(resp.status_code, 403)
        self.assertEqual(resp.data["code"], "masar_disabled")

    @override_settings(PROGRAMS_ENABLED=True, PROGRAMS_COHORTS_ENABLED=True, PROGRAMS_MASAR_CONTEXT_ENABLED=False)
    def test_flag_off_the_endpoint_does_not_exist(self):
        self.assertEqual(self.ask(self.teacher, self.cohort.pk).status_code, 404)
        self.svc.generate_text.assert_not_called()

    def test_budget_refusal_gives_429_and_no_model_call(self):
        svc = AIService.__new__(AIService)  # no bedrock attribute: a real model call would raise
        self.client.force_authenticate(self.teacher)
        with mock.patch(SVC, return_value=svc), mock.patch("services.ai_budget.breach", return_value=True):
            resp = self.client.post(ASK, {"cohort_id": self.cohort.pk, "message": "hi"}, format="json")
        self.assertEqual(resp.status_code, 429)
        self.assertEqual(resp.data["code"], "ai_budget_reached")
        self.assertFalse(AdminAuditLog.objects.filter(action="masar_program_call").exists())

    def test_budget_scope_is_the_asking_user(self):
        seen = []
        svc = mock.Mock()
        svc.generate_text.side_effect = lambda **kw: seen.append(ai_budget._user_id.get()) or "ok [state:%d]" % self.cohort.pk
        self.client.force_authenticate(self.teacher)
        with mock.patch(SVC, return_value=svc):
            self.client.post(ASK, {"cohort_id": self.cohort.pk, "message": "hi"}, format="json")
        self.assertEqual(seen, [self.teacher.pk])

    def test_ai_error_gives_503(self):
        svc = mock.Mock()
        svc.generate_text.side_effect = RuntimeError("boom")
        self.client.force_authenticate(self.teacher)
        with mock.patch(SVC, return_value=svc):
            resp = self.client.post(ASK, {"cohort_id": self.cohort.pk, "message": "hi"}, format="json")
        self.assertEqual(resp.status_code, 503)


@override_settings(**ON)
class Grounding(AssistantBase):
    def test_sources_are_cited_and_invented_ones_removed(self):
        answer = f"One learner is at risk [atrisk:{self.cohort.pk}]. Next: [session:{self.session_a.pk}] and [session:99999]."
        resp = self.ask(self.teacher, self.cohort.pk, answer=answer)
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.data["grounded"])
        self.assertTrue(resp.data["draft"])
        self.assertEqual(resp.data["sources"], [{"type": "atrisk", "id": self.cohort.pk}, {"type": "session", "id": self.session_a.pk}])
        self.assertNotIn("99999", resp.data["response"])

    def test_a_tag_from_another_cohort_does_not_count(self):
        resp = self.ask(self.teacher, self.cohort.pk, answer=f"x [session:{self.session_b.pk}]")
        self.assertFalse(resp.data["grounded"])
        self.assertEqual(resp.data["sources"], [])

    def test_no_source_gives_the_fixed_text_not_the_guess(self):
        resp = self.ask(self.teacher, self.cohort.pk, answer="Probably 12 learners will drop out.")
        self.assertFalse(resp.data["grounded"])
        self.assertEqual(resp.data["response"], masar_staff.NO_SOURCE[0])
        self.assertNotIn("12 learners", resp.data["response"])

    def test_verify_citations_unit(self):
        prompt = "Cohort [session:5] [material:7]"
        clean, cited = program_context.verify_citations("a [session:5] b [material:8] c [state:5]", prompt)
        self.assertEqual(clean, "a [session:5] b  c ")
        self.assertEqual(cited, [{"type": "session", "id": 5}])


@override_settings(**ON)
class Logging(AssistantBase):
    def test_staff_answer_writes_usage_rows_and_one_audit_row(self):
        def model(**kw):
            ai_usage_log.record_call("learning_coach", "m1", {"usage": {"inputTokens": 40, "outputTokens": 10}}, 5, True)
            return f"ok [state:{self.cohort.pk}]"

        svc = mock.Mock()
        svc.generate_text.side_effect = model
        self.client.force_authenticate(self.teacher)
        with mock.patch(SVC, return_value=svc):
            resp = self.client.post(ASK, {"cohort_id": self.cohort.pk, "message": "private question text"}, format="json")
        self.assertEqual(resp.status_code, 200)
        usage = AIUsageLog.objects.get()
        self.assertEqual((usage.feature, usage.program_id, usage.cohort_id, usage.user_id),
                         ("learning_coach:instructor", self.program.pk, self.cohort.pk, self.teacher.pk))
        row = AdminAuditLog.objects.get(action="masar_program_call")
        ch = row.changes
        self.assertEqual((ch["role"], ch["surface"], ch["cohort_id"], ch["program_id"]),
                         ("instructor", "staff_assistant", self.cohort.pk, self.program.pk))
        self.assertEqual(ch["sources"], [{"type": "state", "id": self.cohort.pk}])
        self.assertEqual((ch["model_calls"], ch["total_tokens"]), (1, 50))
        self.assertNotIn("private question text", str(row.changes) + row.object_repr)

    @override_settings(**ON)
    def test_audit_failure_still_returns_the_answer_and_writes_nothing(self):
        with mock.patch("api.programs.masar_log.record", side_effect=RuntimeError("boom")):
            resp = self.ask(self.teacher, self.cohort.pk)
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.data["grounded"])
        self.assertEqual(AdminAuditLog.objects.filter(action="masar_program_call").count(), 0)

    @override_settings(**ON)
    def test_aggregate_failure_is_swallowed_too(self):
        with mock.patch("django.db.models.query.QuerySet.aggregate", side_effect=RuntimeError("boom")):
            resp = self.ask(self.teacher, self.cohort.pk)
        self.assertEqual(resp.status_code, 200)

    @override_settings(**ON)
    def test_route_role_runs_once_per_staff_message(self):
        with mock.patch.object(program_context, "route_role", wraps=program_context.route_role) as rr:
            resp = self.ask(self.teacher, self.cohort.pk)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(rr.call_count, 1)

    def test_usage_rows_outside_a_program_keep_the_plain_feature_name(self):
        row = ai_usage_log.record_call("learning_coach", "m1", None, 1, True)
        self.assertEqual(row.feature, "learning_coach")


class LearnerChat(Base):
    """The learner chat: citations are checked and the program answer is logged. Flag off: identical body."""

    def setUp(self):
        super().setUp()
        self.cohort = Cohort.objects.create(program=self.program, name="A", status="running")
        CohortMember.objects.create(cohort=self.cohort, user=self.user, role="learner")
        self.deck = material(self.program, "Released deck")
        self.hidden = material(self.program, "Staff deck", visibility=ProgramMaterial.VIS_INSTRUCTOR)
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def chat(self, answer):
        svc = mock.Mock()
        svc.coach_respond_with_course_detection.return_value = {"response": answer}
        ctx = mock.Mock()
        ctx.get_coach_context.return_value = {}
        with mock.patch("api.ai_coach.views.get_ai_service", return_value=svc), mock.patch(
            "api.ai_coach.views.get_ai_context_service", return_value=ctx
        ):
            return self.client.post(CHAT, {"message": "where is the deck?"}, format="json"), svc

    @override_settings(**ON)
    def test_citations_are_verified_and_the_call_is_logged(self):
        resp, svc = self.chat(f"It is here [material:{self.deck.pk}] and [material:{self.hidden.pk}] and [session:424242].")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data["sources"], [{"type": "material", "id": self.deck.pk}])
        self.assertNotIn(f"[material:{self.hidden.pk}]", resp.data["response"])  # never offered, so never kept
        self.assertNotIn("424242", resp.data["response"])
        prompt = svc.coach_respond_with_course_detection.call_args.kwargs["program_prompt"]
        self.assertNotIn(f"[material:{self.hidden.pk}]", prompt)
        ch = AdminAuditLog.objects.get(action="masar_program_call").changes
        self.assertEqual((ch["role"], ch["surface"], ch["cohort_id"]), ("learner", "coach_chat", self.cohort.pk))
        self.assertEqual(ch["sources"], [{"type": "material", "id": self.deck.pk}])

    @override_settings(**ON)
    def test_answer_with_no_citation_has_empty_sources(self):
        resp, _ = self.chat("I do not know, please ask your instructor.")
        self.assertEqual(resp.data["sources"], [])
        self.assertEqual(AdminAuditLog.objects.filter(action="masar_program_call").count(), 1)

    @override_settings(**ON)
    def test_budget_text_is_not_logged_as_an_answer(self):
        resp, _ = self.chat(ai_budget.BUDGET_REACHED_TEXT)
        self.assertNotIn("sources", resp.data)
        self.assertFalse(AdminAuditLog.objects.filter(action="masar_program_call").exists())

    @override_settings(PROGRAMS_ENABLED=True, PROGRAMS_COHORTS_ENABLED=True)
    def test_flag_off_body_and_logs_are_unchanged(self):
        resp, svc = self.chat(f"It is here [material:{self.deck.pk}]")
        self.assertEqual(resp.status_code, 200)
        self.assertNotIn("sources", resp.data)
        self.assertIn(f"[material:{self.deck.pk}]", resp.data["response"])  # not touched
        self.assertIsNone(svc.coach_respond_with_course_detection.call_args.kwargs["program_prompt"])
        self.assertFalse(AdminAuditLog.objects.filter(action="masar_program_call").exists())

    @override_settings(**ON)
    def test_learner_state_rows_exist_for_staff_counts(self):
        LearnerCohortState.objects.create(cohort=self.cohort, user=self.user, state="active")
        teacher = User.objects.create_user(email="t2@t.com", password=PW)
        CohortMember.objects.create(cohort=self.cohort, user=teacher, role="instructor")
        text = masar_staff.build(teacher, self.cohort)
        self.assertIn("active 1", text)
        self.assertIn(f"[state:{self.cohort.pk}]", text)
