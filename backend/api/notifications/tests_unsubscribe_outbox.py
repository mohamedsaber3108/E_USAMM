"""P20-A3 PR1: one-click unsubscribe, consent record, Outbox send modes, block still on."""

from unittest import mock

from django.contrib.auth import get_user_model
from django.core import mail, signing
from django.core.exceptions import PermissionDenied
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from api.legal.models import ConsentRecord
from api.notifications import outbox, unsubscribe
from api.notifications.models import EmailLog, NotificationPreference, OutboxEmail
from api.ops import services as approvals
from services.notification_service import NotificationService, marketing_blocked

User = get_user_model()
PW = "Str0ng-Test-Pass!42"
UNLOCKED = dict(
    EMAIL_REMINDERS_MARKETING_BLOCKED=False,
    EMAIL_UNSUBSCRIBE_LIVE=True,
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    EMAIL_UNSUBSCRIBE_BASE_URL="https://app.test",
)


def make_user(email, **flags):
    user = User.objects.create_user(email=email, password=PW)
    if flags:
        User.objects.filter(pk=user.pk).update(**flags)
        user.refresh_from_db()
    return user


class TokenTests(TestCase):
    def setUp(self):
        self.user = make_user("t@example.com")

    def test_round_trip(self):
        token = unsubscribe.make_token(self.user.pk, "digest")
        self.assertEqual(unsubscribe.read_token(token), (self.user.pk, "digest"))

    def test_tampered_token_is_refused(self):
        token = unsubscribe.make_token(self.user.pk, "digest")
        self.assertIsNone(unsubscribe.read_token(token[:-2] + ("AA" if token[-2:] != "AA" else "BB")))
        self.assertIsNone(unsubscribe.read_token("not-a-token"))

    def test_token_for_another_salt_is_refused(self):
        other = signing.dumps({"u": self.user.pk, "c": "digest"}, salt="something.else")
        self.assertIsNone(unsubscribe.read_token(other))

    def test_unknown_category_is_refused(self):
        token = signing.dumps({"u": self.user.pk, "c": "course_completion"}, salt=unsubscribe.SALT)
        self.assertIsNone(unsubscribe.read_token(token))

    def test_expired_token_is_refused(self):
        token = unsubscribe.make_token(self.user.pk, "digest")
        with mock.patch.object(unsubscribe, "MAX_AGE_SECONDS", -1):
            self.assertIsNone(unsubscribe.read_token(token))


@override_settings(EMAIL_UNSUBSCRIBE_BASE_URL="https://app.test")
class UnsubscribeEndpointTests(TestCase):
    def setUp(self):
        self.user = make_user("u@example.com")
        NotificationPreference.objects.create(user=self.user, email_newsletter=True)
        self.client = APIClient()  # no login
        self.url = unsubscribe.unsubscribe_url(self.user, "digest").replace("https://app.test", "")

    def test_get_shows_page_and_changes_nothing(self):
        r = self.client.get(self.url)
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"\xd8\xa5\xd9\x84\xd8\xba\xd8\xa7\xd8\xa1", r.content)  # Arabic present
        self.assertTrue(NotificationPreference.objects.get(user=self.user).email_newsletter)
        self.assertEqual(ConsentRecord.objects.count(), 0)

    def test_one_click_post_without_login_unsubscribes_and_records_consent(self):
        r = self.client.post(self.url, data="List-Unsubscribe=One-Click", content_type="application/x-www-form-urlencoded")
        self.assertEqual(r.status_code, 200)
        self.assertFalse(NotificationPreference.objects.get(user=self.user).email_newsletter)
        rec = ConsentRecord.objects.get()
        self.assertEqual((rec.status, rec.source, rec.user_id), ("withdrawn", "email_one_click", self.user.pk))
        self.assertEqual(rec.purpose.code, "email_digest")

    def test_second_choice_supersedes_the_first(self):
        unsubscribe.record_choice(self.user, "digest", False, "email_one_click")
        unsubscribe.record_choice(self.user, "digest", True, "privacy_center")
        current = ConsentRecord.objects.filter(superseded_at__isnull=True)
        self.assertEqual([c.status for c in current], ["granted"])
        self.assertEqual(ConsentRecord.objects.count(), 2)

    def test_bad_token_is_400_and_changes_nothing(self):
        for method in (self.client.get, self.client.post):
            self.assertEqual(method("/api/v1/notifications/unsubscribe/forged/").status_code, 400)
        self.assertTrue(NotificationPreference.objects.get(user=self.user).email_newsletter)

    def test_deleted_user_gets_same_answer(self):
        url = self.url
        self.user.delete()
        self.assertEqual(self.client.post(url).status_code, 200)

    def test_only_the_token_owner_is_changed(self):
        other = make_user("o@example.com")
        NotificationPreference.objects.create(user=other, email_newsletter=True)
        self.client.post(self.url)
        self.assertTrue(NotificationPreference.objects.get(user=other).email_newsletter)


