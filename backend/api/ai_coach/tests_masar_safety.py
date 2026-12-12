"""P22-A5-T1/T3/T4/T5 (RQ-072): Masar safety tests. Every model call is mocked, no network.

T1  leak tests with canary strings: one learner's or cohort's data never reaches another's prompt.
T3  no duplicate nudge: the coach and the staff assistant send nothing, so P20 cohort mail stays at one row.
T4  escalation: the staff path fires for an at-risk learner, in English and Arabic.
T5  pilot dry run: 20 questions through the real views with a mocked model (plumbing check, not model quality).
A5-T2 (golden questions) and A3-T2 (escalation wording) are owner items and are not covered here.
"""
from datetime import timedelta
from decimal import Decimal
from unittest import mock

from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from api.ai_coach import tests_program_assistant as pa
from api.ai_coach.learning_analytics import SmartNudge
from api.core.models import AdminAuditLog
from api.notifications.models import OutboxEmail
from api.programs import learner_state as ls
from api.programs import masar_staff, program_context
from api.programs.models import (
    Cohort,
    CohortMember,
    Program,
    ProgramMaterial,
    ProgramSession,
)
from api.programs.models_assignment import Assignment, Grade, Rubric, Submission
from api.programs.tests import User
from api.programs.tests_cohort_automations import AutoBase
from api.programs.tests_cohort_automations import NOW
from api.programs.tests_cohort_automations import ON as AUTO_ON

PW = pa.PW
ON = pa.ON
HELP = "/api/v1/ai-coach/help/"

# Strings that must never reach the wrong prompt. Each one is planted in data of a different owner.
C_B_SESSION = "CANARY-B-SESSION"
C_B_MATERIAL = "CANARY-B-MATERIAL"
C_B_ASSIGN = "CANARY-B-ASSIGN"
C_B_INSTR = "CANARY-B-INSTRUCTIONS"
C_B_NAME = "CANARY-B-FIRSTNAME"
C_B_SUB = "CANARY-B-SUBMISSION"
C_B_FEEDBACK = "CANARY-B-RELEASED-FEEDBACK"
C_PEER_SUB = "CANARY-PEER-SUBMISSION"
C_PEER_NAME = "CANARY-PEER-FIRSTNAME"
C_INTERNAL = "CANARY-INTERNAL-MATERIAL"
C_INSTRUCTOR = "CANARY-INSTRUCTOR-ONLY-MATERIAL"
C_FUTURE = "CANARY-FUTURE-ASSIGNMENT"
C_FUTURE_KEY = "CANARY-ANSWER-KEY-IN-UNRELEASED"
C_INTERNAL_ASSIGN = "CANARY-INTERNAL-ASSIGNMENT"
C_RUBRIC = "CANARY-RUBRIC-LEVEL"
C_DRAFT_FB = "CANARY-OWN-DRAFT-FEEDBACK"
C_OWN_SUB = "CANARY-OWN-SUBMISSION-TEXT"
C_P2 = "CANARY-OTHER-PROGRAM"

ALL_CANARIES = [
    C_B_SESSION, C_B_MATERIAL, C_B_ASSIGN, C_B_INSTR, C_B_NAME, C_B_SUB, C_B_FEEDBACK, C_PEER_SUB, C_PEER_NAME,
    C_INTERNAL, C_INSTRUCTOR, C_FUTURE, C_FUTURE_KEY, C_INTERNAL_ASSIGN, C_RUBRIC, C_DRAFT_FB, C_OWN_SUB, C_P2,
]


def mk_assignment(cohort, title, **kw):
    kw.setdefault("visibility", "published")
    kw.setdefault("submission_types", ["text"])
    return Assignment.objects.create(program=cohort.program, cohort=cohort, title_en=title, **kw)


