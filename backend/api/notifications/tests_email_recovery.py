"""Email recovery tools: failure logging, report, resend (dry-run default), monitor."""

from datetime import timedelta
from io import StringIO
from unittest import mock

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.management import call_command
from django.db import connection
from django.test import TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from api.admin_ai.models import AdminNotification
from api.courses.models import Course, CourseCategory, CourseEnrollment, Domain
from api.notifications.models import EmailLog, Notification, NotificationPreference
from services.notification_service import NotificationService

User = get_user_model()
PW = "Str0ng-Test-Pass!42"


def run(name, *args):
    out = StringIO()
    call_command(name, *args, stdout=out)
    return out.getvalue()


class _Fake:
    def __init__(self, result=True, boom=None):
        self.result, self.boom = result, boom

    def send_email(self, **kwargs):
        if self.boom:
            raise self.boom
        return self.result


class SendPathLogsTests(TestCase):
    def send(self, fake, **kw):
        with mock.patch("services.notification_service.get_email_service", return_value=fake), \
                mock.patch("services.notification_service.time.sleep"):
            return NotificationService.send_email_with_retry("Hi", "a@example.com", "<p>x</p>", max_retries=2, **kw)

    def test_success_writes_sent_row(self):
        self.assertTrue(self.send(_Fake()))
        row = EmailLog.objects.get()
        self.assertEqual((row.status, row.template_id), ("sent", "gmail_path"))

    def test_final_failure_writes_one_failed_row_without_address_in_error(self):
        self.assertFalse(self.send(_Fake(result=False), tag="x"))
        row = EmailLog.objects.get()
        self.assertEqual((row.status, row.template_id), ("failed", "gmail_path:x"))
        self.assertIn("Email service returned False", row.error_message)
        self.assertNotIn("a@example.com", row.error_message)

    def test_missing_token_file_is_a_logged_failure_not_a_crash(self):
        with mock.patch("services.notification_service.get_email_service", side_effect=FileNotFoundError("no token")), \
                mock.patch("services.notification_service.time.sleep"):
            ok = NotificationService.send_email_with_retry("Hi", "a@example.com", "<p>x</p>", max_retries=2)
        self.assertFalse(ok)
        self.assertEqual(EmailLog.objects.get().status, "failed")


class Base(TestCase):
    def setUp(self):
        domain = Domain.objects.create(name="Tech", slug="tech", icon="x")
        self.cat = CourseCategory.objects.create(name="Prog", slug="prog", domain=domain)
        self.teacher = User.objects.create_user(email="t@t.com", password=PW)
        self.n = 0

    def learner(self, **profile):
        self.n += 1
        u = User.objects.create_user(email=f"l{self.n}@t.com", password=PW)
        values = {"age_confirmed_at": timezone.now(), "email_notifications": True}
        values.update(profile)
        for k, v in values.items():
            setattr(u.profile, k, v)
        u.profile.save()
        return u

    def completion(self, user, days_ago=5):
        self.n += 1
        c = Course.objects.create(
            title=f"C{self.n}", slug=f"c{self.n}", description="d", category=self.cat,
            difficulty="beginner", duration_hours=1, instructor=self.teacher, status="published",
        )
        e = CourseEnrollment.objects.create(user=user, course=c)
        # queryset update: no post_save signal, so nothing is queued
        CourseEnrollment.objects.filter(pk=e.pk).update(
            status="completed", completed_at=timezone.now() - timedelta(days=days_ago)
        )
        return c


class ReportTests(Base):
    def test_counts_by_type_and_makes_no_writes(self):
        u = self.learner()
        self.completion(u)
        Notification.objects.create(user=u, notif_type="streak", title="t", body="b")
        Notification.objects.create(user=u, notif_type="achievement", title="t", body="b", email_sent=True)
        EmailLog.objects.create(user=u, email_type="transactional", subject="s", recipient_email="x@t.com",
                                status="failed", template_id="gmail_path")
        with CaptureQueriesContext(connection) as ctx:
            text = run("email_failure_report")
        writes = [q["sql"] for q in ctx.captured_queries
                  if q["sql"].lstrip().upper().startswith(("INSERT", "UPDATE", "DELETE"))]
        self.assertEqual(writes, [])
        self.assertIn("SUMMARY|type=notification:streak|", text)
        self.assertIn("|failed=1|of=1|users=1|", text.split("type=notification:streak")[1].splitlines()[0])
        self.assertIn("SUMMARY|type=course_completion|", text)
        self.assertIn("failed=1|users=1", text.split("type=course_completion")[1].splitlines()[0])
        self.assertIn("SUMMARY|type=emaillog:transactional|status=failed|count=1", text)
        self.assertIn("SUMMARY|type=receipt|no receipt email exists", text)
        self.assertIn("not affected", text)
        self.assertNotIn("@", text)

    def test_empty_log_says_cannot_count(self):
        self.assertIn("no log, cannot count", run("email_failure_report"))

    def test_since_excludes_old_rows(self):
        u = self.learner()
        self.completion(u, days_ago=90)
        text = run("email_failure_report", "--since", "30")
        self.assertIn("type=course_completion|source=CourseEnrollment completed, no sent EmailLog|failed=0", text)


