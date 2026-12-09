"""P22-A4: per-cohort Masar settings. Staff API, enforcement in the coach paths, flag off = identical."""
from unittest import mock

from django.test import override_settings
from rest_framework.test import APIClient

from api.admin_ai.models import FeatureFlag
from api.ai_coach.models import CoachSession, TutorSession
from api.core.models import AdminAuditLog
from api.programs import masar_settings
from api.programs.models import Cohort, CohortMember, MasarDailyUsage, MasarProgramSettings
from api.programs.tests import Base, User

PW = "Str0ng-Test-Pass!42"
ON = dict(PROGRAMS_ENABLED=True, PROGRAMS_COHORTS_ENABLED=True)
API = "/api/v1/programs/admin/masar-settings/"


def flag(on=True, kill=False):
    FeatureFlag.objects.update_or_create(key="masar.programs", defaults={"enabled": on, "kill_switch": kill})


class MasarBase(Base):
    def setUp(self):
        super().setUp()
        self.staff = User.objects.create_user(email="staff@t.com", password=PW, is_staff=True)
        self.cohort = Cohort.objects.create(program=self.program, name="A", status="running")
        self.member = CohortMember.objects.create(cohort=self.cohort, user=self.user, role="learner")
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def set(self, cohort=None, **fields):
        return MasarProgramSettings.objects.update_or_create(cohort=cohort or self.cohort, defaults=fields)[0]

    def chat(self, answer="a real answer"):
        svc = mock.Mock()
        svc.coach_respond_with_course_detection.return_value = {"response": answer}
        ctx = mock.Mock()
        ctx.get_coach_context.return_value = {}
        with mock.patch("api.ai_coach.views.get_ai_service", return_value=svc), mock.patch(
            "api.ai_coach.views.get_ai_context_service", return_value=ctx
        ):
            return self.client.post("/api/v1/ai-coach/chat/", {"message": "hi"}, format="json")

    def tutor_help(self):
        svc = mock.Mock()
        svc.tutor_respond.return_value = "help"
        with mock.patch("api.ai_coach.views.get_ai_service", return_value=svc):
            return self.client.post("/api/v1/ai-coach/help/", {"question": "why"}, format="json")

    def coach_message(self):
        session = CoachSession.objects.create(user=self.user)
        with mock.patch("api.ai_coach.views.CoachSessionViewSet._get_ai_response", return_value="ok"):
            return self.client.post(f"/api/v1/ai-coach/sessions/{session.pk}/message/", {"message": "hi"}, format="json")


@override_settings(**ON)
class FlagOffIdentical(MasarBase):
    def test_settings_do_nothing_while_module_flag_is_off(self):
        self.set(masar_enabled=False, daily_message_cap=1, proactive_nudges=False)
        self.assertEqual(masar_settings.applicable(self.user), [])
        self.assertEqual(self.chat().status_code, 200)
        self.assertEqual(self.chat().status_code, 200)
        self.assertEqual(self.tutor_help().status_code, 200)
        self.assertEqual(MasarDailyUsage.objects.count(), 0)
        self.assertEqual(self.client.get("/api/v1/ai-coach/nudges/active/").json()["count"], 0)

    def test_kill_switch_turns_enforcement_off(self):
        self.set(masar_enabled=False)
        flag(on=True)
        self.assertEqual(self.chat().status_code, 403)
        flag(on=True, kill=True)
        self.assertEqual(self.chat().status_code, 200)

    @override_settings(PROGRAMS_COHORTS_ENABLED=False)
    def test_cohorts_flag_off_means_no_enforcement(self):
        self.set(masar_enabled=False)
        flag()
        self.assertEqual(self.chat().status_code, 200)

    def test_flag_on_without_a_settings_row_is_unchanged(self):
        flag()
        self.assertEqual(self.chat().status_code, 200)
        self.assertEqual(self.tutor_help().status_code, 200)


