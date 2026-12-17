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

    def test_security_set_is_one_place(self):
        mail_pause.pause("global", self.admin, "incident")
        for cat in ("password_reset", "email_verification", "mfa_code", "step_up_code", "account_security"):
            self.assertTrue(mail_pause.is_security(cat), cat)
            self.assertFalse(mail_pause.direct_held(cat), cat)
        for cat in ("transactional", "achievement", "ops_digest", "", None, "marketing"):
            self.assertTrue(mail_pause.direct_held(cat), cat)

    def test_background_job_stops_on_pause_but_security_would_not(self):
        from django.core import mail

        from api.core.tasks import send_email_in_background

        to = [self.learner.email]
        with self.settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend"):
            self.assertEqual(send_email_in_background("s", "<p>x</p>", to, category="transactional"), 1)
            mail_pause.pause("global", self.admin, "incident")
            # held in the outbox, not sent, not dropped
            self.assertEqual(send_email_in_background("s2", "<p>x</p>", to, category="transactional", plain_body="p"), 1)
            self.assertEqual(len(mail.outbox), 1)
            row = OutboxEmail.objects.get(subject="s2")
            self.assertEqual((row.status, row.user, row.category, row.text_content), ("queued", self.learner, "transactional", "p"))
            # a recipient with no account, or a custom sender, raises instead of dropping
            with self.assertRaises(mail_pause.PausedError):
                send_email_in_background("s3", "<p>x</p>", ["nobody@example.test"], category="transactional")
            with self.assertRaises(mail_pause.PausedError):
                send_email_in_background("s4", "<p>x</p>", to, from_email="other@example.test", category="transactional")
            self.assertFalse(OutboxEmail.objects.filter(subject__in=("s3", "s4")).exists())

    def test_resume_returns_held_for_its_own_scope_and_own_reason(self):
        camp = Campaign.objects.create(name="c", template_key="t")
        mine, other = queued(self.learner, "a"), queued(self.admin, "b")
        CampaignRecipient.objects.create(campaign=camp, user=self.learner, idempotency_key="r1", outbox=mine)
        mail_pause.pause("campaign", self.admin, "bad copy", camp.pk)
        row, held = mail_pause.resume("campaign", self.admin, camp.pk, reason="copy fixed")
        self.assertEqual(held, 1)  # not 2: the other row is not in this campaign
        log = AdminAuditLog.objects.get(action="mail_resume")
        self.assertEqual(log.reason, "copy fixed")
        self.assertEqual(log.changes["paused_reason"], "bad copy")

    def test_reason_over_200_is_refused(self):
        with self.assertRaises(ValueError):
            mail_pause.pause("global", self.admin, "x" * 201)
        self.assertFalse(MailPause.objects.exists())

    def test_concurrent_create_returns_the_existing_row(self):
        from django.db import IntegrityError

        first, _ = mail_pause.pause("global", self.admin, "one")
        real_create = MailPause.objects.create
        with mock.patch.object(MailPause.objects, "create", side_effect=IntegrityError("dup")) as create:
            # a pause that lost the race: the first lookup saw nothing, then the create collided
            with mock.patch.object(mail_pause.MailPause.objects, "select_for_update") as sfu:
                sfu.return_value.filter.return_value.first.return_value = None
                row, created = mail_pause.pause("global", self.admin, "two")
        create.assert_called_once()
        self.assertEqual((row.pk, created), (first.pk, False))
        self.assertIsNotNone(real_create)


