from datetime import timedelta, timezone as dt_timezone
from io import StringIO
from unittest import mock

from django.core.management import call_command
from django.db import connection
from django.test import TestCase
from django.utils import timezone

from api.core.models import SyntheticCheckRun


def _run(*args):
    out = StringIO()
    call_command("release_watch", *args, stdout=out)
    return out.getvalue()


def _row(name, ok, detail="", age_hours=0):
    row = SyntheticCheckRun.objects.create(check_name=name, ok=ok, detail=detail)
    if age_hours:
        # update() is blocked on this model, so move the timestamp with the base queryset.
        with connection.cursor() as cur:
            cur.execute(
                f"UPDATE {SyntheticCheckRun._meta.db_table} SET created_at = %s WHERE id = %s",
                [timezone.now() - timedelta(hours=age_hours), row.pk],
            )
    return row


class ReleaseWatchTests(TestCase):
    def test_counts_failures_per_check_in_window(self):
        _row("health", False, "SECRETDETAIL")
        _row("health", False)
        _row("courses", False)
        _row("courses", True)
        _row("legal", False, age_hours=30)
        with mock.patch("api.core.management.commands.release_watch.failed_rq_jobs", return_value=3):
            out = _run()
        self.assertIn("failed_rq_jobs=3", out)
        self.assertIn("synthetic_failures check=health count=2", out)
        self.assertIn("synthetic_failures check=courses count=1", out)
        self.assertNotIn("legal", out)
        self.assertIn("synthetic_failures_total=3", out)

    def test_hours_option_widens_window(self):
        _row("legal", False, age_hours=30)
        with mock.patch("api.core.management.commands.release_watch.failed_rq_jobs", return_value=0):
            out = _run("--hours", "48")
        self.assertIn("synthetic_failures check=legal count=1", out)

    def test_no_detail_or_secret_in_output(self):
        _row("health", False, "password=hunter2 token=abc")
        with mock.patch("api.core.management.commands.release_watch.failed_rq_jobs", return_value=0):
            out = _run()
        self.assertNotIn("hunter2", out)
        self.assertNotIn("token", out)

    def test_counting_loop_with_naive_ended_at(self):
        now = timezone.now()
        naive_new = (now - timedelta(hours=1)).astimezone(dt_timezone.utc).replace(tzinfo=None)
        naive_old = (now - timedelta(hours=30)).astimezone(dt_timezone.utc).replace(tzinfo=None)
        jobs = [
            mock.Mock(ended_at=naive_new),
            mock.Mock(ended_at=naive_old),
            mock.Mock(ended_at=None),
            None,
        ]
        queue = mock.Mock()
        queue.failed_job_registry.get_job_ids.return_value = ["a", "b", "c", "d"]
        with mock.patch("django_rq.get_queue", return_value=queue), mock.patch(
            "rq.job.Job.fetch_many", return_value=jobs
        ):
            out = _run()
        self.assertIn("failed_rq_jobs=1", out)

    def test_alert_when_failed_jobs_over_limit(self):
        with mock.patch("api.core.management.commands.release_watch.failed_rq_jobs", return_value=6):
            with self.assertRaises(SystemExit) as ctx:
                out = StringIO()
                call_command("release_watch", stdout=out)
        self.assertEqual(ctx.exception.code, 2)

    def test_alert_text_and_custom_limits(self):
        _row("health", False)
        _row("health", False)
        out = StringIO()
        with mock.patch("api.core.management.commands.release_watch.failed_rq_jobs", return_value=0):
            with self.assertRaises(SystemExit):
                call_command("release_watch", "--max-synthetic-failures", "1", stdout=out)
        self.assertIn("ALERT synthetic_failures_total 2 > 1", out.getvalue())
        self.assertIn("watch_result=BREACH", out.getvalue())

    def test_at_limit_is_ok(self):
        with mock.patch("api.core.management.commands.release_watch.failed_rq_jobs", return_value=5):
            out = _run()
        self.assertIn("watch_result=OK", out)

    def test_redis_unavailable_is_not_a_breach(self):
        with mock.patch("api.core.management.commands.release_watch.failed_rq_jobs", return_value=None):
            out = _run()
        self.assertIn("watch_result=OK", out)

    def test_redis_down_prints_unavailable(self):
        _row("health", False)
        with mock.patch("django_rq.get_queue", side_effect=ConnectionError("redis://:pw123@host:6379")):
            out = _run()
        self.assertIn("failed_rq_jobs=unavailable", out)
        self.assertNotIn("pw123", out)
        self.assertIn("synthetic_failures_total=1", out)
