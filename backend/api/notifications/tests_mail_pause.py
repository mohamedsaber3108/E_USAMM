"""C8: mail pause (hold, resume, audit, permissions) and the daily digest."""

from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from api.access.models import Grant
from api.admin_ai.models import FeatureFlag
from api.core.models import AdminAuditLog
from api.notifications import mail_pause, outbox
from api.notifications.models import OutboxEmail
from api.notifications.models_campaign import Campaign, CampaignRecipient
from api.notifications.models_pause import DigestRun, MailPause
from tasks import mail_digest

User = get_user_model()
URL = "/api/v1/notifications/admin/mail-pause/"
SEND_PATH = "services.notification_service.NotificationService.send_email_with_retry"


def mk(n, **kw):
    return User.objects.create_user(email=f"c8{n}@example.test", password="pw-not-secret-1", **kw)


def queued(user, key="k1", status="queued"):
    return OutboxEmail.objects.create(
        user=user, category="program", subject="s", mode="auto", status=status, idempotency_key=key)


class PauseHoldTests(TestCase):
    def setUp(self):
        self.admin = mk(1, is_staff=True)
        self.learner = mk(2)
        patcher = mock.patch(SEND_PATH, return_value=True)
        self.send = patcher.start()
        self.addCleanup(patcher.stop)
        block = mock.patch("services.notification_service.marketing_blocked", return_value=False)
        block.start()
        self.addCleanup(block.stop)

    def test_global_pause_holds_and_resume_releases(self):
        row = queued(self.learner)
        mail_pause.pause("global", self.admin, "check the template")
        self.assertEqual(outbox.release(row.pk), "queued")
        self.assertEqual(outbox.release_ready(), {"queued": 1})
        self.send.assert_not_called()
        row.refresh_from_db()
        self.assertEqual(row.status, "queued")  # held, not dropped
        _p, held = mail_pause.resume("global", self.admin)
        self.assertEqual(held, 1)
        self.assertEqual(outbox.release_ready(), {"sent": 1})
        self.send.assert_called_once()

    def test_pause_twice_is_one_row(self):
        _p, first = mail_pause.pause("global", self.admin, "why")
        _p, second = mail_pause.pause("global", self.admin, "again")
        self.assertEqual((first, second), (True, False))
        self.assertEqual(MailPause.objects.count(), 1)

    def test_pause_and_resume_are_audited_with_who_when_why(self):
        p, _ = mail_pause.pause("global", self.admin, "bounce spike")
        mail_pause.resume("global", self.admin)
        p.refresh_from_db()
        self.assertEqual((p.paused_by, p.resumed_by, p.active, p.reason), (self.admin, self.admin, False, "bounce spike"))
        self.assertIsNotNone(p.paused_at)
        self.assertIsNotNone(p.resumed_at)
        pause_log = AdminAuditLog.objects.get(action="mail_pause")
        self.assertEqual((pause_log.user, pause_log.reason), (self.admin, "bounce spike"))
        self.assertTrue(AdminAuditLog.objects.filter(action="mail_resume", user=self.admin).exists())

    def test_campaign_and_mailbox_scopes_hold_only_their_mail(self):
        from api.core.models import GmailAccount

        box = GmailAccount.objects.create(name="box", email="box@example.test")
        camp = Campaign.objects.create(name="c", template_key="t", mailbox=box)
        other = Campaign.objects.create(name="o", template_key="t")
        mine, theirs, plain = queued(self.learner, "a"), queued(self.admin, "b"), queued(self.admin, "c")
        CampaignRecipient.objects.create(campaign=camp, user=self.learner, idempotency_key="r1", outbox=mine)
        CampaignRecipient.objects.create(campaign=other, user=self.admin, idempotency_key="r2", outbox=theirs)
        mail_pause.pause("mailbox", self.admin, "box limit", box.pk)
        self.assertEqual(outbox.release(mine.pk), "queued")
        self.assertEqual(outbox.release(theirs.pk), "sent")
        mail_pause.resume("mailbox", self.admin, box.pk)
        mail_pause.pause("campaign", self.admin, "wrong copy", other.pk)
        self.assertEqual(outbox.release(mine.pk), "sent")
        self.assertEqual(outbox.release(plain.pk), "sent")

    def test_resume_without_pause_is_none(self):
        self.assertEqual(mail_pause.resume("global", self.admin), (None, 0))


class PauseViewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.sender = mk(1, is_staff=True)
        Grant.objects.create(user=cls.sender, code="ops.campaigns.send")
        cls.reader = mk(2, is_staff=True)
        Grant.objects.create(user=cls.reader, code="ops.campaigns.manage")
        cls.plain = mk(3, is_staff=True)
        cls.learner = mk(4)

    def call(self, user, method="get", url=URL, **data):
        c = APIClient()
        if user is not None:
            c.force_authenticate(user)
        return getattr(c, method)(url, data, format="json")

    def test_permissions(self):
        self.assertIn(self.call(None).status_code, (401, 403))
        self.assertEqual(self.call(self.learner).status_code, 403)
        self.assertEqual(self.call(self.plain).status_code, 403)
        self.assertEqual(self.call(self.reader).status_code, 200)
        # read-only code cannot pause or resume
        self.assertEqual(self.call(self.reader, "post", scope="global", reason="stop it").status_code, 403)
        self.assertEqual(self.call(self.reader, "post", URL + "resume/", scope="global").status_code, 403)
        self.assertFalse(MailPause.objects.exists())

    def test_pause_then_resume_over_the_api(self):
        r = self.call(self.sender, "post", scope="global", reason="stop it")
        self.assertEqual(r.status_code, 201)
        self.assertEqual(len(r.json()["results"]), 1)
        self.assertTrue(mail_pause.global_paused())
        r = self.call(self.sender, "post", URL + "resume/", scope="global")
        self.assertEqual(r.status_code, 200)
        self.assertFalse(mail_pause.global_paused())
        self.assertEqual(self.call(self.sender, "post", URL + "resume/", scope="global").status_code, 404)

    def test_bad_input(self):
        self.assertEqual(self.call(self.sender, "post", scope="x", reason="stop it").status_code, 400)
        self.assertEqual(self.call(self.sender, "post", scope="global", reason=" ").status_code, 400)
        self.assertEqual(self.call(self.sender, "post", scope="campaign", reason="stop it").status_code, 400)
        self.assertEqual(self.call(self.sender, "post", scope="campaign", target_id=99999, reason="stop it").status_code, 404)


class DigestTests(TestCase):
    def setUp(self):
        FeatureFlag.objects.update_or_create(key="ops_automations_enabled", defaults={"enabled": True})
        self.admin = mk(1, is_staff=True)
        Grant.objects.create(user=self.admin, code="ops.campaigns.manage")
        self.plain_staff = mk(2, is_staff=True)  # no code: gets no digest
        self.learner = mk(3)
        queued(self.learner, "f1", "failed")

    def test_one_digest_per_staff_per_day_through_the_outbox(self):
        with mock.patch(SEND_PATH, return_value=True):
            first = mail_digest.run_daily_digest()
            second = mail_digest.run_daily_digest()
        self.assertEqual(first, {"queued": 1, "already_sent": 0})
        self.assertEqual(second, {"queued": 0, "already_sent": 1})
        self.assertEqual(DigestRun.objects.count(), 1)
        rows = OutboxEmail.objects.filter(category="ops_digest")
        self.assertEqual([r.user for r in rows], [self.admin])
        self.assertIn("1", rows[0].text_content)

    def test_quiet_when_nothing_to_report(self):
        OutboxEmail.objects.all().delete()
        self.assertEqual(mail_digest.run_daily_digest(), {"skipped": "nothing_to_report"})
        self.assertFalse(DigestRun.objects.exists())

    def test_skipped_while_paused(self):
        mail_pause.pause("global", self.admin, "hold")
        self.assertEqual(mail_digest.run_daily_digest(), {"skipped": "paused"})
        self.assertFalse(OutboxEmail.objects.filter(category="ops_digest").exists())

    def test_module_off_sends_nothing(self):
        FeatureFlag.objects.filter(key="ops_automations_enabled").update(enabled=False)
        self.assertEqual(mail_digest.run_daily_digest(), {"skipped": "module_off"})
        self.assertFalse(DigestRun.objects.exists())

    def test_digest_row_is_held_by_a_pause_that_starts_after_queueing(self):
        row = queued(self.admin, "d1")
        mail_pause.pause("global", self.admin, "hold")
        with mock.patch(SEND_PATH, return_value=True) as send:
            self.assertEqual(outbox.release(row.pk), "queued")
        send.assert_not_called()
