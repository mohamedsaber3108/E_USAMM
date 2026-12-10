"""Embed stored knowledge chunks (P15 T9). Staff command; makes AI calls when the flag is on.

Flag kb.embeddings is OFF by default: then nothing is sent. --dry-run counts only.
Each chunk is one embedding call, logged under feature embedding:kb_ingest.
"""

import json

from django.core.management.base import BaseCommand

from services.kb_embed import DEFAULT_LIMIT, MAX_PER_RUN, embed_pending


class Command(BaseCommand):
    help = "Embed active chunks that have no vector yet (flag kb.embeddings, default off)."

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true", help="Count only, no AI call.")
        parser.add_argument(
            "--limit", type=int, default=DEFAULT_LIMIT,
            help=f"Most chunks to embed in this run (1 to {MAX_PER_RUN}).",
        )
        parser.add_argument(
            "--enqueue", action="store_true",
            help="Queue an rq job (3 retries) instead of running now.",
        )

    def handle(self, *args, **opts):
        if opts["enqueue"] and not opts["dry_run"]:
            from tasks.kb_ingest_tasks import enqueue_embedding_job

            enqueue_embedding_job(opts["limit"])
            self.stdout.write(json.dumps({"status": "queued"}))
            return
        report = embed_pending(limit=opts["limit"], dry_run=opts["dry_run"])
        self.stdout.write(json.dumps(report, sort_keys=True))
