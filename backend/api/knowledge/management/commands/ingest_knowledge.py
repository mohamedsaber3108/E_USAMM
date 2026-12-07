"""Chunk stored knowledge documents for sources that may be ingested (P15 T6).

No embeddings, no AI call, no network. --dry-run writes nothing.
Run again any time: a document that already has chunks is skipped.
"""

import json

from django.core.management.base import BaseCommand, CommandError

from api.knowledge.models import KnowledgeSource
from services.kb_ingest import ingest_pending


class Command(BaseCommand):
    help = "Chunk stored documents that have no chunks yet (rights respected)."

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true", help="Count only, write nothing.")
        parser.add_argument("--source", type=int, help="Only this knowledge source id.")

    def handle(self, *args, **opts):
        source_id = opts.get("source")
        if source_id is not None and not KnowledgeSource.objects.filter(pk=source_id).exists():
            raise CommandError(f"No knowledge source with id {source_id}.")
        report = ingest_pending(source_id=source_id, dry_run=opts["dry_run"])
        self.stdout.write(json.dumps(report, sort_keys=True))