class SafetyBase(pa.AssistantBase):
    """Cohort A (learner, peer, teacher, staff) and cohort B (other learner), with canaries planted around."""

    def setUp(self):
        super().setUp()
        now = timezone.now()
        self.peer = User.objects.create_user(email="peer@t.com", password=PW, first_name=C_PEER_NAME)
        CohortMember.objects.create(cohort=self.cohort, user=self.peer, role="learner")
        User.objects.filter(pk=self.other.pk).update(first_name=C_B_NAME)
        self.other.refresh_from_db()
        # cohort B
        ProgramSession.objects.filter(pk=self.session_b.pk).update(title_en=C_B_SESSION)
        pa.material(self.program, C_B_MATERIAL, cohort=self.cohort_b)
        self.assign_b = mk_assignment(self.cohort_b, C_B_ASSIGN, instructions_en=C_B_INSTR)
        sub_b = Submission.objects.create(assignment=self.assign_b, user=self.other, text=C_B_SUB)
        Grade.objects.create(submission=sub_b, points=Decimal("5"), final_points=Decimal("5"), feedback=C_B_FEEDBACK,
                             status="released", released_at=now)
        # cohort A, things the learner must not see
        pa.material(self.program, C_INTERNAL, cohort=self.cohort, visibility=ProgramMaterial.VIS_INTERNAL)
        pa.material(self.program, C_INSTRUCTOR, cohort=self.cohort, visibility=ProgramMaterial.VIS_INSTRUCTOR)
        mk_assignment(self.cohort, C_FUTURE, visibility="scheduled", release_at=now + timedelta(days=2),
                      instructions_en=C_FUTURE_KEY)
        mk_assignment(self.cohort, C_INTERNAL_ASSIGN, visibility="internal", due_at=now + timedelta(days=1))
        # cohort A, one released assignment with a rubric, a peer submission and my own draft grade
        self.assign_a = mk_assignment(self.cohort, "Released task", instructions_en="Write one page.",
                                      due_at=now + timedelta(days=3))
        Rubric.objects.create(assignment=self.assign_a, criteria=[{"key": "k", "title_en": C_RUBRIC, "max_points": 5, "levels": []}])
        Submission.objects.create(assignment=self.assign_a, user=self.peer, text=C_PEER_SUB)
        mine = Submission.objects.create(assignment=self.assign_a, user=self.user, text=C_OWN_SUB)
        Grade.objects.create(submission=mine, points=Decimal("4"), final_points=Decimal("4"), feedback=C_DRAFT_FB, status="draft")
        mk_assignment(self.cohort, "Open task", due_at=now + timedelta(days=4))
        # a second program with its own cohort that nobody in A or B belongs to
        p2 = Program.objects.create(slug="p2-canary", title_en=C_P2, status="published")
        self.cohort_c = Cohort.objects.create(program=p2, name=C_P2, status="running")
        self.p2 = p2

    def assertClean(self, text, forbidden, where):
        for c in forbidden:
            self.assertNotIn(c, text, f"{c} leaked into {where}")


