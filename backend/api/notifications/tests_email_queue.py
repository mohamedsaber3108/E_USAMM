"""Queue routing: every mail-sending job goes on rq queue "email". No Redis is used."""

from collections import Counter
from datetime import timedelta
from io import StringIO
from unittest import mock

from django.conf import settings
from django.core.management import call_command
from django.core import mail
from django.test import TestCase, override_settings
from django.utils import timezone

from api.core.models import PlatformSettings
from api.courses.models import Course, CourseCategory, CourseEnrollment, Domain
from api.notifications.models import EmailLog
from api.users.models import User

PW = "Str0ng-Test-Pass!42"


class FakeQueues:
    """Stands in for django_rq.get_queue and remembers which jobs went where."""

    def __init__(self):
        self.jobs = {}  # queue name -> list of function names

    def get_queue(self, name="default"):
        q = mock.Mock()
        q.enqueue.side_effect = lambda fn, *a, **k: self.jobs.setdefault(name, []).append(fn.__name__)
        return q


class QueueRoutingTests(TestCase):
    def setUp(self):
        self.fake = FakeQueues()
        patcher = mock.patch("django_rq.get_queue", side_effect=self.fake.get_queue)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_email_queue_is_configured(self):
        self.assertIn("email", settings.RQ_QUEUES)
        self.assertIn("default", settings.RQ_QUEUES)

    def test_completion_email_goes_to_email_queue_and_notification_stays_default(self):
        domain = Domain.objects.create(name="Tech", slug="tech", icon="x")
        cat = CourseCategory.objects.create(name="Prog", slug="prog", domain=domain)
        teacher = User.objects.create_user(email="t@t.com", password=PW)
        learner = User.objects.create_user(email="l@t.com", password=PW)
        course = Course.objects.create(
            title="C", slug="c", description="d", category=cat, difficulty="beginner",
            duration_hours=1, instructor=teacher, status="published",
        )
        enrollment = CourseEnrollment.objects.create(user=learner, course=course)
        self.fake.jobs.clear()
        enrollment.status = "completed"
        enrollment.completed_at = timezone.now()
        enrollment.save()
        self.assertEqual(self.fake.jobs.get("email"), ["send_course_completion_email"])
        self.assertNotIn("send_course_completion_email", self.fake.jobs.get("default", []))
        self.assertIn("create_notification", self.fake.jobs.get("default", []))

    def test_scheduled_mail_scans_enqueue_only_on_email_queue(self):
        from tasks import notification_tasks as nt

        ps = PlatformSettings.load()
        ps.email_automation_enabled = True
        ps.save()
        user = User.objects.create_user(email="a@t.com", password=PW)
        User.objects.filter(pk=user.pk).update(last_login=timezone.now())
        with override_settings(EMAIL_REMINDERS_MARKETING_BLOCKED=False, EMAIL_UNSUBSCRIBE_LIVE=True):
            nt.scheduled_weekly_digest()
        self.assertEqual(self.fake.jobs, {"email": ["send_daily_digest"]})

    def test_admin_reengagement_action_uses_email_queue(self):
        from api.users.admin import UserAdmin

        user = User.objects.create_user(email="b@t.com", password=PW)
        User.objects.filter(pk=user.pk).update(last_login=timezone.now() - timedelta(days=10))
        admin = UserAdmin.__new__(UserAdmin)
        admin.message_user = mock.Mock()
        UserAdmin.send_reengagement(admin, mock.Mock(), User.objects.filter(pk=user.pk))
        self.assertEqual(self.fake.jobs, {"email": ["send_reengagement_email"]})