@override_settings(**ON)
class Enforcement(MasarBase):
    def setUp(self):
        super().setUp()
        flag()

    def test_masar_off_blocks_every_role(self):
        self.set(masar_enabled=False)
        for resp in (self.chat(), self.tutor_help(), self.coach_message()):
            self.assertEqual(resp.status_code, 403)
            self.assertEqual(resp.json()["code"], "masar_disabled")

    def test_each_role_can_be_turned_off_alone(self):
        self.set(guide_enabled=False)
        r = self.chat()
        self.assertEqual((r.status_code, r.json()["code"]), (403, "masar_role_disabled"))
        self.assertEqual(self.tutor_help().status_code, 200)
        self.assertEqual(self.coach_message().status_code, 200)
        self.set(guide_enabled=True, tutor_enabled=False)
        self.assertEqual(self.tutor_help().status_code, 403)
        self.set(tutor_enabled=True, coach_enabled=False)
        self.assertEqual(self.coach_message().status_code, 403)

    def test_daily_cap_counts_once_and_refuses_with_429(self):
        self.set(daily_message_cap=2)
        self.assertEqual(self.chat().status_code, 200)
        self.assertEqual(self.tutor_help().status_code, 200)
        r = self.chat()
        self.assertEqual((r.status_code, r.json()["code"]), (429, "masar_daily_cap"))
        self.assertEqual(MasarDailyUsage.objects.get().used, 2)

    def test_message_without_answer_is_given_back(self):
        from services.ai_service import COACH_FALLBACK_TEXT

        self.set(daily_message_cap=1)
        self.assertEqual(self.chat(COACH_FALLBACK_TEXT).status_code, 503)
        self.assertEqual(MasarDailyUsage.objects.get().used, 0)
        self.assertEqual(self.chat().status_code, 200)

    def test_refusals_carry_code_english_and_arabic(self):
        self.set(masar_enabled=False)
        b = self.chat().json()
        self.assertEqual((b["code"], b["detail"], b["detail_en"]), ("masar_disabled", b["detail_en"], "Masar is turned off for your program."))
        self.assertIn("مسار", b["detail_ar"])
        self.set(masar_enabled=True, tutor_enabled=False)
        b = self.tutor_help().json()
        self.assertEqual(b["code"], "masar_role_disabled")
        self.assertTrue(b["detail_en"].startswith("This Masar role"))
        self.assertIn("الدور", b["detail_ar"])
        self.set(tutor_enabled=True, daily_message_cap=1)
        self.assertEqual(self.chat().status_code, 200)
        b = self.chat().json()
        self.assertEqual(b["code"], "masar_daily_cap")
        self.assertIn("حد", b["detail_ar"])
        self.assertIn("limit", b["detail_en"])

    def test_tutor_paths_give_the_unit_back_when_the_ai_call_raises(self):
        from api.courses.models import Course

        self.set(daily_message_cap=1)
        svc = mock.Mock()
        svc.tutor_respond.side_effect = RuntimeError("boom")
        with mock.patch("api.ai_coach.views.get_ai_service", return_value=svc):
            self.assertRaises(RuntimeError, self.client.post, "/api/v1/ai-coach/help/", {"question": "why"}, format="json")
        self.assertEqual(MasarDailyUsage.objects.get().used, 0)
        session = TutorSession.objects.create(user=self.user, course=Course.objects.first())
        with mock.patch("api.ai_coach.views.get_ai_service", return_value=svc):
            self.assertRaises(
                RuntimeError, self.client.post, f"/api/v1/ai-coach/tutor/{session.pk}/message/", {"message": "hi"}, format="json"
            )
        self.assertEqual(MasarDailyUsage.objects.get().used, 0)
        coach = CoachSession.objects.create(user=self.user)
        with mock.patch("api.ai_coach.views.CoachSessionViewSet._get_ai_response", side_effect=RuntimeError("boom")):
            self.assertRaises(
                RuntimeError, self.client.post, f"/api/v1/ai-coach/sessions/{coach.pk}/message/", {"message": "hi"}, format="json"
            )
        self.assertEqual(MasarDailyUsage.objects.get().used, 0)
        self.assertEqual(self.tutor_help().status_code, 200)  # the unit is free again

    def _card(self):
        from api.courses.models import Card, Course, CourseCategory, Domain

        domain = Domain.objects.create(name="Tech", slug="tech", icon="x")
        cat = CourseCategory.objects.create(name="Prog", slug="prog", domain=domain)
        course = Course.objects.create(
            title="C", slug="c", description="d", category=cat, difficulty="beginner",
            duration_hours=1, instructor=self.staff, status="published",
        )
        return Card.objects.create(course=course, card_id="k1", card_type="knowledge", title="Card", content="x", order=1)

    def _ws(self, card, what, body, answer="a real answer", boom=False):
        svc = mock.Mock()
        if boom:
            svc._call_api.side_effect = RuntimeError("down")
        else:
            svc._call_api.return_value = answer
        with mock.patch("api.ai_workspace.views.get_ai_service", return_value=svc):
            return self.client.post(f"/api/v1/workspace/{card.id}/{what}/", body, format="json")

    def test_workspace_chat_cap_and_refund(self):
        card = self._card()
        self.set(daily_message_cap=1)
        r = self._ws(card, "chat", {"message": "hi"}, boom=True)  # AI error: 503 and the unit comes back
        self.assertEqual(r.status_code, 503)
        self.assertEqual(MasarDailyUsage.objects.get().used, 0)
        r = self._ws(card, "chat", {"message": "hi"}, answer="   ")  # empty answer: given back too
        self.assertEqual(r.status_code, 503)
        self.assertEqual(MasarDailyUsage.objects.get().used, 0)
        self.assertEqual(self._ws(card, "chat", {"message": "hi"}).status_code, 200)
        self.assertEqual(MasarDailyUsage.objects.get().used, 1)
        r = self._ws(card, "chat", {"message": "hi"})
        self.assertEqual((r.status_code, r.json()["code"]), (429, "masar_daily_cap"))
        self.assertIn("حد", r.json()["detail_ar"])

    def test_workspace_chat_ai_error_is_200_fallback_while_flag_off(self):
        card = self._card()
        self.set(daily_message_cap=1)
        flag(on=False)
        r = self._ws(card, "chat", {"message": "hi"}, boom=True)  # same as main: 200 with fallback text
        self.assertEqual(r.status_code, 200)
        self.assertIn("having trouble connecting", r.json()["response"])
        self.assertEqual(MasarDailyUsage.objects.count(), 0)

    def test_workspace_hint_is_checked_but_not_counted(self):
        card = self._card()
        self.set(daily_message_cap=1)
        self.assertEqual(self._ws(card, "hint", {}).status_code, 200)
        self.assertEqual(MasarDailyUsage.objects.count(), 0)  # hints do not use the message cap
        self.assertEqual(self._ws(card, "chat", {"message": "hi"}).status_code, 200)  # the one message is still free
        self.set(tutor_enabled=False)
        r = self._ws(card, "hint", {})
        self.assertEqual((r.status_code, r.json()["code"]), (403, "masar_role_disabled"))
        self.set(masar_enabled=False)
        r = self._ws(card, "hint", {})
        self.assertEqual((r.status_code, r.json()["code"]), (403, "masar_disabled"))
        self.assertIn("مسار", r.json()["detail_ar"])

    def test_request_cannot_change_the_rules(self):
        self.set(masar_enabled=False, daily_message_cap=1)
        for body in ({"message": "hi", "cohort_id": 999, "role": "tutor", "masar_enabled": True,
                      "context": {"cohort_id": 999, "daily_message_cap": 0}},):
            with mock.patch("api.ai_coach.views.get_ai_service"):
                r = self.client.post("/api/v1/ai-coach/chat/?masar_enabled=1&cohort_id=999", body, format="json",
                                     HTTP_X_COHORT_ID="999")
            self.assertEqual(r.status_code, 403)

    def test_staff_instructor_and_other_cohort_members_are_not_limited(self):
        self.set(masar_enabled=False)
        CohortMember.objects.filter(pk=self.member.pk).update(role="instructor")
        self.assertEqual(self.chat().status_code, 200)

    def test_archived_or_draft_cohort_is_ignored(self):
        self.set(masar_enabled=False)
        Cohort.objects.filter(pk=self.cohort.pk).update(status="archived")
        self.assertEqual(self.chat().status_code, 200)

    def test_two_cohorts_any_allowing_cohort_lets_the_call_through(self):
        self.set(masar_enabled=False)
        other = Cohort.objects.create(program=self.program, name="B", status="running")
        CohortMember.objects.create(cohort=other, user=self.user, role="learner")
        self.set(cohort=other, daily_message_cap=1)
        self.assertEqual(self.chat().status_code, 200)
        self.assertEqual(self.chat().status_code, 429)

    def test_nudges_off(self):
        self.set(proactive_nudges=False)
        r = self.client.post("/api/v1/ai-coach/nudges/generate/", {}, format="json")
        body = r.json()
        self.assertEqual((body["nudges"], body["generated"], body["code"]), ([], False, "masar_nudges_off"))
        self.assertEqual(body["message_en"], "Nudges are off for your program")
        self.assertIn("متوقفة", body["message_ar"])
        self.assertEqual(self.client.get("/api/v1/ai-coach/nudges/active/").json(), {"count": 0, "nudges": []})

    def test_hint_level_is_capped_by_the_server(self):
        self.assertEqual(masar_settings.max_hint_level(self.user, 3), 3)
        self.set(tutor_max_hint_level=1)
        self.assertEqual(masar_settings.max_hint_level(self.user, 3), 1)
        self.assertEqual(masar_settings.max_hint_level(self.user, 1), 1)

    def test_tutor_session_message_is_enforced(self):
        from api.courses.models import Course

        self.set(tutor_enabled=False)
        session = TutorSession.objects.create(user=self.user, course=Course.objects.first())
        r = self.client.post(f"/api/v1/ai-coach/tutor/{session.pk}/message/", {"message": "hi"}, format="json")
        self.assertEqual(r.status_code, 403)

    def test_staff_assistant_needs_both_flags_and_cohort_setting(self):
        self.set(staff_assistant_enabled=True)
        self.assertFalse(masar_settings.staff_assistant_allowed(self.staff, self.cohort))
        FeatureFlag.objects.update_or_create(key="masar.staff_assistant", defaults={"enabled": True})
        self.assertTrue(masar_settings.staff_assistant_allowed(self.staff, self.cohort))
        self.set(staff_assistant_enabled=False)
        self.assertFalse(masar_settings.staff_assistant_allowed(self.staff, self.cohort))


