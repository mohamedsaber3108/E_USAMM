"""R3: allowlist block, one failure per mail, safe requeue. No Redis, no network."""

from io import StringIO
from unittest import mock

from django.core import mail
from django.core.management import call_command
from django.test import TestCase, override_settings

from api.notifications.models import EmailLog, Notification
from api.users.models import User
from services.notification_service import NotificationService

PW = "Str0ng-Test-Pass!42"
LOCMEM = "django.core.mail.backends.locmem.EmailBackend"


@override_settings(EMAIL_BACKEND=LOCMEM)
class AllowlistTests(TestCase):
    def test_unmapped_notification_type_system_is_blocked(self):
        user = User.objects.create_user(email="u@t.com", password=PW)
        for kind in ("system", "course", "social", "reminder", "promotion", "streak"):
            n = Notification.objects.create(user=user, notif_type=kind, title="t", body="b")
            with mock.patch("services.notification_service.get_email_service") as svc:
                self.assertFalse(NotificationService.send_notification_email(user, n))
            svc.assert_not_called()
        self.assertEqual(len(mail.outbox), 0)
        self.assertEqual(EmailLog.objects.count(), 0)

    def test_background_job_without_category_and_unknown_subject_is_blocked(self):
        from api.core.tasks import send_email_in_background

        self.assertEqual(send_email_in_background("Weekly news", "<p>x</p>", ["a@example.com"]), 0)
        self.assertEqual(send_email_in_background("Hi", "<p>x</p>", ["a@example.com"], category=""), 0)
        self.assertEqual(send_email_in_background("Hi", "<p>x</p>", ["a@example.com"], category="digest"), 0)
        self.assertEqual(len(mail.outbox), 0)

    def test_background_job_allowed_category_and_legacy_known_subject_send(self):
        from api.core.tasks import send_email_in_background

        self.assertEqual(
            send_email_in_background("Hi", "<p>x</p>", ["a@example.com"], category="achievement"), 1
        )
        # Old queued job: no category, subject is a known transactional one.
        self.assertEqual(send_email_in_background("Course Completed!", "<p>x</p>", ["a@example.com"]), 1)
        self.assertEqual(len(mail.outbox), 2)

    def test_engine_passes_category_to_the_job(self):
        from api.core.engines.notifications import NotificationEngine

        user = User.objects.create_user(email="e@t.com", password=PW)
        with mock.patch("api.core.tasks.send_email_in_background") as task:
            NotificationEngine()._handle_event(
                user=user, event_type="course.completed", course_title="C"
            )
        self.assertEqual(task.delay.call_args.kwargs["category"], "course_completion")

    def test_password_reset_still_sends(self):
        user = User.objects.create_user(email="p@t.com", password=PW)
        self.assertTrue(user.send_password_reset_link(base_url="https://example.com"))
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].subject, "Reset your E-USAM password")

    def test_scheduled_scans_skip_while_blocked(self):
        from tasks import notification_tasks as nt
        from api.core.models import PlatformSettings

        ps = PlatformSettings.load()
        ps.email_automation_enabled = True
        ps.save()
        with mock.patch("django_rq.get_queue") as q:
            for scan in (nt.scheduled_streak_warnings, nt.scheduled_weekly_digest, nt.scheduled_reengagement_scan):
                self.assertEqual(scan(), {"sent": 0, "blocked": True})
        q.assert_not_called()

    def test_streak_and_digest_check_block_before_user_lookup(self):
        from tasks import notification_tasks as nt

        with mock.patch("api.users.models.User.objects") as users:
            self.assertEqual(nt.send_streak_reminder(1)["sent"], False)
            self.assertEqual(nt.send_daily_digest(1)["sent"], False)
        users.get.assert_not_called()