class HeaderTests(TestCase):
    def setUp(self):
        self.user = make_user("h@example.com")
        NotificationPreference.objects.create(user=self.user, email_newsletter=True)

    def test_headers_have_link_and_one_click_post(self):
        h = unsubscribe.mail_headers(self.user, "digest")
        self.assertTrue(h["List-Unsubscribe"].startswith("<http") and h["List-Unsubscribe"].endswith("/>"))
        self.assertEqual(h["List-Unsubscribe-Post"], "List-Unsubscribe=One-Click")

    @override_settings(**UNLOCKED)
    def test_sent_engagement_mail_carries_headers(self):
        with mock.patch("services.notification_service.get_email_service", side_effect=FileNotFoundError("x")):
            ok = NotificationService.send_email_with_retry(
                "Hi", self.user.email, "<p>x</p>", user=self.user, category="digest", from_outbox=True
            )
        self.assertTrue(ok)
        msg = mail.outbox[0]
        self.assertIn("List-Unsubscribe", msg.extra_headers)
        self.assertEqual(msg.extra_headers["List-Unsubscribe-Post"], "List-Unsubscribe=One-Click")

    @override_settings(**UNLOCKED)
    def test_headers_reach_the_gmail_path(self):
        fake = mock.Mock()
        fake.send_email.return_value = True
        with mock.patch("services.notification_service.get_email_service", return_value=fake):
            NotificationService.send_email_with_retry(
                "Hi", self.user.email, "<p>x</p>", user=self.user, category="digest", from_outbox=True
            )
        self.assertIn("List-Unsubscribe", fake.send_email.call_args.kwargs["headers"])

    def test_gmail_message_contains_the_headers(self):
        from services.email_service import GmailEmailService

        svc = GmailEmailService.__new__(GmailEmailService)
        svc.sender_email = "from@example.com"
        import base64

        raw = svc._create_message("a@example.com", "s", "b", headers={"List-Unsubscribe": "<https://x/>"})["raw"]
        self.assertIn(b"List-Unsubscribe: <https://x/>", base64.urlsafe_b64decode(raw))

    def test_ses_backend_sends_raw_mime_when_the_header_is_set(self):
        from django.core.mail import EmailMessage

        from services.ses_email_backend import SESEmailBackend

        with mock.patch("services.ses_email_backend.boto3.client") as client:
            backend = SESEmailBackend()
            backend.write_log_rows = False
            msg = EmailMessage("s", "b", "f@example.com", ["a@example.com"],
                               headers=unsubscribe.mail_headers(self.user, "digest"))
            self.assertEqual(backend.send_messages([msg]), 1)
        client.return_value.send_raw_email.assert_called_once()
        client.return_value.send_email.assert_not_called()
        self.assertIn(b"List-Unsubscribe-Post: List-Unsubscribe=One-Click",
                      client.return_value.send_raw_email.call_args.kwargs["RawMessage"]["Data"])

    @override_settings(**UNLOCKED)
    def test_opted_out_user_gets_nothing(self):
        unsubscribe.record_choice(self.user, "digest", False, "email_one_click")
        with mock.patch("services.notification_service.get_email_service", side_effect=FileNotFoundError("x")):
            ok = NotificationService.send_email_with_retry(
                "Hi", self.user.email, "<p>x</p>", user=self.user, category="digest", from_outbox=True
            )
        self.assertFalse(ok)
        self.assertEqual(len(mail.outbox), 0)

    @override_settings(**UNLOCKED)
    def test_engagement_mail_without_a_user_is_not_sent(self):
        ok = NotificationService.send_email_with_retry("Hi", "a@example.com", "<p>x</p>", category="digest")
        self.assertFalse(ok)
        self.assertEqual(len(mail.outbox), 0)


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class BlockStillOnTests(TestCase):
    def test_defaults(self):
        from django.conf import settings

        self.assertIs(settings.EMAIL_REMINDERS_MARKETING_BLOCKED, True)
        self.assertIs(settings.EMAIL_UNSUBSCRIBE_LIVE, False)
        self.assertEqual(settings.EMAIL_OUTBOX_DEFAULT_MODE, "draft")

    def test_each_switch_alone_keeps_the_block(self):
        for kw in (dict(EMAIL_REMINDERS_MARKETING_BLOCKED=False), dict(EMAIL_UNSUBSCRIBE_LIVE=True)):
            with self.subTest(kw=kw), override_settings(**kw):
                self.assertTrue(marketing_blocked("digest"))

    def test_blocked_engagement_mail_is_not_even_stored(self):
        user = make_user("b@example.com")
        NotificationPreference.objects.create(user=user, email_newsletter=True)
        ok = NotificationService.send_email_with_retry("Hi", user.email, "<p>x</p>", user=user, category="digest")
        self.assertFalse(ok)
        self.assertEqual(OutboxEmail.objects.count(), 0)
        self.assertEqual(len(mail.outbox), 0)

    def test_transactional_mail_is_not_affected(self):
        user = make_user("c@example.com")
        with mock.patch("services.notification_service.get_email_service", side_effect=FileNotFoundError("x")):
            ok = NotificationService.send_email_with_retry(
                "Hi", user.email, "<p>x</p>", user=user, category="course_completion"
            )
        self.assertTrue(ok)
        self.assertNotIn("List-Unsubscribe", mail.outbox[0].extra_headers)

    def test_release_of_a_queued_row_stays_blocked(self):
        user = make_user("d@example.com")
        row = OutboxEmail.objects.create(
            user=user, category="digest", subject="s", mode="auto", status="queued", idempotency_key="k1"
        )
        self.assertEqual(outbox.release(row.pk), "blocked")
        self.assertEqual(len(mail.outbox), 0)