class RequeueTests(TestCase):
    def run_cmd(self, *args):
        jobs = {
            "a": mock.Mock(func_name="tasks.notification_tasks.send_course_completion_email"),
            "b": mock.Mock(func_name="tasks.notification_tasks.create_notification"),
            "c": mock.Mock(func_name="api.core.tasks.send_email_in_background"),
            "d": mock.Mock(func_name="translate_course"),
        }
        for k, j in jobs.items():
            j.id = k
        source = mock.Mock(job_ids=list(jobs), connection=object())
        source.name = "default"
        target = mock.Mock()
        target.name = "email"
        queues = {"default": source, "email": target}
        out = StringIO()
        with mock.patch("django_rq.get_queue", side_effect=lambda n: queues[n]), \
                mock.patch("rq.job.Job.fetch", side_effect=lambda jid, connection=None: jobs[jid]):
            call_command("requeue_email_jobs", *args, stdout=out)
        return out.getvalue(), source, target, jobs

    def test_dry_run_moves_nothing(self):
        text, source, target, _ = self.run_cmd()
        self.assertIn("DRY-RUN", text)
        self.assertIn("RESULT|email_jobs_found=2|moved=0|failed=0|missing=0", text)
        self.assertIn("STAYS_ON_DEFAULT|function=tasks.notification_tasks.create_notification|count=1", text)
        source.remove.assert_not_called()
        target.enqueue_job.assert_not_called()

    def test_confirm_moves_only_email_jobs(self):
        text, source, target, jobs = self.run_cmd("--confirm")
        self.assertIn("RESULT|email_jobs_found=2|moved=2|failed=0|missing=0", text)
        self.assertEqual(source.remove.call_count, 2)
        moved = {c.args[0].id for c in target.enqueue_job.call_args_list}
        self.assertEqual(moved, {"a", "c"})
        self.assertEqual(jobs["a"].origin, "email")
        self.assertNotIn("@", text)


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class OldQueuedJobTests(TestCase):
    def test_old_style_completion_job_runs_under_new_code_and_falls_back_to_ses(self):
        from api.courses.models import Course, CourseCategory, Domain
        from tasks.notification_tasks import send_course_completion_email

        domain = Domain.objects.create(name="Tech", slug="tech", icon="x")
        cat = CourseCategory.objects.create(name="Prog", slug="prog", domain=domain)
        teacher = User.objects.create_user(email="t@t.com", password=PW)
        learner = User.objects.create_user(email="l@t.com", password=PW)
        course = Course.objects.create(
            title="C", slug="c", description="d", category=cat, difficulty="beginner",
            duration_hours=1, instructor=teacher, status="published",
        )
        # Same call shape the old signal queued: keyword arguments only.
        with mock.patch("services.notification_service.get_email_service", side_effect=FileNotFoundError("no token")), \
                mock.patch("django_rq.get_queue"):
            result = send_course_completion_email(user_id=learner.id, course_id=course.id)
        self.assertEqual(result, {"success": True, "sent": True})
        self.assertEqual(len(mail.outbox), 1)
        row = EmailLog.objects.get()
        self.assertEqual((row.status, row.error_message), ("sent", "via=django_mail"))

    def test_old_queued_streak_job_is_blocked_under_new_code(self):
        from tasks.notification_tasks import send_streak_reminder

        user = User.objects.create_user(email="s@t.com", password=PW)
        result = send_streak_reminder(user.id)
        self.assertEqual(result, {"success": True, "sent": False, "blocked": True})
        self.assertEqual(len(mail.outbox), 0)


class SesBackendTests(TestCase):
    def backend(self, error=None):
        from services.ses_email_backend import SESEmailBackend

        with mock.patch("boto3.client") as client:
            backend = SESEmailBackend()
        if error:
            backend.client.send_email.side_effect = error
        return backend

    def message(self):
        from django.core.mail import EmailMessage

        return EmailMessage("Hi", "body", "from@example.com", ["a@example.com"])

    def test_failure_logs_class_and_aws_code_only_and_writes_a_failed_row(self):
        from botocore.exceptions import ClientError

        err = ClientError({"Error": {"Code": "UnrecognizedClientException", "Message": "bad a@example.com"}}, "SendEmail")
        with self.assertLogs("services.ses_email_backend", "ERROR") as cm:
            with self.assertRaises(ClientError):
                self.backend(err).send_messages([self.message()])
        text = "\n".join(cm.output)
        self.assertIn("ClientError code=UnrecognizedClientException", text)
        self.assertNotIn("a@example.com", text)
        row = EmailLog.objects.get()
        self.assertEqual((row.status, row.template_id), ("failed", "ses_backend"))
        self.assertNotIn("bad", row.error_message)

    def test_monitor_counts_ses_failures(self):
        from botocore.exceptions import ClientError

        err = ClientError({"Error": {"Code": "X", "Message": "m"}}, "SendEmail")
        backend = self.backend(err)
        for _ in range(3):
            with self.assertRaises(ClientError):
                backend.send_messages([self.message()])
        out = StringIO()
        with override_settings(EMAIL_FAILURE_ALERT_TO=""):
            call_command("email_failure_monitor", stdout=out)
        self.assertIn("status=alerted|total=3|failed=3", out.getvalue())

    def test_fallback_send_is_counted_once(self):
        from api.notifications import email_health

        EmailLog.objects.create(email_type="transactional", subject="s", recipient_email="x@t.com",
                                status="sent", template_id="gmail_path:t", error_message="via=django_mail")
        EmailLog.objects.create(email_type="transactional", subject="s", recipient_email="x@t.com",
                                status="sent", template_id="ses_backend")
        # Fallback mail: one gmail_path row. A direct SES send: one ses_backend row.
        self.assertEqual(email_health.window_stats(), (2, 0))


class QueueReportTests(TestCase):
    def test_report_prints_counts_and_function_names_only(self):
        queue = mock.Mock(count=3, job_ids=["j1", "j2", "j3"], connection=object())
        registry = mock.Mock(count=1)
        registry.get_job_ids.return_value = ["f1"]
        out = StringIO()
        with mock.patch("django_rq.get_queue", return_value=queue), \
                mock.patch("rq.registry.FailedJobRegistry", return_value=registry), \
                mock.patch("rq.registry.ScheduledJobRegistry", return_value=mock.Mock(count=0, get_job_ids=lambda: [])), \
                mock.patch(
                    "api.core.management.commands.rq_queue_report._func_names",
                    side_effect=lambda ids, conn: Counter({"tasks.x": len(list(ids))}) if ids else Counter(),
                ):
            call_command("rq_queue_report", "--queue", "email", stdout=out)
        text = out.getvalue()
        self.assertIn("QUEUE|name=email|queued=3|failed=1|scheduled=0", text)
        self.assertIn("JOBS|queue=email|state=queued|function=tasks.x|count=3", text)
        self.assertIn("JOBS|queue=email|state=failed|function=tasks.x|count=1", text)
        queue.enqueue.assert_not_called()