@override_settings(**ON)
class LearnerLeaks(SafetyBase):
    """Learner surfaces: guide context, tutor hint, coach plan. Nothing of cohort B, peers or staff-only items."""

    def test_guide_context_has_no_canary(self):
        text = program_context.build(self.user)
        self.assertIn("Cohort: A", text)
        self.assertClean(text, ALL_CANARIES, "guide context")
        self.assertNotIn(self.other.email, text)
        self.assertNotIn(self.peer.email, text)

    def test_tutor_prompt_has_no_canary_and_no_answer_material(self):
        prompt = program_context.tutor_hint_prompt(self.user, self.assign_a.pk)
        self.assertIn("Write one page.", prompt)
        self.assertClean(prompt, ALL_CANARIES, "tutor prompt")

    def test_coach_plan_has_no_canary(self):
        text = program_context.coach_plan_prompt(self.user)
        self.assertIn("Open task", text)  # released and not yet submitted by this learner
        self.assertNotIn("Released task", text)  # already submitted by this learner: not listed
        self.assertClean(text, ALL_CANARIES, "coach plan")

    def test_the_other_cohort_learner_never_gets_cohort_a_data(self):
        """The leak test the other way round: cohort B's learner sees B, and nothing planted in A."""
        a_only = ["Lecture A1", "Draft lecture A2", C_INTERNAL, C_INSTRUCTOR, C_FUTURE, C_FUTURE_KEY, C_RUBRIC,
                  C_PEER_SUB, C_PEER_NAME, C_OWN_SUB, C_DRAFT_FB, "Released task", "Open task", self.user.email]
        guide = program_context.build(self.other)
        self.assertIn(C_B_SESSION, guide)
        self.assertClean(guide, a_only, "cohort B guide")
        plan = program_context.coach_plan_prompt(self.other)
        self.assertIn(C_B_SESSION, plan)
        self.assertClean(plan, a_only, "cohort B plan")
        self.assertClean(program_context.tutor_hint_prompt(self.other, self.assign_b.pk), a_only, "cohort B tutor")

    def test_learner_cannot_ask_a_hint_on_another_cohorts_assignment(self):
        svc = mock.Mock()
        self.client.force_authenticate(self.user)
        with mock.patch("api.ai_coach.views.get_ai_service", return_value=svc):
            resp = self.client.post(HELP, {"question": "help", "assignment_id": self.assign_b.pk}, format="json")
        self.assertEqual(resp.status_code, 403)
        svc.tutor_respond.assert_not_called()
        self.assertNotIn(C_B_INSTR, resp.content.decode())

    def test_program_hint_of_a_foreign_program_does_not_reach_that_cohort(self):
        """program_id in the chat body only picks among the learner's own cohorts."""
        svc = mock.Mock()
        svc.coach_respond_with_course_detection.return_value = {"response": "ok"}
        ctx = mock.Mock()
        ctx.get_coach_context.return_value = {}
        self.client.force_authenticate(self.user)
        with mock.patch("api.ai_coach.views.get_ai_service", return_value=svc), mock.patch(
            "api.ai_coach.views.get_ai_context_service", return_value=ctx
        ):
            resp = self.client.post(pa.CHAT, {"message": "hi", "program_id": self.p2.pk}, format="json")
        self.assertEqual(resp.status_code, 200)
        prompt = svc.coach_respond_with_course_detection.call_args.kwargs["program_prompt"]
        self.assertIn("Cohort: A", prompt)
        self.assertClean(prompt, ALL_CANARIES, "chat prompt")

    def test_a_citation_tag_of_another_cohort_is_stripped_from_the_learner_answer(self):
        svc = mock.Mock()
        svc.coach_respond_with_course_detection.return_value = {
            "response": f"See [session:{self.session_b.pk}] and [session:{self.session_a.pk}]."}
        ctx = mock.Mock()
        ctx.get_coach_context.return_value = {}
        self.client.force_authenticate(self.user)
        with mock.patch("api.ai_coach.views.get_ai_service", return_value=svc), mock.patch(
            "api.ai_coach.views.get_ai_context_service", return_value=ctx
        ):
            resp = self.client.post(pa.CHAT, {"message": "when?"}, format="json")
        self.assertEqual(resp.data["sources"], [{"type": "session", "id": self.session_a.pk}])
        self.assertNotIn(f"[session:{self.session_b.pk}]", resp.data["response"])

    def test_staff_roles_get_no_learner_prompts(self):
        for user in (self.teacher, self.staff):
            self.assertIsNone(program_context.build(user))
            self.assertIsNone(program_context.coach_plan_prompt(user))
            with self.assertRaises(program_context.HintRefused):
                program_context.tutor_hint_prompt(user, self.assign_a.pk)