class ResendTests(Base):
    def patch_send(self, result=True):
        return mock.patch("services.notification_service.get_email_service", return_value=_Fake(result))

    def test_dry_run_is_default_and_sends_nothing(self):
        u = self.learner()
        self.completion(u)
        with mock.patch("tasks.notification_tasks.send_course_completion_email") as send:
            text = run("resend_critical_emails")
        send.assert_not_called()
        self.assertIn("DRY-RUN", text)
        self.assertIn("will_send=1", text)
        self.assertEqual(EmailLog.objects.count(), 0)

    def test_not_affected_types_are_named_and_never_sent(self):
        u = self.learner()
        self.completion(u)
        for t, words in (("verification", "not affected"), ("password_reset", "not affected"),
                         ("receipt", "no receipt email exists")):
            with mock.patch("tasks.notification_tasks.send_course_completion_email") as send:
                text = run("resend_critical_emails", "--type", t, "--confirm")
            send.assert_not_called()
            self.assertIn(words, text)

    def test_confirm_sends_once_per_user_and_writes_audit_row(self):
        u = self.learner()
        self.completion(u, days_ago=9)
        self.completion(u, days_ago=2)
        with self.patch_send():
            text = run("resend_critical_emails", "--confirm")
        self.assertIn("sent=1|failed=0", text)
        self.assertIn("older_completion_same_user", text)
        self.assertEqual(EmailLog.objects.filter(status="sent", user=u).count(), 1)
        # second run: nothing left to send for that course
        with self.patch_send():
            text2 = run("resend_critical_emails", "--confirm")
        self.assertIn("sent=0", text2)
        self.assertIn("already_got_a_later_completion_mail", text2)
        self.assertEqual(EmailLog.objects.filter(status="sent", user=u).count(), 1)

    def test_skips_inactive_unsubscribed_and_under_18_gate(self):
        inactive = self.learner()
        User.objects.filter(pk=inactive.pk).update(is_active=False)
        unsub = self.learner()
        NotificationPreference.objects.create(user=unsub, email_course_updates=False)
        optout = self.learner(email_notifications=False)
        nogate = self.learner(age_confirmed_at=None)
        for u in (inactive, unsub, optout, nogate):
            self.completion(u)
        with self.patch_send():
            text = run("resend_critical_emails", "--confirm")
        self.assertIn("will_send=0", text)
        for reason in ("inactive", "unsubscribed", "no_18_plus_confirmation"):
            self.assertIn(reason, text)
        self.assertEqual(EmailLog.objects.count(), 0)

    def test_limit(self):
        for _ in range(3):
            self.completion(self.learner())
        with self.patch_send():
            text = run("resend_critical_emails", "--confirm", "--limit", "2")
        self.assertIn("sent=2", text)

    def test_failed_send_is_logged_failed(self):
        self.completion(self.learner())
        with self.patch_send(result=False), mock.patch("services.notification_service.time.sleep"):
            text = run("resend_critical_emails", "--confirm")
        self.assertIn("sent=0|failed=1", text)
        self.assertEqual(EmailLog.objects.filter(status="failed").count(), 1)

    def test_reminders_are_never_selected(self):
        u = self.learner()
        for kind in ("streak", "reminder", "promotion"):
            Notification.objects.create(user=u, notif_type=kind, title="t", body="b")
        with mock.patch("tasks.notification_tasks.send_course_completion_email") as send, \
                mock.patch("services.notification_service.NotificationService.send_email_with_retry") as raw:
            text = run("resend_critical_emails", "--confirm")
        send.assert_not_called()
        raw.assert_not_called()
        self.assertIn("found=0|will_send=0", text)


def _log(status, n, minutes_ago=5):
    for _ in range(n):
        row = EmailLog.objects.create(email_type="transactional", subject="s", recipient_email="x@t.com",
                                      status=status, template_id="gmail_path")
        EmailLog.objects.filter(pk=row.pk).update(created_at=timezone.now() - timedelta(minutes=minutes_ago))


@override_settings(EMAIL_FAILURE_ALERT_TO="owner@example.com", EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class MonitorTests(TestCase):
    def test_below_ten_sends_no_alert(self):
        _log("failed", 5)
        self.assertIn("status=below_threshold", run("email_failure_monitor"))
        self.assertEqual(AdminNotification.objects.count(), 0)

    def test_rate_at_or_below_five_percent_no_alert(self):
        _log("sent", 19)
        _log("failed", 1)  # exactly 5%
        self.assertIn("status=below_threshold", run("email_failure_monitor"))

    def test_alert_creates_inbox_row_and_one_mail_then_dedupes(self):
        _log("sent", 8)
        _log("failed", 4)
        self.assertIn("status=alerted|total=12|failed=4", run("email_failure_monitor"))
        self.assertEqual(AdminNotification.objects.filter(category="email", severity="critical").count(), 1)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["owner@example.com"])
        self.assertIn("status=deduped", run("email_failure_monitor"))
        self.assertEqual(len(mail.outbox), 1)

    def test_old_rows_outside_the_hour_are_ignored(self):
        _log("failed", 12, minutes_ago=120)
        self.assertIn("total=0", run("email_failure_monitor"))

    def test_alerts_again_after_an_hour(self):
        _log("failed", 12)
        run("email_failure_monitor")
        AdminNotification.objects.update(last_seen_at=timezone.now() - timedelta(minutes=61))
        self.assertIn("status=alerted", run("email_failure_monitor"))

    @override_settings(EMAIL_FAILURE_MONITOR_ENABLED=False)
    def test_kill_switch(self):
        _log("failed", 12)
        self.assertIn("status=disabled", run("email_failure_monitor"))
        self.assertEqual(AdminNotification.objects.count(), 0)
        self.assertEqual(len(mail.outbox), 0)

    @override_settings(EMAIL_FAILURE_ALERT_TO="")
    def test_no_owner_address_still_makes_inbox_row(self):
        _log("failed", 12)
        self.assertIn("status=alerted", run("email_failure_monitor"))
        self.assertEqual(len(mail.outbox), 0)
        self.assertEqual(AdminNotification.objects.count(), 1)
