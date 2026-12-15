"""P20 A3-T6 (C4c): campaign staff API. Send path mocked; nothing leaves the test."""

from datetime import timedelta
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from api.access.models import Grant
from api.analytics.models import Segment
from api.core.models import AdminAuditLog
from api.notifications import campaign_engine as eng
from api.notifications.models import EmailSuppression, NotificationPreference, OutboxEmail
from api.notifications.models_campaign import Campaign, CampaignRecipient
from api.notifications.tests_campaign_engine import ON, PW, make_user

User = get_user_model()
BASE = "/api/v1/notifications/admin/campaigns/"
SEND = "services.notification_service.NotificationService.send_email_with_retry"


def staff(email, *codes, superuser=False):
    u = User.objects.create_user(email=email, password=PW, is_staff=True, is_superuser=superuser)
    NotificationPreference.objects.update_or_create(user=u, defaults={"email_promotions": False})
    for code in codes:
        Grant.objects.create(user=u, code=code)
    return u


class Base(TestCase):
    def setUp(self):
        self.maker = staff("maker@t.local", "ops.campaigns.manage", "ops.campaigns.send")
        self.checker = staff("checker@t.local", "ops.campaigns.approve")
        self.plain = staff("plain@t.local")
        self.learner = make_user("learner@t.local", promo=False)
        self.u1 = make_user("u1@example.com")
        self.u2 = make_user("u2@example.com")
        self.seg = Segment.objects.create(name="en-all", definition={"kind": "by_language", "language": "en"})

    def call(self, user, method, url, data=None):
        c = APIClient()
        if user is not None:
            c.force_authenticate(user)
        return getattr(c, method)(url, data or {}, format="json")

    def make(self, mode="auto", **extra):
        body = {"name": "Spring", "segment_id": self.seg.pk, "template_key": "inactive_7d",
                "category": "promotion", "send_mode": mode, **extra}
        r = self.call(self.maker, "post", BASE, body)
        self.assertEqual(r.status_code, 201, r.content)
        return r.json()["id"]

    def approved(self, mode="auto", **extra):
        pk = self.make(mode, **extra)
        self.assertEqual(self.call(self.maker, "post", f"{BASE}{pk}/submit/").status_code, 200)
        self.assertEqual(self.call(self.checker, "post", f"{BASE}{pk}/approve/").status_code, 200)
        return pk

    def audit(self, action):
        return AdminAuditLog.objects.filter(action=action).count()


class GateTests(Base):
    @override_settings(**ON)
    def test_permissions_first(self):
        self.assertIn(self.call(None, "get", BASE).status_code, (401, 403))
        self.assertEqual(self.call(self.learner, "get", BASE).status_code, 403)
        self.assertEqual(self.call(self.plain, "get", BASE).status_code, 403)
        self.assertEqual(self.call(self.plain, "post", BASE, {"name": "x"}).status_code, 403)
        self.assertEqual(self.call(self.maker, "get", BASE).status_code, 200)
        pk = self.make()
        # the maker holds manage and send, not approve
        self.assertEqual(self.call(self.maker, "post", f"{BASE}{pk}/approve/").status_code, 403)
        # the checker holds approve only
        self.assertEqual(self.call(self.checker, "get", BASE).status_code, 403)
        self.assertEqual(self.call(self.checker, "post", f"{BASE}{pk}/send/").status_code, 403)

    def test_flag_off_is_404_for_staff_after_the_permission_check(self):
        root = staff("root@t.local", superuser=True)
        self.assertEqual(self.call(root, "get", BASE).status_code, 404)
        self.assertEqual(self.call(self.maker, "post", BASE, {"name": "x"}).status_code, 404)
        self.assertEqual(self.call(self.plain, "get", BASE).status_code, 403)
        self.assertIn(self.call(None, "get", BASE).status_code, (401, 403))
        self.assertEqual(Campaign.objects.count(), 0)

    @override_settings(EMAIL_CAMPAIGNS_ENABLED="true")
    def test_only_exact_true_turns_it_on(self):
        self.assertEqual(self.call(self.maker, "get", BASE).status_code, 404)