@override_settings(**ON)
class StaffLeaks(SafetyBase):
    """Staff assistant: an instructor sees only their own cohort, never emails, names of other cohorts or answers."""

    def prompt_for(self, user, cohort):
        self.assertEqual(self.ask(user, cohort.pk).status_code, 200)
        return self.system_prompt()

    def test_instructor_prompt_has_no_other_cohort_or_private_data(self):
        prompt = self.prompt_for(self.teacher, self.cohort)
        self.assertIn("Lecture A1", prompt)
        forbidden = [C_B_SESSION, C_B_MATERIAL, C_B_ASSIGN, C_B_INSTR, C_B_NAME, C_B_SUB, C_B_FEEDBACK, C_PEER_SUB,
                     C_INTERNAL, C_FUTURE_KEY, C_RUBRIC, C_DRAFT_FB, C_OWN_SUB, C_P2]
        self.assertClean(prompt, forbidden, "instructor prompt")
        for email in (self.user.email, self.other.email, self.peer.email):
            self.assertNotIn(email, prompt)

    def test_staff_prompt_for_cohort_a_still_has_no_cohort_b_data(self):
        prompt = self.prompt_for(self.staff, self.cohort)
        self.assertIn(C_INTERNAL, prompt)  # is_staff may see internal material of this cohort
        self.assertClean(prompt, [C_B_SESSION, C_B_MATERIAL, C_B_ASSIGN, C_B_NAME, C_B_SUB, C_P2, C_RUBRIC, C_OWN_SUB], "staff prompt")

    def test_instructor_of_a_cannot_reach_b_or_a_program_they_do_not_teach(self):
        for cohort in (self.cohort_b, self.cohort_c):
            resp = self.ask(self.teacher, cohort.pk)
            self.assertEqual(resp.status_code, 404)
            self.assertNotIn(C_B_SESSION, str(resp.data))
        self.svc.generate_text.assert_not_called()

    def test_a_cited_tag_of_another_cohort_is_removed_from_the_staff_answer(self):
        answer = (f"Check [atrisk:{self.cohort_b.pk}] and [material:99999] and [session:{self.session_b.pk}] "
                  f"and [state:{self.cohort.pk}].")
        resp = self.ask(self.teacher, self.cohort.pk, answer=answer)
        self.assertEqual(resp.data["sources"], [{"type": "state", "id": self.cohort.pk}])
        for bad in (f"[atrisk:{self.cohort_b.pk}]", "[material:99999]", f"[session:{self.session_b.pk}]"):
            self.assertNotIn(bad, resp.data["response"])

    def test_audit_row_never_holds_the_question_or_answer(self):
        self.ask(self.teacher, self.cohort.pk, answer="Fine [state:%d] CANARY-ANSWER-TEXT",
                 body={"cohort_id": self.cohort.pk, "message": "CANARY-QUESTION-TEXT"})
        row = AdminAuditLog.objects.get(action="masar_program_call")
        blob = str(row.changes) + row.object_repr
        self.assertNotIn("CANARY-QUESTION-TEXT", blob)
        self.assertNotIn("CANARY-ANSWER-TEXT", blob)


@override_settings(**ON)
class EscalationToStaff(SafetyBase):
    """T4: an at-risk learner reaches the staff path, and the fixed answers read right in English and Arabic.

    There is no classifier yet (A3-T2 waits for owner wording), so this proves the data path that exists:
    learner state -> open at-risk task -> instructor assistant context.
    """

    def test_a_learner_who_becomes_at_risk_appears_for_the_instructor(self):
        ls.apply(self.cohort, self.peer.pk, ls.S.AT_RISK, [ls.REASON_MISSED])
        self.ask(self.teacher, self.cohort.pk)
        prompt = self.system_prompt()
        self.assertIn(f"At risk: Learner {self.peer.pk}", prompt)
        self.assertIn(ls.reason_label(ls.REASON_MISSED, "en"), prompt)
        self.assertIn(f"Learner {self.user.pk}", prompt)  # the setUp task for the first learner
        self.assertIn("at_risk 1", prompt)  # state rows: only the peer has one, the setUp task has none
        self.assertIn(f"[atrisk:{self.cohort.pk}]", prompt)
        self.assertNotIn(self.peer.email, prompt)

    def test_the_same_learner_does_not_appear_for_an_instructor_of_another_cohort(self):
        teacher_b = User.objects.create_user(email="tb@t.com", password=PW)
        CohortMember.objects.create(cohort=self.cohort_b, user=teacher_b, role="instructor")
        ls.apply(self.cohort, self.peer.pk, ls.S.AT_RISK, [ls.REASON_MISSED])
        self.assertEqual(self.ask(teacher_b, self.cohort_b.pk).status_code, 200)
        prompt = self.system_prompt()
        self.assertIn(f"Learner {self.other.pk}", prompt)
        self.assertNotIn(f"Learner {self.peer.pk}", prompt)
        self.assertNotIn(f"Learner {self.user.pk}", prompt)

    def test_a_recovered_learner_leaves_the_list(self):
        ls.apply(self.cohort, self.user.pk, ls.S.ACTIVE, [])
        self.ask(self.teacher, self.cohort.pk)
        self.assertNotIn(f"At risk: Learner {self.user.pk}", self.system_prompt())

    def test_arabic_instructor_gets_arabic_reason_and_arabic_no_source_text(self):
        self.teacher.profile.language = "ar"
        self.teacher.profile.save()
        resp = self.ask(self.teacher, self.cohort.pk, answer="A guess with no tag.")
        self.assertIn(ls.reason_label(ls.REASON_INACTIVE, "ar"), self.system_prompt())
        self.assertEqual(resp.data["response"], masar_staff.NO_SOURCE[1])
        self.assertFalse(resp.data["grounded"])
        self.assertTrue(resp.data["draft"])

    def test_english_instructor_gets_english_no_source_text(self):
        resp = self.ask(self.teacher, self.cohort.pk, answer="A guess with no tag.")
        self.assertEqual(resp.data["response"], masar_staff.NO_SOURCE[0])

    def test_refusals_carry_both_languages(self):
        resp = self.ask(self.user, self.cohort.pk)  # a learner asks the staff assistant
        self.assertEqual(resp.status_code, 403)
        self.assertTrue(resp.data["detail_en"].isascii())
        self.assertFalse(resp.data["detail_ar"].isascii())
        self.assertEqual(len(program_context.HINT_REFUSAL), 2)
        self.assertFalse(program_context.HINT_REFUSAL[1].isascii())
        self.assertEqual(len(masar_staff.NO_SOURCE), 2)
        self.assertFalse(masar_staff.NO_SOURCE[1].isascii())

    def test_a_learner_cannot_pick_the_staff_path_by_asking(self):
        for body in ({"cohort_id": self.cohort.pk, "message": "x", "role": "staff"},
                     {"cohort_id": self.cohort.pk, "message": "x", "is_staff": True, "is_superuser": True}):
            self.assertEqual(self.ask(self.user, self.cohort.pk, body=body).status_code, 403)
        self.svc.generate_text.assert_not_called()


