"""C6: staff review API for inbox AI drafts. A fake AI client: no live model call, no mail sent."""
import json

from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from api.core.models import AdminAuditLog
from api.notifications import outbox
from api.notifications.models import OutboxEmail
from api.notifications.models_inbox import InboxMessage
from api.notifications.tests_inbox_draft import GOOD, FakeAI, make_message
from api.users.models import User

BASE = "/api/v1/notifications/admin/inbox/messages/"
ON = dict(INBOX_FETCH_ENABLED=True, INBOX_AI_DRAFT_ENABLED=True)


def url(pk, action=""):
    return f"{BASE}{pk}/{action + '/' if action else ''}"


@override_settings(**ON)
class ReviewApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.staff = User.objects.create_user(email="staff@t.local", password="pw12345!", is_staff=True)
        cls.other = User.objects.create_user(email="staff2@t.local", password="pw12345!", is_staff=True)
        cls.learner = User.objects.create_user(email="ann@t.local", password="pw12345!")

    def api(self, user=None):
        c = APIClient()
        if user:
            c.force_authenticate(user)
        return c

    def drafted(self, **kw):
        m = make_message(**kw)
        m.draft_text, m.review_state, m.category = "Press Start.\n\n--\nAI draft", "drafted", "question"
        m.draft_confidence = 0.8
        m.save()
        return m

    def audit_ops(self):
        return list(AdminAuditLog.objects.filter(object_repr__startswith="inbox message").order_by("id").values_list("reason", flat=True))

    # permissions and flags
    def test_anonymous_and_learner_denied_on_every_route(self):
        m = make_message()
        for action in ("", "draft", "edit", "approve", "reject", "assign"):
            for user, codes in ((None, (401, 403)), (self.learner, (403,))):
                c = self.api(user)
                r = c.get(url(m.pk)) if action == "" else c.post(url(m.pk, action), {}, format="json")
                self.assertIn(r.status_code, codes, action)

    @override_settings(INBOX_AI_DRAFT_ENABLED=False)
    def test_ai_flag_off_hides_draft_edit_approve_reject(self):
        m = make_message()
        for action in ("draft", "edit", "approve", "reject"):
            self.assertEqual(self.api(self.staff).post(url(m.pk, action), {}, format="json").status_code, 404, action)
        self.assertFalse(self.api(self.staff).get(BASE).json()["ai_draft_enabled"])

    @override_settings(INBOX_FETCH_ENABLED=False)
    def test_fetch_flag_off_is_404_for_staff(self):
        m = make_message()
        self.assertEqual(self.api(self.staff).get(url(m.pk)).status_code, 404)

    # draft
    def test_draft_runs_the_model_once_and_moves_to_drafted(self):
        m = make_message()
        fake = FakeAI()
        from unittest import mock
        with mock.patch("services.ai_service.get_ai_service", return_value=fake):
            r = self.api(self.staff).post(url(m.pk, "draft"), {}, format="json")
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertEqual((body["review_state"], body["draft_status"]), ("drafted", "drafted"))
        self.assertIn("Open the course page", body["draft_text"])
        self.assertEqual(len(fake.prompts), 1)
        self.assertIn("inbox_draft", self.audit_ops())

    def test_crisis_mail_gets_no_draft_and_no_model_call(self):
        m = make_message(subject="Help", body="I want to end my life")
        fake = FakeAI()
        from unittest import mock
        with mock.patch("services.ai_service.get_ai_service", return_value=fake):
            r = self.api(self.staff).post(url(m.pk, "draft"), {}, format="json")
        body = r.json()
        self.assertEqual(fake.prompts, [])
        self.assertEqual((body["draft_text"], body["urgent"], body["human_only"]), ("", True, True))
        self.assertEqual(body["review_state"], "new")

    # edit / approve / reject
    def test_edit_then_approve_keeps_staff_text_and_audits(self):
        m = self.drafted()
        c = self.api(self.staff)
        r = c.post(url(m.pk, "edit"), {"draft_text": "Staff wrote this."}, format="json")
        self.assertEqual((r.status_code, r.json()["edited"], r.json()["draft_text"]), (200, True, "Staff wrote this."))
        r = c.post(url(m.pk, "approve"), {}, format="json")
        body = r.json()
        self.assertEqual((r.status_code, body["review_state"], body["approved_by"]), (200, "approved", self.staff.pk))
        self.assertEqual(self.audit_ops(), ["inbox_edit", "inbox_approve"])

    def test_edit_after_approval_is_blocked_and_edit_validates(self):
        m = self.drafted()
        c = self.api(self.staff)
        self.assertEqual(c.post(url(m.pk, "edit"), {"draft_text": " "}, format="json").status_code, 400)
        c.post(url(m.pk, "approve"), {}, format="json")
        self.assertEqual(c.post(url(m.pk, "reject"), {"reason": "x"}, format="json").status_code, 409)

    def test_approve_needs_a_draft(self):
        m = make_message()
        r = self.api(self.staff).post(url(m.pk, "approve"), {}, format="json")
        self.assertEqual((r.status_code, r.json()["code"]), (409, "not_drafted"))

    def test_never_auto_cannot_be_edited_or_approved(self):
        m = self.drafted(subject="Refund", body="I want my money back, refund my payment")
        c = self.api(self.staff)
        for action, data in (("approve", {}), ("edit", {"draft_text": "ok"})):
            r = c.post(url(m.pk, action), data, format="json")
            self.assertEqual((r.status_code, r.json()["code"]), (409, "human_only"), action)
        self.assertEqual(InboxMessage.objects.get(pk=m.pk).review_state, "drafted")
        self.assertFalse(OutboxEmail.objects.exists())

    def test_approve_hands_text_to_the_outbox_but_does_not_send(self):
        m = self.drafted(user=self.learner, link_state="address", sender="ann@t.local")
        from unittest import mock
        with mock.patch("services.notification_service.NotificationService.send_email_with_retry") as send:
            r = self.api(self.staff).post(url(m.pk, "approve"), {}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertFalse(send.called)
        row = OutboxEmail.objects.get(pk=r.json()["outbox_id"])
        self.assertEqual((row.status, row.mode), ("draft", "draft"))  # default send mode: kept, never sent

    def test_unlinked_sender_gets_no_outbox_row(self):
        m = self.drafted(sender="stranger@x.local")
        r = self.api(self.staff).post(url(m.pk, "approve"), {}, format="json")
        self.assertEqual((r.status_code, r.json()["outbox_id"]), (200, None))
        self.assertFalse(OutboxEmail.objects.exists())

    def test_reject_needs_a_reason_and_audits(self):
        m = self.drafted()
        c = self.api(self.staff)
        self.assertEqual(c.post(url(m.pk, "reject"), {}, format="json").status_code, 400)
        r = c.post(url(m.pk, "reject"), {"reason": "Wrong course"}, format="json")
        body = r.json()
        self.assertEqual((r.status_code, body["review_state"], body["reject_reason"]), (200, "rejected", "Wrong course"))
        self.assertEqual(self.audit_ops(), ["inbox_reject"])
        self.assertEqual(c.post(url(m.pk, "approve"), {}, format="json").status_code, 409)

    # assign and sla
    def test_assign_staff_only_sets_sla_and_audits(self):
        m = make_message()
        c = self.api(self.staff)
        self.assertEqual(c.post(url(m.pk, "assign"), {"user_id": self.learner.pk}, format="json").json()["code"], "unknown_staff")
        r = c.post(url(m.pk, "assign"), {"user_id": self.other.pk}, format="json")
        body = r.json()
        self.assertEqual((body["assigned_to"], body["assigned_to_email"]), (self.other.pk, "staff2@t.local"))
        self.assertIsNotNone(InboxMessage.objects.get(pk=m.pk).sla_due_at)
        self.assertEqual(c.post(url(m.pk, "assign"), {"user_id": None}, format="json").json()["assigned_to"], None)
        self.assertEqual(self.audit_ops(), ["inbox_assign", "inbox_assign"])

    # list: pin, filters
    def test_urgent_rows_are_pinned_on_top_and_filters_work(self):
        a = make_message(subject="Question", body="How do I start?")
        b = make_message(subject="Delete", body="Please delete my account and all my data")
        c = make_message(subject="Help", body="I want to end my life")
        a.assigned_to = self.staff
        a.save()
        cl = self.api(self.staff)
        self.assertEqual(cl.post("/api/v1/notifications/admin/inbox/classify/", {}, format="json").json()["classified"], 3)
        rows = cl.get(BASE).json()["results"]
        self.assertEqual({rows[0]["id"], rows[1]["id"]}, {b.pk, c.pk})
        self.assertTrue(rows[0]["urgent"] and rows[1]["urgent"])
        self.assertEqual(cl.get(BASE, {"urgent": "1"}).json()["count"], 2)
        self.assertEqual([r["id"] for r in cl.get(BASE, {"assigned": "me"}).json()["results"]], [a.pk])
        self.assertEqual(cl.get(BASE, {"assigned": "none"}).json()["count"], 2)
        self.assertEqual(cl.get(BASE, {"review_state": "new"}).json()["count"], 3)

    def test_old_message_is_past_sla(self):
        from datetime import timedelta
        from django.utils import timezone
        m = make_message()
        m.received_at = timezone.now() - timedelta(hours=30)
        m.save()
        self.assertTrue(self.api(self.staff).get(url(m.pk)).json()["sla_breached"])
