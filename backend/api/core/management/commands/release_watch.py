import sys
from datetime import timedelta, timezone as dt_timezone

from django.core.management.base import BaseCommand, CommandError
from django.db.models import Count
from django.utils import timezone

from api.core.models import SyntheticCheckRun

try:
    from redis.exceptions import RedisError
except ImportError:  # pragma: no cover
    class RedisError(Exception):
        pass


DEFAULT_MAX_FAILED_JOBS = 5
DEFAULT_MAX_SYNTHETIC_FAILURES = 3


def failed_rq_jobs(since):
    """Count failed rq jobs that ended after `since`. Return None when redis or rq is unavailable.

    No exception text is returned: it can hold the redis URL.
    """
    try:
        import django_rq
        from rq.job import Job

        queue = django_rq.get_queue("default")
        ids = queue.failed_job_registry.get_job_ids()
        count = 0
        for job in Job.fetch_many(ids, connection=queue.connection):
            ended = getattr(job, "ended_at", None) if job else None
            if ended is None:
                continue
            if timezone.is_naive(ended):
                ended = timezone.make_aware(ended, dt_timezone.utc)
            if ended >= since:
                count += 1
        return count
    except (ImportError, OSError, RedisError):
        # OSError covers ConnectionError and socket errors. Anything else is a real bug and must show.
        return None


class Command(BaseCommand):
    help = "Print counts for the last N hours: failed rq jobs and synthetic check failures. Counts only."

    def add_arguments(self, parser):
        parser.add_argument("--hours", type=int, default=24)
        # Thresholds (P12-S2-T10). A count above the limit is a breach. Defaults are owner-changeable.
        parser.add_argument("--max-failed-jobs", type=int, default=DEFAULT_MAX_FAILED_JOBS)
        parser.add_argument("--max-synthetic-failures", type=int, default=DEFAULT_MAX_SYNTHETIC_FAILURES)

    def handle(self, *args, **options):
        hours = options["hours"]
        if hours < 1:
            raise CommandError("--hours must be 1 or more")
        if options["max_failed_jobs"] < 0 or options["max_synthetic_failures"] < 0:
            raise CommandError("thresholds must be 0 or more")
        since = timezone.now() - timedelta(hours=hours)
        self.stdout.write(f"release_watch window_hours={hours}")

        jobs = failed_rq_jobs(since)
        self.stdout.write("failed_rq_jobs=unavailable" if jobs is None else f"failed_rq_jobs={jobs}")

        rows = (
            SyntheticCheckRun.objects.filter(ok=False, created_at__gte=since)
            .values("check_name")
            .annotate(n=Count("id"))
            .order_by("check_name")
        )
        total = 0
        for row in rows:
            total += row["n"]
            self.stdout.write(f"synthetic_failures check={row['check_name']} count={row['n']}")
        self.stdout.write(f"synthetic_failures_total={total}")

        # Unavailable redis is not a breach here: it is already printed as unavailable.
        breaches = []
        if jobs is not None and jobs > options["max_failed_jobs"]:
            breaches.append(f"failed_rq_jobs {jobs} > {options['max_failed_jobs']}")
        if total > options["max_synthetic_failures"]:
            breaches.append(f"synthetic_failures_total {total} > {options['max_synthetic_failures']}")
        for line in breaches:
            self.stdout.write(f"ALERT {line}")
        self.stdout.write("watch_result=BREACH" if breaches else "watch_result=OK")
        if breaches:
            sys.exit(2)
