"""Fetch and re-fetch knowledge sources by URL (P15-S2-T01). Run it from cron for the schedule.

Picks sources that may be ingested, have a URL, and were not fetched (or confirmed
unchanged) within --older-than-days (default 30). The job also keeps a minimum gap of
KB_URL_MIN_REFETCH_HOURS (default 24) and sends If-None-Match / If-Modified-Since. Flag kb.url_fetch is OFF by default: then no network call
is made. --dry-run lists what would be fetched. --enqueue puts one rq job per source.
No AI call. Output is counts and status codes only.
"""

import json
from datetime import timedelta

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from api.knowledge.models import KnowledgeSource, ingestion_allowed

MAX_SOURCES_PER_RUN = 50


class Command(BaseCommand):
    help = "Fetch the URL of sources that may be ingested and are due for a refresh."

    def add_arguments(self, parser):
        parser.add_argument("--source", type=int, help="Only this knowledge source id.")
        parser.add_argument("--older-than-days", type=int, default=30)
        parser.add_argument("--dry-run", action="store_true")
        parser.add_argument("--enqueue", action="store_true", help="Queue rq jobs instead of running now.")

    def handle(self, *args, **opts):
        qs = KnowledgeSource.objects.filter(is_active=True).exclude(url="").order_by("id")
        if opts["source"] is not None:
            qs = qs.filter(pk=opts["source"])
            if not qs.exists():
                raise CommandError(f"No knowledge source with id {opts['source']}.")
        cutoff = timezone.now() - timedelta(days=max(opts["older_than_days"], 0))
        due = []
        for s in qs.iterator():
            if not ingestion_allowed(s):
                continue
            # last_fetched_at is set on every good fetch, even when the page did not change,
            # so an unchanged page is not picked again until the interval has passed.
            if s.last_fetched_at is None or s.last_fetched_at < cutoff:
                due.append(s)  # (a source whose last try failed is held back by the job itself)
            if len(due) >= MAX_SOURCES_PER_RUN:
                break
        out = {"dry_run": opts["dry_run"], "due": [s.pk for s in due], "results": []}
        if not opts["dry_run"]:
            from tasks.kb_ingest_tasks import enqueue_url_fetch_job, run_url_fetch_job

            for s in due:
                if opts["enqueue"]:
                    enqueue_url_fetch_job(s.pk)
                    out["results"].append({"source": s.pk, "status": "queued"})
                else:
                    out["results"].append(run_url_fetch_job(s.pk))
        self.stdout.write(json.dumps(out, sort_keys=True))
