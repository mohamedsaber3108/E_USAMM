"""
Backfill narrative_prompt_ar on cybersecurity SimulationPhase rows from
tmp_phases_batch{1,2,3}.json (matched by slug + phase_id).

Idempotent: skips a phase if it already has non-empty narrative_prompt_ar,
unless --force is passed.
"""
import json
import os

from django.conf import settings
from django.core.management.base import BaseCommand

from api.simulations.models import SimulationPhase

FIXTURE_DIR = os.path.join("api", "simulations", "fixtures", "cybersecurity_content")
BATCH_FILES = [
    os.path.join(FIXTURE_DIR, "phase_narratives_ar_batch1.json"),
    os.path.join(FIXTURE_DIR, "phase_narratives_ar_batch2.json"),
    os.path.join(FIXTURE_DIR, "phase_narratives_ar_batch3.json"),
]


class Command(BaseCommand):
    help = "Backfill narrative_prompt_ar for cybersecurity simulation phases"

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true")
        parser.add_argument("--force", action="store_true")

    def handle(self, *args, **options):
        dry_run = options["dry_run"]
        force = options["force"]

        base_dir = settings.BASE_DIR
        entries = []
        for fname in BATCH_FILES:
            path = os.path.join(str(base_dir), fname)
            if not os.path.exists(path):
                self.stdout.write(self.style.ERROR(f"Missing file: {path}"))
                continue
            with open(path, encoding="utf-8") as f:
                entries.extend(json.load(f))

        self.stdout.write(f"Loaded {len(entries)} phase translation entries")

        updated = 0
        skipped = 0
        missing = 0
        empty_translation = 0

        for entry in entries:
            slug = entry["slug"]
            phase_id = entry["phase_id"]
            narrative_ar = entry.get("narrative_prompt_ar", "")

            if not narrative_ar:
                self.stdout.write(self.style.ERROR(
                    f"  {slug}/{phase_id}: empty narrative_prompt_ar in source file — skipping"
                ))
                empty_translation += 1
                continue

            phase = SimulationPhase.objects.filter(
                template__slug=slug, phase_id=phase_id
            ).first()
            if not phase:
                self.stdout.write(self.style.WARNING(
                    f"  {slug}/{phase_id}: phase not found in DB — skipping"
                ))
                missing += 1
                continue

            if phase.narrative_prompt_ar and not force:
                skipped += 1
                continue

            if dry_run:
                self.stdout.write(f"  [DRY RUN] Would set narrative_prompt_ar on {slug}/{phase_id}")
                updated += 1
                continue

            phase.narrative_prompt_ar = narrative_ar
            phase.save(update_fields=["narrative_prompt_ar"])
            updated += 1

        self.stdout.write(self.style.SUCCESS(
            f"\nDone. updated={updated} skipped={skipped} missing={missing} empty_in_source={empty_translation}"
        ))