@override_settings(**UNLOCKED)
class OutboxModeTests(TestCase):
    def setUp(self):
        self.user = make_user("m@example.com")
        NotificationPreference.objects.create(user=self.user, email_newsletter=True, email_promotions=True)
        self.staff = make_user("s1@example.com", is_staff=True, is_superuser=True)
        self.boss = make_user("s2@example.com", is_staff=True, is_superuser=True)
        patcher = mock.patch("services.notification_service.get_email_service", side_effect=FileNotFoundError("x"))
        patcher.start()
        self.addCleanup(patcher.stop)

    def add(self, mode, category="digest", subject="Hello", **kw):
        return outbox.enqueue(self.user, category, subject, "<p>x</p>", mode=mode, **kw)

    def test_engagement_mail_from_the_send_path_lands_in_the_outbox(self):
        with override_settings(EMAIL_OUTBOX_DEFAULT_MODE="auto"):
            ok = NotificationService.send_email_with_retry(
                "Hi", self.user.email, "<p>x</p>", user=self.user, category="digest"
            )
        self.assertFalse(ok)  # not sent now
        row = OutboxEmail.objects.get()
        self.assertEqual((row.mode, row.status), ("auto", "queued"))
        self.assertEqual(len(mail.outbox), 0)

    def test_off_stores_and_sends_nothing(self):
        self.assertIsNone(self.add("off"))
        self.assertEqual(OutboxEmail.objects.count(), 0)

    def test_unknown_default_mode_becomes_draft(self):
        with override_settings(EMAIL_OUTBOX_DEFAULT_MODE="surprise"):
            self.assertEqual(self.add(None).mode, "draft")

    def test_draft_is_never_sent(self):
        row = self.add("draft")
        self.assertEqual(outbox.release(row.pk), "draft")
        self.assertEqual(len(mail.outbox), 0)

    def test_auto_sends_with_headers_and_a_second_release_does_not_double_send(self):
        row = self.add("auto")
        self.assertEqual(outbox.release(row.pk), "sent")
        self.assertEqual(outbox.release(row.pk), "sent")
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("List-Unsubscribe", mail.outbox[0].extra_headers)
        self.assertEqual(EmailLog.objects.filter(template_id__contains=f"outbox:{row.pk}").count(), 1)

    def test_same_key_makes_one_row(self):
        a = self.add("auto", idempotency_key="same")
        b = self.add("auto", idempotency_key="same")
        self.assertEqual(a.pk, b.pk)
        self.assertEqual(OutboxEmail.objects.count(), 1)

    def test_auto_is_never_allowed_for_forbidden_categories(self):
        for cat in ("money_receipt", "dispute_update", "complaint_reply", "legal_notice", "sponsor_offer", "refund_status"):
            with self.subTest(cat=cat):
                self.assertEqual(outbox.resolve_mode(cat, "auto"), "approve_each")
                row = self.add("auto", category=cat, subject=cat)
                self.assertEqual((row.mode, row.status), ("approve_each", "pending_approval"))
                self.assertEqual(outbox.release(row.pk), "pending_approval")
        self.assertEqual(len(mail.outbox), 0)

    def test_forced_queued_forbidden_row_is_still_not_sent(self):
        row = OutboxEmail.objects.create(
            user=self.user, category="legal_notice", subject="s", mode="auto", status="queued", idempotency_key="f"
        )
        self.assertEqual(outbox.release(row.pk), "queued")
        self.assertEqual(len(mail.outbox), 0)

    def test_approve_each_needs_approval_and_no_self_approval(self):
        row = self.add("approve_each", requested_by=self.staff)
        self.assertIsNotNone(row.approval_id)
        self.assertEqual(outbox.release(row.pk), "pending_approval")
        with self.assertRaises(PermissionDenied):
            approvals.decide(row.approval, self.staff, True)
        self.assertEqual(outbox.release(row.pk), "pending_approval")
        approvals.decide(row.approval, self.boss, True)
        self.assertEqual(outbox.release(row.pk), "sent")
        self.assertEqual(len(mail.outbox), 1)
        row.approval.refresh_from_db()
        self.assertEqual(row.approval.status, "executed")

    def test_rejected_request_never_sends(self):
        row = self.add("approve_each", requested_by=self.staff)
        approvals.decide(row.approval, self.boss, False)
        self.assertEqual(outbox.release(row.pk), "pending_approval")
        self.assertEqual(len(mail.outbox), 0)

    def test_approve_each_from_a_task_waits_for_submit(self):
        row = self.add("approve_each")
        self.assertIsNone(row.approval_id)
        self.assertEqual(outbox.release(row.pk), "pending_approval")

    def test_approve_batch_is_one_request_for_all_rows(self):
        rows = [self.add("approve_batch", subject=f"s{i}") for i in range(3)]
        req = outbox.submit_for_approval(rows, self.staff)
        self.assertEqual(req.payload["outbox_ids"], [r.pk for r in rows])
        self.assertEqual(outbox.release_ready(), {"pending_approval": 3})
        approvals.decide(req, self.boss, True)
        self.assertEqual(outbox.release_ready(), {"sent": 3})
        self.assertEqual(len(mail.outbox), 3)
        req.refresh_from_db()
        self.assertEqual(req.status, "executed")

    def test_opt_out_after_approval_still_stops_the_mail(self):
        row = self.add("approve_each", requested_by=self.staff)
        approvals.decide(row.approval, self.boss, True)
        unsubscribe.record_choice(self.user, "digest", False, "email_one_click")
        self.assertEqual(outbox.release(row.pk), "failed")
        self.assertEqual(len(mail.outbox), 0)