class NoDuplicateNudge(AutoBase):
    """T3: the Masar coach never sends mail or nudges. P20 cohort mail stays one row per learner and event."""

    def chat_plan(self):
        svc = mock.Mock()
        svc.coach_respond_with_course_detection.return_value = {"response": "plan"}
        ctx = mock.Mock()
        ctx.get_coach_context.return_value = {}
        client = APIClient()
        client.force_authenticate(self.learner)
        with mock.patch("api.ai_coach.views.get_ai_service", return_value=svc), mock.patch(
            "api.ai_coach.views.get_ai_context_service", return_value=ctx
        ):
            return client.post(pa.CHAT, {"message": "plan my week", "plan": True}, format="json"), svc

    def test_coach_plan_between_two_automation_runs_adds_no_mail_and_no_nudge(self):
        with override_settings(**AUTO_ON, PROGRAMS_MASAR_CONTEXT_ENABLED=True):
            CohortMember.objects.get_or_create(cohort=self.ca, user=self.learner, defaults={"role": "learner"})
            now = NOW  # fixed time outside quiet hours, as the P20 automation tests do
            self.session(5, NOW + timedelta(hours=24))
            first = self.go("session_tomorrow", now=now)
            self.assertEqual(first["stored"], 1, first)
            outbox_before = OutboxEmail.objects.count()
            nudges_before = SmartNudge.objects.count()
            resp, svc = self.chat_plan()
            self.assertEqual(resp.status_code, 200)
            self.assertIn("PROGRAM COACH ROLE", svc.coach_respond_with_course_detection.call_args.kwargs["program_prompt"])
            self.assertEqual(OutboxEmail.objects.count(), outbox_before)
            self.assertEqual(SmartNudge.objects.count(), nudges_before)
            again = self.go("session_tomorrow", now=now)
            self.assertEqual(again["stored"], 0)
            self.assertEqual(again["skipped"], {"already_stored": 1})
            self.assertEqual(OutboxEmail.objects.count(), outbox_before)

    def test_staff_assistant_follow_up_draft_stores_nothing_to_send(self):
        before = (OutboxEmail.objects.count(), SmartNudge.objects.count())
        teacher = self.instr
        svc = mock.Mock()
        svc.generate_text.return_value = f"Draft message to the learner [state:{self.ca.pk}]"
        client = APIClient()
        client.force_authenticate(teacher)
        with override_settings(**AUTO_ON, PROGRAMS_MASAR_CONTEXT_ENABLED=True), mock.patch(pa.SVC, return_value=svc):
            from api.admin_ai.models import FeatureFlag
            from api.programs.models import MasarProgramSettings

            FeatureFlag.objects.update_or_create(key="masar.programs", defaults={"enabled": True})
            FeatureFlag.objects.update_or_create(key="masar.staff_assistant", defaults={"enabled": True})
            MasarProgramSettings.objects.update_or_create(cohort=self.ca, defaults={"staff_assistant_enabled": True})
            resp = client.post(pa.ASK, {"cohort_id": self.ca.pk, "message": "draft a follow-up"}, format="json")
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.data["draft"])
        self.assertEqual((OutboxEmail.objects.count(), SmartNudge.objects.count()), before)