@override_settings(**ON)
class DraftTests(Base):
    def test_create_edit_and_audit(self):
        pk = self.make(mode="approve_batch", send_at="2030-01-01T10:00:00+00:00")
        self.assertEqual(self.audit("campaign_created"), 1)
        r = self.call(self.maker, "patch", f"{BASE}{pk}/", {"name": "Spring 2", "send_mode": "auto"})
        self.assertEqual((r.status_code, r.json()["name"], r.json()["send_mode"]), (200, "Spring 2", "auto"))
        self.assertEqual(self.audit("campaign_edited"), 1)
        row = AdminAuditLog.objects.get(action="campaign_created")
        self.assertEqual(row.user_id, self.maker.pk)

    def test_bad_input_is_refused_with_both_languages(self):
        r = self.call(self.maker, "post", BASE, {"name": "x", "template_key": "nope"})
        self.assertEqual((r.status_code, r.json()["code"]), (400, "unknown_template"))
        self.assertTrue(r.json()["detail_ar"])
        r = self.call(self.maker, "post", BASE, {"name": "x", "template_key": "inactive_7d", "send_at": "tomorrow"})
        self.assertEqual(r.json()["code"], "bad_send_at")
        self.assertEqual(Campaign.objects.count(), 0)

    def test_edit_after_submit_is_refused(self):
        pk = self.make()
        self.call(self.maker, "post", f"{BASE}{pk}/submit/")
        r = self.call(self.maker, "patch", f"{BASE}{pk}/", {"name": "late"})
        self.assertEqual((r.status_code, r.json()["code"]), (409, "not_draft"))

    def test_preview_is_a_count_only(self):
        pk = self.make()
        r = self.call(self.maker, "get", f"{BASE}{pk}/preview/")
        self.assertEqual(list(r.json()), ["recipients"])
        self.assertGreaterEqual(r.json()["recipients"], 2)


@override_settings(**ON)
class ApprovalTests(Base):
    def test_creator_cannot_approve_even_with_the_approve_code(self):
        both = staff("both@t.local", "ops.campaigns.manage", "ops.campaigns.approve")
        r = self.call(both, "post", BASE, {"name": "x", "template_key": "inactive_7d", "segment_id": self.seg.pk})
        pk = r.json()["id"]
        self.call(both, "post", f"{BASE}{pk}/submit/")
        r = self.call(both, "post", f"{BASE}{pk}/approve/")
        self.assertEqual((r.status_code, r.json()["code"]), (403, "self_approval"))
        self.assertEqual(Campaign.objects.get(pk=pk).status, "pending_approval")
        self.assertEqual(self.audit("campaign_approved"), 0)
        root = staff("root@t.local", superuser=True)
        pk2 = self.call(root, "post", BASE, {"name": "y", "template_key": "inactive_7d", "segment_id": self.seg.pk}).json()["id"]
        self.call(root, "post", f"{BASE}{pk2}/submit/")
        self.assertEqual(self.call(root, "post", f"{BASE}{pk2}/approve/").status_code, 403)

    def test_other_user_approves_and_it_is_audited(self):
        pk = self.approved()
        c = Campaign.objects.get(pk=pk)
        self.assertEqual((c.status, c.approved_by_id), ("approved", self.checker.pk))
        self.assertEqual(self.audit("campaign_approved"), 1)
        self.assertEqual(self.audit("campaign_submitted"), 1)

    def test_draft_cannot_be_approved_or_sent_directly(self):
        pk = self.make()
        self.assertEqual(self.call(self.checker, "post", f"{BASE}{pk}/approve/").status_code, 409)
        self.assertEqual(self.call(self.maker, "post", f"{BASE}{pk}/send/").status_code, 409)
        self.assertEqual(CampaignRecipient.objects.count(), 0)