@override_settings(EMAIL_BACKEND=LOCMEM)
class OneFailureCountsOnceTests(TestCase):
    def test_gmail_path_three_attempts_is_one_failure(self):
        class Boom:
            def send_email(self, **kw):
                raise RuntimeError("x")

        with mock.patch("services.notification_service.get_email_service", return_value=Boom()), \
                mock.patch("services.notification_service.time.sleep"):
            ok = NotificationService.send_email_with_retry(
                "Hi", "a@example.com", "<p>x</p>", max_retries=3, category="transactional"
            )
        self.assertFalse(ok)
        self.assertEqual(EmailLog.objects.filter(status="failed").count(), 1)

    def test_ses_fallback_three_attempts_is_one_failure_row(self):
        from services.ses_email_backend import SESEmailBackend

        with mock.patch("boto3.client") as client:
            client.return_value.send_email.side_effect = RuntimeError("x")
            with override_settings(EMAIL_BACKEND="services.ses_email_backend.SESEmailBackend"), \
                    mock.patch("services.notification_service.get_email_service", side_effect=FileNotFoundError("n")), \
                    mock.patch("services.notification_service.time.sleep"):
                ok = NotificationService.send_email_with_retry(
                    "Hi", "a@example.com", "<p>x</p>", max_retries=3, category="transactional"
                )
        self.assertFalse(ok)
        self.assertEqual(client.return_value.send_email.call_count, 3)  # 3 attempts
        self.assertEqual(EmailLog.objects.count(), 1)
        self.assertEqual(EmailLog.objects.get().status, "failed")
        out = StringIO()
        with override_settings(EMAIL_FAILURE_ALERT_TO=""):
            call_command("email_failure_monitor", stdout=out)
        self.assertIn("total=1|failed=1", out.getvalue())

    def test_ses_fallback_success_writes_one_sent_row(self):
        with mock.patch("boto3.client"):
            with override_settings(EMAIL_BACKEND="services.ses_email_backend.SESEmailBackend"), \
                    mock.patch("services.notification_service.get_email_service", side_effect=FileNotFoundError("n")):
                ok = NotificationService.send_email_with_retry(
                    "Hi", "a@example.com", "<p>x</p>", category="transactional"
                )
        self.assertTrue(ok)
        self.assertEqual(EmailLog.objects.count(), 1)


class RequeueMissingJobTests(TestCase):
    def test_missing_job_hash_is_counted_and_real_job_moves_enqueue_first(self):
        from rq.job import Job

        calls = []
        conn = mock.Mock()
        conn.hgetall.return_value = {}  # a real Job.fetch on an empty hash raises NoSuchJobError
        real_job = mock.Mock(func_name="api.core.tasks.send_email_in_background", id="ok")
        real_job.origin = "default"
        source = mock.Mock(job_ids=["gone", "ok"], connection=conn)
        source.name = "default"
        source.remove.side_effect = lambda j: calls.append("remove")
        target = mock.Mock()
        target.name = "email"
        target.enqueue_job.side_effect = lambda j: calls.append("enqueue")
        queues = {"default": source, "email": target}
        real_fetch = Job.fetch

        def fetch(jid, connection=None):
            return real_job if jid == "ok" else real_fetch(jid, connection=connection)

        out = StringIO()
        with mock.patch("django_rq.get_queue", side_effect=lambda n: queues[n]), \
                mock.patch("rq.job.Job.fetch", side_effect=fetch):
            call_command("requeue_email_jobs", "--confirm", stdout=out)
        self.assertIn("moved=1|failed=0|missing=1", out.getvalue())
        self.assertEqual(calls, ["enqueue", "remove"])

    def test_enqueue_failure_keeps_job_on_default(self):
        job = mock.Mock(func_name="api.core.tasks.send_email_in_background", id="j")
        source = mock.Mock(job_ids=["j"], connection=object())
        source.name = "default"
        target = mock.Mock()
        target.name = "email"
        target.enqueue_job.side_effect = RuntimeError("redis down")
        queues = {"default": source, "email": target}
        out = StringIO()
        with mock.patch("django_rq.get_queue", side_effect=lambda n: queues[n]), \
                mock.patch("rq.job.Job.fetch", return_value=job):
            call_command("requeue_email_jobs", "--confirm", stdout=out)
        source.remove.assert_not_called()
        self.assertIn("moved=0|failed=1|missing=0", out.getvalue())
