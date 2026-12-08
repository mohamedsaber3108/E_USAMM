"""Move queued email-sending jobs from rq queue "default" to queue "email".

Dry-run unless --confirm. Needed once, because jobs enqueued before the queue split
sit on "default". After the move, the default worker can restart without running them.

Usage: manage.py requeue_email_jobs [--confirm] [--limit N]

Only the functions in EMAIL_JOB_FUNCTIONS move. Everything else (create_notification,
translate_course, imports, AI jobs) stays. Only function names and counts are printed.
A lock stops two --confirm runs at the same time.
"""

from collections import Counter

from django.core.cache import cache
from django.core.management.base import BaseCommand, CommandError
from rq.exceptions import NoSuchJobError

EMAIL_JOB_FUNCTIONS = frozenset(
    {
        "tasks.notification_tasks.send_course_completion_email",
        "tasks.notification_tasks.send_streak_reminder",
        "tasks.notification_tasks.send_daily_digest",
        "tasks.notification_tasks.send_reengagement_email",
        "tasks.notification_tasks.send_new_course_announcement",
        "api.core.tasks.send_email_in_background",
    }
)
LOCK_KEY = "requeue_email_jobs_run_lock"
LOCK_TTL = 15 * 60


class Command(BaseCommand):
    help = "Move email-sending jobs from the default queue to the email queue. Dry-run unless --confirm."

    def add_arguments(self, parser):
        parser.add_argument("--confirm", action="store_true", help="really move (default is a dry run)")
        parser.add_argument("--limit", type=int, default=None, help="move at most N jobs")

    def handle(self, *args, **options):
        import django_rq
        from rq.job import Job

        confirm = options["confirm"]
        self.stdout.write(f"MODE|{'MOVE' if confirm else 'DRY-RUN (nothing is moved; add --confirm to move)'}")
        if confirm and not cache.add(LOCK_KEY, "1", LOCK_TTL):
            raise CommandError("Another requeue_email_jobs --confirm run is in progress. Nothing was moved.")
        try:
            source = django_rq.get_queue("default")
            target = django_rq.get_queue("email")
            found, kept, moved, failed = Counter(), Counter(), Counter(), 0
            limit = options["limit"]
            missing = 0
            for job_id in list(source.job_ids):
                try:
                    job = Job.fetch(job_id, connection=source.connection)
                except NoSuchJobError:  # id on the list, job hash gone (expired)
                    missing += 1
                    continue
                if job is None:
                    continue
                name = job.func_name
                if name not in EMAIL_JOB_FUNCTIONS:
                    kept[name] += 1
                    continue
                found[name] += 1
                if not confirm or (limit is not None and sum(moved.values()) >= max(limit, 0)):
                    continue
                # Enqueue on the email queue FIRST, remove from default AFTER. A crash in
                # between leaves the job on both queues (it may run twice) but never lost.
                try:
                    job.origin = target.name
                    job.save()
                    target.enqueue_job(job)
                except Exception:
                    failed += 1
                    job.origin = source.name  # still on default, nothing removed
                    try:
                        job.save()
                    except Exception:
                        pass
                    continue
                source.remove(job)
                moved[name] += 1
            for name, n in sorted(found.items()):
                self.stdout.write(f"EMAIL_JOB|function={name}|count={n}")
            for name, n in sorted(kept.items()):
                self.stdout.write(f"STAYS_ON_DEFAULT|function={name}|count={n}")
            self.stdout.write(
                f"RESULT|email_jobs_found={sum(found.values())}|moved={sum(moved.values())}"
                f"|failed={failed}|missing={missing}"
            )
        finally:
            if confirm:
                cache.delete(LOCK_KEY)
