"""B8a: sponsor proposals. The AI gateway is mocked: no real call, no spend."""
import json
from datetime import timedelta
from unittest import mock

from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from api.core.models import AdminAuditLog
from api.programs.models import Sponsor, SponsorProposal
from api.programs.tests import Base, User
from services import ai_budget, ai_switches

ON = dict(PROGRAMS_ENABLED=True, PROGRAMS_COHORTS_ENABLED=True, PROGRAMS_SPONSORS_ENABLED=True)
API = "/api/v1/programs/admin/"
GOOD = json.dumps({"title": "Partnership", "body_en": "Hello", "body_ar": "مرحبا"})


def fake_ai(reply):
    service = mock.Mock()
    service._call_api.return_value = reply
    return mock.patch("api.programs.proposals.get_ai_service", return_value=service), service


@override_settings(**ON)
class ProposalBase(Base):
    def setUp(self):
        super().setUp()
        self.staff = User.objects.create_user(email="pstaff@t.com", password="Str0ng-Test-Pass!42", is_staff=True)
        self.client = APIClient()
        self.client.force_authenticate(self.staff)
        self.sponsor = Sponsor.objects.create(
            name="Acme", contact_name="Pat Secret", contact_email="pat@acme.test", contact_phone="0100000",
            logo_url="https://acme.test/logo.png",
        )
        self.url = f"{API}sponsors/{self.sponsor.pk}/proposals/"
        self.ai_url = f"{self.url}ai-draft/"


class AccessTests(ProposalBase):
    def test_anonymous_401_nonstaff_403(self):
        for method, url in (("get", self.url), ("post", self.ai_url), ("get", f"{API}sponsor-proposals/1/")):
            self.assertEqual(getattr(APIClient(), method)(url).status_code, 401)
            c = APIClient()
            c.force_authenticate(self.user)
            self.assertEqual(getattr(c, method)(url).status_code, 403)

    def test_flag_off_is_404_for_staff_and_no_ai_call(self):
        row = SponsorProposal.objects.create(sponsor=self.sponsor, title="x")
        patcher, service = fake_ai(GOOD)
        with override_settings(PROGRAMS_SPONSORS_ENABLED=False), patcher:
            self.assertEqual(self.client.get(self.url).status_code, 404)
            self.assertEqual(self.client.post(self.url, {"title": "t"}, format="json").status_code, 404)
            self.assertEqual(self.client.post(self.ai_url).status_code, 404)
            self.assertEqual(self.client.get(f"{API}sponsor-proposals/{row.pk}/").status_code, 404)
            self.assertEqual(self.client.patch(f"{API}sponsor-proposals/{row.pk}/", {"title": "n"}, format="json").status_code, 404)
        service._call_api.assert_not_called()
        self.assertEqual(SponsorProposal.objects.count(), 1)

    def test_flag_default_is_off(self):
        with override_settings(PROGRAMS_SPONSORS_ENABLED=None):
            self.assertEqual(self.client.get(self.url).status_code, 404)

    def test_unknown_sponsor_404(self):
        self.assertEqual(self.client.get(f"{API}sponsors/99999/proposals/").status_code, 404)
        self.assertEqual(self.client.post(f"{API}sponsors/99999/proposals/ai-draft/").status_code, 404)