@override_settings(**ON)
class StaffApi(MasarBase):
    def setUp(self):
        super().setUp()
        self.admin = APIClient()
        self.admin.force_authenticate(self.staff)
        self.url = f"{API}{self.cohort.pk}/"

    def test_permissions_order(self):
        self.assertEqual(APIClient().get(API).status_code, 401)
        self.assertEqual(self.client.get(API).status_code, 403)
        self.assertEqual(self.client.patch(self.url, {"masar_enabled": False}, format="json").status_code, 403)
        with override_settings(PROGRAMS_COHORTS_ENABLED=False):
            self.assertEqual(self.admin.get(API).status_code, 404)

    def test_defaults_equal_todays_behaviour(self):
        body = self.admin.get(self.url).json()
        self.assertFalse(body["configured"])
        self.assertEqual(
            {k: body[k] for k in ("masar_enabled", "guide_enabled", "tutor_enabled", "coach_enabled",
                                  "proactive_nudges", "tutor_max_hint_level", "daily_message_cap",
                                  "staff_assistant_enabled")},
            dict(masar_enabled=True, guide_enabled=True, tutor_enabled=True, coach_enabled=True,
                 proactive_nudges=True, tutor_max_hint_level=3, daily_message_cap=None,
                 staff_assistant_enabled=False),
        )
        listing = self.admin.get(f"{API}?program={self.program.pk}").json()
        self.assertEqual([r["cohort_id"] for r in listing["results"]], [self.cohort.pk])
        self.assertEqual(self.admin.get(f"{API}?program=x").status_code, 400)

    def test_patch_saves_and_audits_in_one_step(self):
        r = self.admin.patch(self.url, {"daily_message_cap": 20, "tutor_max_hint_level": 2}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        row = MasarProgramSettings.objects.get(cohort=self.cohort)
        self.assertEqual((row.daily_message_cap, row.tutor_max_hint_level, row.updated_by_id), (20, 2, self.staff.pk))
        log = AdminAuditLog.objects.get(action="masar_settings_changed")
        self.assertEqual(log.changes["after"], {"daily_message_cap": 20, "tutor_max_hint_level": 2})
        self.assertEqual(self.admin.patch(self.url, {"daily_message_cap": None}, format="json").status_code, 200)
        self.assertIsNone(MasarProgramSettings.objects.get().daily_message_cap)

    def test_bad_input_is_refused_not_coerced(self):
        for body in ({}, {"masar_enabled": "yes"}, {"tutor_max_hint_level": 4}, {"tutor_max_hint_level": True},
                     {"daily_message_cap": 0}, {"daily_message_cap": 1001}, {"daily_message_cap": "5"},
                     {"cohort": 2}, {"updated_by": 1}):
            r = self.admin.patch(self.url, body, format="json")
            self.assertEqual(r.status_code, 400, body)
        self.assertFalse(MasarProgramSettings.objects.exists())
        self.assertFalse(AdminAuditLog.objects.filter(action="masar_settings_changed").exists())

    def test_unknown_cohort_is_404(self):
        self.assertEqual(self.admin.get(f"{API}9999/").status_code, 404)
        self.assertEqual(self.admin.patch(f"{API}9999/", {"masar_enabled": False}, format="json").status_code, 404)
