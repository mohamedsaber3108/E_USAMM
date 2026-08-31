"""
Apply endings (from tmp_endings_batch{1,2,3}.json) to the 15 cybersecurity
SimulationTemplate rows that currently have an empty `endings` list.

Idempotent: skips a template if it already has non-empty endings, unless
--force is passed.
"""
import json
import os

from django.conf import settings
from django.core.management.base import BaseCommand

from api.simulations.models import SimulationTemplate

FIXTURE_DIR = os.path.join("api", "simulations", "fixtures", "cybersecurity_content")
BATCH_FILES = [
    os.path.join(FIXTURE_DIR, "endings_batch1.json"),
    os.path.join(FIXTURE_DIR, "endings_batch2.json"),
    os.path.join(FIXTURE_DIR, "endings_batch3.json"),
]


class Command(BaseCommand):
    help = "Backfill endings for the 15 cybersecurity SimulationTemplate rows"

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true")
        parser.add_argument("--force", action="store_true", help="Overwrite existing non-empty endings")

    def handle(self, *args, **options):
        dry_run = options["dry_run"]
        force = options["force"]

        base_dir = settings.BASE_DIR
        all_endings = {}
        for fname in BATCH_FILES:
            path = os.path.join(str(base_dir), fname)
            if not os.path.exists(path):
                self.stdout.write(self.style.ERROR(f"Missing file: {path}"))
                continue
            with open(path, encoding="utf-8") as f:
                all_endings.update(json.load(f))

        self.stdout.write(f"Loaded endings for {len(all_endings)} templates")

        updated = 0
        skipped = 0
        missing = 0

        for slug, endings in all_endings.items():
            try:
                template = SimulationTemplate.objects.get(slug=slug)
            except SimulationTemplate.DoesNotExist:
                self.stdout.write(self.style.WARNING(f"  Template '{slug}' not found — skipping"))
                missing += 1
                continue

            if template.endings and not force:
                self.stdout.write(f"  '{slug}' already has {len(template.endings)} endings — skipping")
                skipped += 1
                continue

            # Validate schema minimally before writing
            required_keys = {
                "id", "title", "title_ar", "grade", "narrative", "narrative_ar",
                "conditions", "xp_multiplier",
            }
            bad = [e for e in endings if not required_keys.issubset(e.keys())]
            if bad:
                self.stdout.write(self.style.ERROR(f"  '{slug}': malformed ending entries, skipping: {bad}"))
                continue
            if not any(e.get("conditions", {}).get("default") for e in endings):
                self.stdout.write(self.style.ERROR(f"  '{slug}': no default ending, skipping"))
                continue

            if dry_run:
                self.stdout.write(f"  [DRY RUN] Would set {len(endings)} endings on '{slug}'")
                updated += 1
                continue

            template.endings = endings
            template.save(update_fields=["endings"])
            self.stdout.write(self.style.SUCCESS(f"  Set {len(endings)} endings on '{slug}'"))
            updated += 1

        self.stdout.write(self.style.SUCCESS(
            f"\nDone. updated={updated} skipped={skipped} missing={missing}"
        ))