class DirectSendTests(TestCase):
    """The real send_email_with_retry runs; only the transport is replaced (Django locmem mail)."""

    def setUp(self):
        self.admin = mk(1, is_staff=True)
        p = mock.patch("services.notification_service.get_email_service", side_effect=RuntimeError("no gmail"))
        p.start()
        self.addCleanup(p.stop)
        mail_pause.pause("global", self.admin, "incident")

    def send(self, category, to=None):
        from services.notification_service import NotificationService

        # the marketing allowlist is a separate switch: open it so only the pause decides
        with self.settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
                           EMAIL_REMINDERS_MARKETING_BLOCKED=False, EMAIL_UNSUBSCRIBE_LIVE=True):
            return NotificationService.send_email_with_retry(
                "s", to or self.admin.email, "<p>x</p>", category=category, user=self.admin)

    def test_paused_direct_mail_becomes_a_held_row_and_resume_sends_it_once(self):
        from django.core import mail

        self.assertTrue(self.send("transactional"))  # accepted as queued
        self.assertEqual(len(mail.outbox), 0)
        row = OutboxEmail.objects.get()
        self.assertEqual((row.status, row.user, row.category, row.mode), ("queued", self.admin, "transactional", "auto"))
        with self.settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
                           EMAIL_REMINDERS_MARKETING_BLOCKED=False, EMAIL_UNSUBSCRIBE_LIVE=True):
            self.assertEqual(outbox.release_ready(), {"queued": 1})  # still held
            self.assertEqual(len(mail.outbox), 0)
            mail_pause.resume("global", self.admin)
            self.assertEqual(outbox.release_ready(), {"sent": 1})
            self.assertEqual(outbox.release_ready(), {})  # exactly once
        self.assertEqual(len(mail.outbox), 1)

    def test_direct_mail_that_cannot_be_held_keeps_the_bool_contract(self):
        from services.notification_service import NotificationService

        with self.settings(EMAIL_REMINDERS_MARKETING_BLOCKED=False, EMAIL_UNSUBSCRIBE_LIVE=True):
            result = NotificationService.send_email_with_retry(
                "s", "nobody@example.test", "<p>x</p>", category="transactional")
        self.assertIs(result, False)  # no exception, a real bool
        self.assertFalse(OutboxEmail.objects.exists())

    def test_pause_after_claim_puts_the_row_back_to_held_not_failed(self):
        from django.core import mail

        mail_pause.resume("global", self.admin)
        row = OutboxEmail.objects.create(user=self.admin, category="transactional", subject="s", mode="auto",
                                         status="queued", idempotency_key="race1")
        # The release check passes (no pause yet); the pause lands before the send runs.
        mail_pause.pause("global", self.admin, "race")
        with self.settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
                           EMAIL_REMINDERS_MARKETING_BLOCKED=False, EMAIL_UNSUBSCRIBE_LIVE=True):
            with mock.patch.object(mail_pause, "holds", return_value=False):
                self.assertEqual(outbox.release(row.pk), "queued")
            row.refresh_from_db()
            self.assertEqual((row.status, row.error_message, row.sent_at), ("queued", "", None))
            self.assertEqual(len(mail.outbox), 0)
            mail_pause.resume("global", self.admin)
            self.assertEqual(outbox.release(row.pk), "sent")
            self.assertEqual(outbox.release(row.pk), "sent")  # a sent row is skipped
        self.assertEqual(len(mail.outbox), 1)

    def test_paused_result_is_falsy_and_only_the_outbox_reads_it(self):
        self.assertFalse(mail_pause.PAUSED)
        self.assertIsNot(mail_pause.PAUSED, False)

    def test_security_mail_still_sends_while_paused(self):
        from django.core import mail

        self.assertTrue(self.send("password_reset"))
        self.assertEqual(len(mail.outbox), 1)

    def test_mailbox_pause_removes_the_box_from_the_pool_pick(self):
        from api.core.models import GmailAccount
        from services import mailbox_send

        box = GmailAccount.objects.create(name="b", email="b@example.test", pool="a", is_active=True)
        seen = {}
        with mock.patch.object(mailbox_send.mailbox_pool, "select", side_effect=lambda cands, **kw: seen.update(n=len(cands))):
            mail_pause.resume("global", self.admin)
            mailbox_send.pick_mailbox("transactional")
            self.assertEqual(seen["n"], 1)
            mail_pause.pause("mailbox", self.admin, "limit", box.pk)
            self.assertIsNone(mailbox_send.pick_mailbox("transactional"))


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
        self.assertEqual(first, {"queued": 1, "already_sent": 0, "retry": 0})
        self.assertEqual(second, {"queued": 0, "already_sent": 1, "retry": 0})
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

    def test_digest_sends_while_marketing_is_blocked(self):
        # no mock of marketing_blocked: the real allowlist decides
        from django.core import mail

        with self.settings(EMAIL_REMINDERS_MARKETING_BLOCKED=True,
                           EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend"), \
                mock.patch("services.notification_service.get_email_service", side_effect=RuntimeError("no gmail")):
            self.assertEqual(mail_digest.run_daily_digest()["queued"], 1)
        self.assertEqual(OutboxEmail.objects.get(category="ops_digest").status, "sent")
        self.assertEqual(len(mail.outbox), 1)

    def test_digest_is_not_counted_in_itself(self):
        OutboxEmail.objects.all().delete()
        OutboxEmail.objects.create(user=self.admin, category="ops_digest", subject="s", mode="auto",
                                   status="failed", idempotency_key="digest:old")
        self.assertEqual(mail_digest.run_daily_digest(), {"skipped": "nothing_to_report"})

    def test_failure_leaves_the_day_retryable(self):
        with mock.patch(SEND_PATH, return_value=False):
            first = mail_digest.run_daily_digest()
        self.assertEqual((first["queued"], first["retry"]), (0, 1))
        self.assertFalse(DigestRun.objects.exists())
        self.assertEqual(OutboxEmail.objects.get(category="ops_digest").status, "failed")
        with mock.patch(SEND_PATH, return_value=True):
            second = mail_digest.run_daily_digest()
        self.assertEqual((second["queued"], second["retry"]), (1, 0))
        self.assertEqual(DigestRun.objects.count(), 1)
        self.assertEqual(OutboxEmail.objects.filter(category="ops_digest").count(), 1)
        self.assertEqual(OutboxEmail.objects.get(category="ops_digest").status, "sent")

    def test_one_failing_recipient_does_not_stop_the_loop(self):
        second_admin = mk(9, is_staff=True)
        Grant.objects.create(user=second_admin, code="ops.campaigns.manage")
        real = outbox.release
        calls = []

        def flaky(pk):
            calls.append(pk)
            if len(calls) == 1:
                raise RuntimeError("boom")
            return real(pk)

        with mock.patch(SEND_PATH, return_value=True), mock.patch.object(outbox, "release", side_effect=flaky):
            result = mail_digest.run_daily_digest()
        self.assertEqual((result["queued"], result["retry"]), (1, 1))

    def test_digest_mentions_pauses_and_held_and_has_rtl_block(self):
        mail_pause.pause("campaign", self.admin, "wrong copy", Campaign.objects.create(name="c", template_key="t").pk)
        with mock.patch(SEND_PATH, return_value=True):
            mail_digest.run_daily_digest()
        row = OutboxEmail.objects.get(category="ops_digest")
        self.assertIn("Active pauses: 1", row.text_content)
        self.assertIn('dir="rtl"', row.html_content)

    def test_digest_row_is_held_by_a_pause_that_starts_after_queueing(self):
        row = queued(self.admin, "d1")
        mail_pause.pause("global", self.admin, "hold")
        with mock.patch(SEND_PATH, return_value=True) as send:
            self.assertEqual(outbox.release(row.pk), "queued")
        send.assert_not_called()
