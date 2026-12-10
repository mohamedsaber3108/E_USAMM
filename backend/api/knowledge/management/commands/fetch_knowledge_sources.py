"""Fetch and re-fetch knowledge sources by URL (P15-S2-T01). Run it from cron for the schedule.

Picks sources that may be ingested, have a URL, and have no document newer than
--older-than-days (default 30). Flag kb.url_fetch is OFF by default: then no network call
is made. --dry-run lists what would be fetched. --enqueue puts one rq job per source.
No AI call. Output is counts and status codes only.
"""

import json
from datetime import timedelta

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from api.knowledge.models import KnowledgeSource, SourceDocument, ingestion_allowed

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
            newest = SourceDocument.objects.filter(source=s).order_by("-created_at").first()
            if newest is None or newest.created_at < cutoff:
                due.append(s)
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