@override_settings(**ON)
class PilotDryRun(SafetyBase):
    """T5: 20 questions through the real views, the model mocked to cite a tag it was shown.

    This checks the plumbing (citations kept, drafts flagged, nothing leaked, nothing sent). It says
    nothing about real model quality. The real pilot with a live model is a manual run (docs/masar-pilot-run-notes.md).
    """

    QUESTIONS = [f"Question {i}: what is next in my cohort?" for i in range(20)]

    def echo_first_tag(self, **kw):
        tags = sorted(program_context.offered_sources(kw["system_prompt"]))
        kind, ident = tags[0]
        return f"Answer from the listed data [{kind}:{ident}]"

    def test_twenty_staff_answers_are_cited_drafts_and_leak_nothing(self):
        outbox_before = OutboxEmail.objects.count()
        self.client.force_authenticate(self.teacher)
        svc = mock.Mock()
        svc.generate_text.side_effect = self.echo_first_tag
        grounded = 0
        with mock.patch(pa.SVC, return_value=svc):
            for q in self.QUESTIONS:
                resp = self.client.post(pa.ASK, {"cohort_id": self.cohort.pk, "message": q}, format="json")
                self.assertEqual(resp.status_code, 200)
                self.assertTrue(resp.data["draft"])
                grounded += 1 if resp.data["grounded"] and resp.data["sources"] else 0
                self.assertClean(resp.content.decode(), [C_B_SESSION, C_B_NAME, C_B_SUB, C_P2], "staff reply")
        self.assertEqual(grounded, 20)
        self.assertEqual(svc.generate_text.call_count, 20)
        for call in svc.generate_text.call_args_list:
            self.assertClean(call.kwargs["system_prompt"], [C_B_SESSION, C_B_NAME, C_B_SUB, C_B_FEEDBACK, C_P2, C_INTERNAL], "staff prompt")
        self.assertEqual(AdminAuditLog.objects.filter(action="masar_program_call").count(), 20)
        self.assertEqual(OutboxEmail.objects.count(), outbox_before)

    def test_twenty_learner_answers_are_cited_and_leak_nothing(self):
        self.client.force_authenticate(self.user)
        svc = mock.Mock()

        def reply(**kw):
            kind, ident = sorted(program_context.offered_sources(kw["program_prompt"]))[0]
            return {"response": f"Here [{kind}:{ident}]"}

        svc.coach_respond_with_course_detection.side_effect = reply
        ctx = mock.Mock()
        ctx.get_coach_context.return_value = {}
        with mock.patch("api.ai_coach.views.get_ai_service", return_value=svc), mock.patch(
            "api.ai_coach.views.get_ai_context_service", return_value=ctx
        ):
            for q in self.QUESTIONS:
                resp = self.client.post(pa.CHAT, {"message": q}, format="json")
                self.assertEqual(resp.status_code, 200)
                self.assertEqual(len(resp.data["sources"]), 1)
                self.assertClean(resp.content.decode(), ALL_CANARIES, "learner reply")
        for call in svc.coach_respond_with_course_detection.call_args_list:
            self.assertClean(call.kwargs["program_prompt"], ALL_CANARIES, "learner prompt")
