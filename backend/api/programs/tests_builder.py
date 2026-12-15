"""B1a: program builder brief and outline. The AI gateway is mocked: no real call, no spend."""
import json
from unittest import mock

from django.test import override_settings
from rest_framework.test import APIClient

from api.programs.models import BuilderJob, BuilderOutline, Program
from api.programs.tests import Base, User
from services import ai_budget, ai_switches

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
        self.staff = User.objects.create_user(email="bstaff@t.com", password=PW, is_staff=True)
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
        patcher, _ = fake_ai(GOOD)
        with patcher:
            self.assertEqual(self.client.post(f"{API}{job['id']}/outline/").json()["number"], 2)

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

    def test_outline_is_cut_to_session_count(self):
        job = self.job()
        many = json.dumps({"sessions": [{"title_en": f"S{n}"} for n in range(6)]})
        patcher, _ = fake_ai(many)
        with patcher:
            r = self.client.post(f"{API}{job['id']}/outline/")
        self.assertEqual(len(r.json()["sessions"]), BRIEF["session_count"])
