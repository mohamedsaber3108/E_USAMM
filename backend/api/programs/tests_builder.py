"""B1a: program builder brief and outline. The AI gateway is mocked: no real call, no spend."""
import json
from datetime import timedelta
from unittest import mock

from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from api.access.models import Grant, Role, RolePermission, UserRole
from api.core.models import AdminAuditLog
from api.programs import builder
from api.programs.models import BuilderJob, BuilderOutline, Program
from api.programs.tests import Base, User
from services import ai_budget, ai_switches
from services.ai_service import AIService

PW = "Str0ng-Test-Pass!42"
ON = dict(PROGRAMS_ENABLED=True, PROGRAM_BUILDER_ENABLED=True)
API = "/api/v1/programs/admin/program-builder/jobs/"
BRIEF = {"title": "Data basics", "audience": "analysts", "goal": "read charts", "level": "beginner", "session_count": 2}
GOOD = json.dumps({"sessions": [
    {"title_en": "Intro", "title_ar": "مقدمة", "objectives": ["know terms"]},
    {"title_en": "Charts", "title_ar": "رسوم", "objectives": []},
]})


def fake_ai(reply):
    service = mock.Mock()
    service._call_api.return_value = reply
    return mock.patch("api.programs.builder.get_ai_service", return_value=service), service