class ManualTests(ProposalBase):
    def test_create_list_edit_approve(self):
        r = self.client.post(self.url, {"title": "Hi", "body_en": "text"}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(r.json()["status"], "draft")
        self.assertFalse(r.json()["ai_generated"])
        pid = r.json()["id"]
        self.assertEqual(len(self.client.get(self.url).json()["results"]), 1)
        r = self.client.patch(f"{API}sponsor-proposals/{pid}/", {"body_en": "more"}, format="json")
        self.assertEqual(r.json()["body_en"], "more")
        r = self.client.patch(f"{API}sponsor-proposals/{pid}/", {"status": "approved"}, format="json")
        self.assertEqual(r.json()["status"], "approved")
        r = self.client.patch(f"{API}sponsor-proposals/{pid}/", {"body_en": "late"}, format="json")
        self.assertEqual(r.status_code, 409)
        self.assertEqual(r.json()["code"], "not_draft")
        self.assertTrue(AdminAuditLog.objects.filter(model_name="SponsorProposal").exists())

    def test_bad_input_is_400(self):
        for bad in ({}, {"title": " "}, {"title": "a" * 201}, {"title": "t", "body_en": 5},
                    {"title": "t", "program": True}, {"title": "t", "program": 99999}):
            r = self.client.post(self.url, bad, format="json")
            self.assertEqual(r.status_code, 400, bad)
            self.assertIn("detail_ar", r.json())
        r = self.client.post(self.url, {"title": "t"}, format="json")
        r = self.client.patch(f"{API}sponsor-proposals/{r.json()['id']}/", {"status": "sent"}, format="json")
        self.assertEqual(r.status_code, 400)


class AiDraftTests(ProposalBase):
    def test_ai_draft_stays_draft_and_uses_budget_wrapper(self):
        patcher, service = fake_ai(GOOD)
        with patcher, mock.patch("api.programs.proposals.ai_budget.for_user", wraps=ai_budget.for_user) as wrapper:
            r = self.client.post(self.ai_url, {"program": self.program.pk}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(r.json()["status"], "draft")
        self.assertTrue(r.json()["ai_generated"])
        wrapper.assert_called_once_with(self.staff.id)
        service._call_api.assert_called_once()

    def test_contact_data_never_reaches_the_ai_or_the_answer(self):
        patcher, service = fake_ai(GOOD)
        with patcher:
            r = self.client.post(self.ai_url, {}, format="json")
        sent = str(service._call_api.call_args.kwargs)
        for secret in ("Pat Secret", "pat@acme.test", "0100000"):
            self.assertNotIn(secret, sent)
            self.assertNotIn(secret, json.dumps(r.json()))
        self.assertIn("Acme", sent)

    def test_failures_leave_no_row_and_no_draft(self):
        for reply, code, status in (
            (ai_budget.BUDGET_REACHED_TEXT, "ai_budget_reached", 429),
            (ai_switches.SWITCHED_OFF_TEXT, "ai_switched_off", 503),
            ("not json", "ai_invalid", 502),
            (json.dumps({"title": "", "body_en": "x", "body_ar": ""}), "ai_invalid", 502),
        ):
            patcher, _ = fake_ai(reply)
            with patcher:
                r = self.client.post(self.ai_url, {}, format="json")
            self.assertEqual((r.status_code, r.json()["code"]), (status, code))
            self.assertIn("detail_ar", r.json())
        service = mock.Mock()
        service._call_api.side_effect = RuntimeError("boom")
        with mock.patch("api.programs.proposals.get_ai_service", return_value=service):
            r = self.client.post(self.ai_url, {}, format="json")
        self.assertEqual(r.status_code, 503)
        self.assertEqual(SponsorProposal.objects.count(), 0)

    def test_daily_cap(self):
        patcher, service = fake_ai(GOOD)
        with patcher:
            for _ in range(5):
                self.assertEqual(self.client.post(self.ai_url, {}, format="json").status_code, 201)
            r = self.client.post(self.ai_url, {}, format="json")
        self.assertEqual(r.status_code, 429)
        self.assertEqual(service._call_api.call_count, 5)


class StaleRowTests(ProposalBase):
    def _stale(self, n):
        rows = [SponsorProposal.objects.create(sponsor=self.sponsor, title="", status="generating", ai_generated=True)
                for _ in range(n)]
        SponsorProposal.objects.filter(pk__in=[s.pk for s in rows]).update(created_at=timezone.now() - timedelta(minutes=30))
        return rows

    def test_stale_row_is_not_deleted_and_does_not_block(self):
        stale = self._stale(1)
        patcher, service = fake_ai(GOOD)
        with patcher:
            r = self.client.post(self.ai_url, {}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(SponsorProposal.objects.count(), 2)
        row = SponsorProposal.objects.get(pk=stale[0].pk)
        self.assertEqual(row.status, "generating")

    def test_stale_rows_still_count_in_the_daily_cap(self):
        self._stale(5)
        patcher, service = fake_ai(GOOD)
        with patcher:
            r = self.client.post(self.ai_url, {}, format="json")
        self.assertEqual(r.status_code, 429)
        service._call_api.assert_not_called()
        self.assertEqual(SponsorProposal.objects.count(), 5)

    def test_fresh_generating_row_still_blocks(self):
        SponsorProposal.objects.create(sponsor=self.sponsor, title="", status="generating", ai_generated=True)
        patcher, service = fake_ai(GOOD)
        with patcher:
            r = self.client.post(self.ai_url, {}, format="json")
        self.assertEqual(r.status_code, 409)
        service._call_api.assert_not_called()


class LogoTests(ProposalBase):
    def test_staff_sees_logo_and_flag_public_hides_until_signed(self):
        logo = "https://acme.test/logo.png"
        for status, shown in ((Sponsor.AGREEMENT_PROSPECT, False), (Sponsor.AGREEMENT_PENDING, False),
                              (Sponsor.AGREEMENT_ENDED, False), (Sponsor.AGREEMENT_SIGNED, True)):
            Sponsor.objects.filter(pk=self.sponsor.pk).update(agreement_status=status)
            one = self.client.get(f"{API}sponsors/{self.sponsor.pk}/").json()
            many = self.client.get(f"{API}sponsors/").json()["results"][0]
            for body in (one, many):
                self.assertEqual((body["logo_url"], body["logo_visible"]), (logo, shown), status)
            self.assertEqual(Sponsor.objects.get(pk=self.sponsor.pk).public_data()["logo_url"], logo if shown else "")

    def test_staff_get_then_patch_whole_object_keeps_logo(self):
        url = f"{API}sponsors/{self.sponsor.pk}/"
        body = self.client.get(url).json()
        body["name"] = "Acme 2"
        r = self.client.patch(url, body, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()["logo_url"], "https://acme.test/logo.png")
        self.sponsor.refresh_from_db()
        self.assertEqual((self.sponsor.name, self.sponsor.logo_url), ("Acme 2", "https://acme.test/logo.png"))
        self.assertEqual(self.sponsor.public_data()["logo_url"], "")