@override_settings(**ON)
class SendTests(Base):
    def test_test_send_goes_only_to_the_requester(self):
        pk = self.make()
        with mock.patch(SEND, return_value=True) as send:
            r = self.call(self.maker, "post", f"{BASE}{pk}/test-send/", {"to": "u1@example.com"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["to"], "requester")
        self.assertEqual(send.call_count, 1)
        self.assertEqual(send.call_args.args[1], "maker@t.local")
        self.assertEqual(CampaignRecipient.objects.count(), 0)
        self.assertEqual(self.audit("campaign_test_sent"), 1)

    def test_scheduled_send_enqueues_through_the_engine_and_sends_nothing_yet(self):
        pk = self.approved()
        when = (timezone.now() + timedelta(days=2)).isoformat()
        with mock.patch(SEND, return_value=True) as send:
            r = self.call(self.maker, "post", f"{BASE}{pk}/send/", {"send_at": when})
        self.assertEqual((r.status_code, r.json()["status"], r.json()["stored"]), (200, "scheduled", 2))
        self.assertNotIn("dispatch", r.json())
        self.assertEqual(send.call_count, 0)
        self.assertEqual(CampaignRecipient.objects.filter(campaign_id=pk, status="queued").count(), 2)
        self.assertEqual(OutboxEmail.objects.filter(idempotency_key__startswith=f"camp:{pk}:").count(), 2)
        self.assertEqual(self.audit("campaign_send_started"), 1)
        # later, the engine still defers until the time comes
        self.assertEqual(eng.dispatch(Campaign.objects.get(pk=pk))["deferred"], "not_yet")

    def test_immediate_send_after_approval_uses_the_engine_and_report_counts(self):
        pk = self.approved()
        with mock.patch(SEND, return_value=True), mock.patch.object(eng, "in_quiet_hours", return_value=False):
            r = self.call(self.maker, "post", f"{BASE}{pk}/send/")
        self.assertEqual((r.status_code, r.json()["status"], r.json()["dispatch"]["sent"]), (200, "completed", 2))  # C4 fix: all sent -> completed
        rep = self.call(self.maker, "get", f"{BASE}{pk}/report/").json()
        self.assertEqual((rep["sent"], rep["failed"], rep["bounced"]), (2, 0, 0))
        self.assertEqual(rep["total"], rep["sent"] + rep["unsubscribed"])  # opted-out staff in the segment

    def test_approve_batch_rows_get_one_approval_from_the_campaign_approver(self):
        pk = self.approved(mode="approve_batch")
        with mock.patch(SEND, return_value=True), mock.patch.object(eng, "in_quiet_hours", return_value=False):
            r = self.call(self.maker, "post", f"{BASE}{pk}/send/")
        self.assertEqual((r.json()["approved_rows"], r.json()["dispatch"]["sent"]), (2, 2))
        reqs = {o.approval_id for o in OutboxEmail.objects.filter(idempotency_key__startswith=f"camp:{pk}:")}
        self.assertEqual(len(reqs), 1)
        from api.ops.models import ApprovalRequest
        req = ApprovalRequest.objects.get(pk=reqs.pop())
        self.assertEqual(req.decided_by_id, self.checker.pk)
        self.assertNotEqual(req.decided_by_id, req.requested_by_id)

    def test_draft_mode_never_sends(self):
        pk = self.approved(mode="draft")
        r = self.call(self.maker, "post", f"{BASE}{pk}/send/")
        self.assertEqual((r.status_code, r.json()["code"]), (409, "draft_mode"))
        self.assertEqual(CampaignRecipient.objects.count(), 0)

    def test_send_twice_is_refused(self):
        pk = self.approved()
        when = (timezone.now() + timedelta(days=2)).isoformat()
        self.call(self.maker, "post", f"{BASE}{pk}/send/", {"send_at": when})
        self.assertEqual(self.call(self.maker, "post", f"{BASE}{pk}/send/").status_code, 409)

    def test_cancel_stops_unsent_mail_and_is_audited(self):
        pk = self.approved()
        when = (timezone.now() + timedelta(days=2)).isoformat()
        self.call(self.maker, "post", f"{BASE}{pk}/send/", {"send_at": when})
        r = self.call(self.maker, "post", f"{BASE}{pk}/cancel/")
        self.assertEqual((r.status_code, r.json()["unsent_cancelled"]), (200, 2))
        self.assertEqual(OutboxEmail.objects.filter(idempotency_key__startswith=f"camp:{pk}:", status="cancelled").count(), 2)
        self.assertEqual(self.audit("campaign_cancelled"), 1)
        self.assertEqual(self.call(self.maker, "post", f"{BASE}{pk}/cancel/").status_code, 409)
        with mock.patch(SEND, return_value=True) as send:
            eng.dispatch(Campaign.objects.get(pk=pk), timezone.now() + timedelta(days=3))
        self.assertEqual(send.call_count, 0)


@override_settings(**ON)
class ReportTests(Base):
    def test_counts_for_sent_failed_bounced_unsubscribed(self):
        pk = self.make()
        c = Campaign.objects.get(pk=pk)
        users = [make_user(f"r{i}@example.com") for i in range(4)]
        for u, st in zip(users, ["sent", "sent", "failed", "unsubscribed"]):
            CampaignRecipient.objects.create(campaign=c, user=u, status=st, idempotency_key=f"k:{pk}:{u.pk}")
        EmailSuppression.objects.create(email="r1@example.com", reason="hard_bounce")
        rep = self.call(self.maker, "get", f"{BASE}{pk}/report/").json()
        self.assertEqual((rep["total"], rep["sent"], rep["failed"], rep["bounced"], rep["unsubscribed"]), (4, 2, 1, 1, 1))
        self.assertNotIn("email", str(rep))
