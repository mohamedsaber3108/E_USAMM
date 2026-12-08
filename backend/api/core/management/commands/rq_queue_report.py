"""Read-only report of every rq queue.

Usage: manage.py rq_queue_report [--queue NAME]

Prints one QUEUE| line per queue (queued, failed, scheduled counts) and one
JOBS| line per job function name with its count among the queued and failed
jobs. Only function names and counts are printed: no job arguments, no PII.
Nothing is written to Redis.
"""

from collections import Counter

from django.conf import settings
from django.core.management.base import BaseCommand

MAX_JOBS_READ = 1000  # shortcut: names are counted over the first 1000 ids per list


def _func_names(job_ids, connection):
    from rq.job import Job

    names = Counter()
    for job in Job.fetch_many(list(job_ids)[:MAX_JOBS_READ], connection=connection):
        names[job.func_name if job is not None else "(expired)"] += 1
    return names


class Command(BaseCommand):
    help = "Read-only: queued, failed and scheduled counts per rq queue, with job function names."

    def add_arguments(self, parser):
        parser.add_argument("--queue", default=None, help="one queue only (default: all in RQ_QUEUES)")

    def handle(self, *args, **options):
        import django_rq
        from rq.registry import FailedJobRegistry, ScheduledJobRegistry

        out = self.stdout.write
        names = [options["queue"]] if options["queue"] else sorted(settings.RQ_QUEUES)
        for name in names:
            queue = django_rq.get_queue(name)
            failed = FailedJobRegistry(queue=queue)
            scheduled = ScheduledJobRegistry(queue=queue)
            out(
                f"QUEUE|name={name}|queued={queue.count}"
                f"|failed={failed.count}|scheduled={scheduled.count}"
            )
            for label, ids in (
                ("queued", queue.job_ids),
                ("failed", failed.get_job_ids()),
                ("scheduled", scheduled.get_job_ids()),
            ):
                for func, n in sorted(_func_names(ids, queue.connection).items()):
                    out(f"JOBS|queue={name}|state={label}|function={func}|count={n}")