@override_settings(**ON)
class BuilderBase(Base):
    def setUp(self):
        super().setUp()
        self.staff = User.objects.create_user(email="bstaff@t.com", password=PW, is_staff=True, is_superuser=True)
        self.client = APIClient()
        self.client.force_authenticate(self.staff)

    def job(self):
        r = self.client.post(API, BRIEF, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        return r.json()


class AccessTests(BuilderBase):
    def test_anonymous_401_nonstaff_403(self):
        self.assertEqual(APIClient().get(API).status_code, 401)
        self.assertEqual(APIClient().post(f"{API}1/outline/").status_code, 401)
        c = APIClient()
        c.force_authenticate(self.user)
        self.assertEqual(c.get(API).status_code, 403)
        self.assertEqual(c.post(f"{API}1/outline/").status_code, 403)

    def test_flag_off_is_404_for_staff_only(self):
        job = self.job()
        with override_settings(PROGRAM_BUILDER_ENABLED=False):
            self.assertEqual(self.client.get(API).status_code, 404)
            self.assertEqual(self.client.post(API, BRIEF, format="json").status_code, 404)
            self.assertEqual(self.client.get(f"{API}{job['id']}/").status_code, 404)
            patcher, service = fake_ai(GOOD)
            with patcher:
                self.assertEqual(self.client.post(f"{API}{job['id']}/outline/").status_code, 404)
            service._call_api.assert_not_called()
            self.assertEqual(APIClient().get(API).status_code, 401)
            c = APIClient()
            c.force_authenticate(self.user)
            self.assertEqual(c.get(API).status_code, 403)

    def test_flag_default_is_off(self):
        with override_settings(PROGRAM_BUILDER_ENABLED=None, PROGRAMS_ENABLED=True):
            self.assertEqual(self.client.get(API).status_code, 404)


class PermissionCodeTests(BuilderBase):  # fix 3
    def test_plain_staff_is_403_granted_staff_passes(self):
        plain = User.objects.create_user(email="plain@t.com", password=PW, is_staff=True)
        c = APIClient()
        c.force_authenticate(plain)
        self.assertEqual(c.get(API).status_code, 403)
        self.assertEqual(c.post(API, BRIEF, format="json").status_code, 403)
        self.assertEqual(c.post(f"{API}1/outline/").status_code, 403)
        Grant.objects.create(user=plain, code="programs.builder.run")
        self.assertEqual(c.get(API).status_code, 200)

    def test_role_gives_the_code(self):
        plain = User.objects.create_user(email="roled@t.com", password=PW, is_staff=True)
        role = Role.objects.create(code="builder-role", name="Builder")
        RolePermission.objects.create(role=role, code="programs.builder.run")
        UserRole.objects.create(user=plain, role=role)
        c = APIClient()
        c.force_authenticate(plain)
        self.assertEqual(c.get(API).status_code, 200)


class BriefTests(BuilderBase):
    def test_create_and_read(self):
        job = self.job()
        self.assertEqual(job["status"], "draft")
        r = self.client.get(f"{API}{job['id']}/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["outlines"], [])
        self.assertEqual(self.client.get(API).json()["count"], 1)

    def test_bad_brief_is_400(self):
        for bad in ({}, {**BRIEF, "session_count": 0}, {**BRIEF, "session_count": True},
                    {**BRIEF, "level": "x"}, {**BRIEF, "title": " "}, {**BRIEF, "goal": "a" * 3000}):
            r = self.client.post(API, bad, format="json")
            self.assertEqual(r.status_code, 400, bad)
            self.assertTrue(r.json()["detail_ar"])
        self.assertEqual(BuilderJob.objects.count(), 0)

    def test_missing_job_is_404(self):
        self.assertEqual(self.client.post(f"{API}999/outline/").status_code, 404)


class OutlineTests(BuilderBase):
    def test_outline_is_a_draft_and_creates_nothing_else(self):
        job = self.job()
        before = Program.objects.count()
        patcher, service = fake_ai(GOOD)
        with patcher:
            r = self.client.post(f"{API}{job['id']}/outline/")
        self.assertEqual(r.status_code, 201, r.content)
        body = r.json()
        self.assertEqual(body["status"], "draft")
        self.assertEqual(body["number"], 1)
        self.assertEqual([s["title_en"] for s in body["sessions"]], ["Intro", "Charts"])
        self.assertEqual(service._call_api.call_count, 1)
        self.assertEqual(Program.objects.count(), before)
        self.assertEqual(BuilderOutline.objects.get().status, "draft")

    def test_budget_refusal_saves_nothing(self):
        job = self.job()
        patcher, _ = fake_ai(ai_budget.BUDGET_REACHED_TEXT)
        with patcher:
            r = self.client.post(f"{API}{job['id']}/outline/")
        self.assertEqual(r.status_code, 429)
        self.assertEqual(r.json()["code"], "ai_budget_reached")
        self.assertTrue(r.json()["detail_ar"])
        self.assertEqual(BuilderOutline.objects.count(), 0)

    def test_switched_off_bad_answer_and_error(self):
        job = self.job()
        for reply, code, status in ((ai_switches.SWITCHED_OFF_TEXT, "ai_switched_off", 503),
                                    ("not json", "ai_invalid", 502),
                                    (json.dumps({"sessions": []}), "ai_invalid", 502)):
            patcher, _ = fake_ai(reply)
            with patcher:
                r = self.client.post(f"{API}{job['id']}/outline/")
            self.assertEqual((r.status_code, r.json()["code"]), (status, code))
        service = mock.Mock()
        service._call_api.side_effect = RuntimeError("boom")
        with mock.patch("api.programs.builder.get_ai_service", return_value=service):
            r = self.client.post(f"{API}{job['id']}/outline/")
        self.assertEqual((r.status_code, r.json()["code"]), (503, "ai_unavailable"))
        self.assertEqual(BuilderOutline.objects.count(), 0)

    def test_second_outline_is_409_and_spends_nothing(self):  # fix 2
        job = self.job()
        patcher, service = fake_ai(GOOD)
        with patcher:
            self.assertEqual(self.client.post(f"{API}{job['id']}/outline/").status_code, 201)
            r = self.client.post(f"{API}{job['id']}/outline/")
        self.assertEqual((r.status_code, r.json()["code"]), (409, "outline_exists"))
        self.assertTrue(r.json()["detail_ar"])
        self.assertEqual(service._call_api.call_count, 1)

    def test_running_outline_is_409_and_stale_one_is_not(self):  # fix 2, 4
        job = self.job()
        row = BuilderOutline.objects.create(job_id=job["id"], number=1, status="generating")
        patcher, service = fake_ai(GOOD)
        with patcher:
            r = self.client.post(f"{API}{job['id']}/outline/")
            self.assertEqual((r.status_code, r.json()["code"]), (409, "outline_running"))
            service._call_api.assert_not_called()
            BuilderOutline.objects.filter(pk=row.pk).update(created_at=timezone.now() - timedelta(hours=1))
            r = self.client.post(f"{API}{job['id']}/outline/")
        self.assertEqual((r.status_code, r.json()["number"]), (201, 2))

    def test_state_is_reserved_before_the_ai_call_and_released_on_failure(self):  # fix 4
        job = self.job()
        seen = []
        service = mock.Mock()

        def call(**kwargs):
            seen.append(list(BuilderOutline.objects.values_list("status", flat=True)))
            raise RuntimeError("boom")

        service._call_api.side_effect = call
        with mock.patch("api.programs.builder.get_ai_service", return_value=service):
            self.assertEqual(self.client.post(f"{API}{job['id']}/outline/").status_code, 503)
        self.assertEqual(seen, [["generating"]])
        self.assertEqual(BuilderOutline.objects.count(), 0)  # released, so a retry is allowed
        patcher, _ = fake_ai(GOOD)
        with patcher:
            self.assertEqual(self.client.post(f"{API}{job['id']}/outline/").status_code, 201)

    def test_job_row_is_locked_not_an_aggregate(self):  # fix 1
        job = self.job()
        from django.db.models.query import QuerySet
        models_locked = []
        original = QuerySet.select_for_update

        def spy(qs, *a, **k):
            models_locked.append(qs.model)
            return original(qs, *a, **k)

        patcher, _ = fake_ai(GOOD)
        with patcher, mock.patch.object(QuerySet, "select_for_update", spy):
            self.assertEqual(self.client.post(f"{API}{job['id']}/outline/").status_code, 201)  # empty job too
        self.assertEqual(models_locked, [BuilderJob])

    def test_daily_cap_per_job(self):  # fix 5
        job = self.job()
        for n in range(builder.MAX_OUTLINES_PER_DAY):
            BuilderOutline.objects.create(job_id=job["id"], number=n + 1, status="rejected")
        patcher, service = fake_ai(GOOD)
        with patcher:
            r = self.client.post(f"{API}{job['id']}/outline/")
        self.assertEqual((r.status_code, r.json()["code"]), (429, "outline_cap"))
        service._call_api.assert_not_called()
        BuilderOutline.objects.update(created_at=timezone.now() - timedelta(days=2))
        with patcher:
            self.assertEqual(self.client.post(f"{API}{job['id']}/outline/").status_code, 201)

    def test_outline_throttle(self):  # fix 5
        from django.core.cache import cache
        from api.programs.throttles import BuilderOutlineThrottle
        cache.clear()
        job = self.job()
        patcher, service = fake_ai(GOOD)
        with patcher, mock.patch.object(BuilderOutlineThrottle, "THROTTLE_RATES", {"program_builder_outline": "1/min"}):
            self.assertEqual(self.client.post(f"{API}{job['id']}/outline/").status_code, 201)
            self.assertEqual(self.client.post(f"{API}{job['id']}/outline/").status_code, 429)
        self.assertEqual(service._call_api.call_count, 1)
        cache.clear()

    def test_audit_record_is_in_the_same_transaction(self):  # fix 6
        job = self.job()
        patcher, _ = fake_ai(GOOD)
        with patcher:
            self.assertEqual(self.client.post(f"{API}{job['id']}/outline/").status_code, 201)
        self.assertTrue(AdminAuditLog.objects.filter(model_name="BuilderOutline", action="create").exists())
        BuilderOutline.objects.all().delete()
        logs = AdminAuditLog.objects.count()
        patcher, _ = fake_ai(GOOD)
        with patcher, mock.patch("api.programs.builder.record", side_effect=RuntimeError("audit down")):
            with self.assertRaises(RuntimeError):
                self.client.post(f"{API}{job['id']}/outline/")
        self.assertEqual(BuilderOutline.objects.count(), 0)  # no draft without its audit row
        self.assertEqual(AdminAuditLog.objects.count(), logs)

    def test_budget_gate_runs_before_the_model_call(self):  # fix 7
        job = self.job()
        service = AIService.__new__(AIService)
        bedrock = mock.Mock()
        with mock.patch("api.programs.builder.get_ai_service", return_value=service), \
                mock.patch.object(AIService, "bedrock", new_callable=mock.PropertyMock, return_value=bedrock), \
                mock.patch.object(ai_budget, "refusal_text", return_value=ai_budget.BUDGET_REACHED_TEXT):
            r = self.client.post(f"{API}{job['id']}/outline/")
        self.assertEqual((r.status_code, r.json()["code"]), (429, "ai_budget_reached"))
        bedrock.invoke_model.assert_not_called()

    def test_arabic_brief_prompt_and_empty_arabic_title(self):  # fix 8
        job = self.client.post(API, {**BRIEF, "language": "ar"}, format="json").json()
        patcher, service = fake_ai(json.dumps({"sessions": [{"title_en": "Intro", "title_ar": ""}] * 2}))
        with patcher:
            r = self.client.post(f"{API}{job['id']}/outline/")
        self.assertEqual((r.status_code, r.json()["code"]), (502, "ai_invalid"))
        self.assertIn("Arabic", service._call_api.call_args.kwargs["prompt"])
        patcher, _ = fake_ai(GOOD)
        with patcher:
            self.assertEqual(self.client.post(f"{API}{job['id']}/outline/").status_code, 201)

    def test_outline_is_cut_to_session_count(self):
        job = self.job()
        many = json.dumps({"sessions": [{"title_en": f"S{n}"} for n in range(6)]})
        patcher, _ = fake_ai(many)
        with patcher:
            r = self.client.post(f"{API}{job['id']}/outline/")
        self.assertEqual(len(r.json()["sessions"]), BRIEF["session_count"])
