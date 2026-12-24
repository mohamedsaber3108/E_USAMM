"""Import E-Career practice content as inactive PracticeProblem rows (FT-25 step 3).

    manage.py import_career_practice --file career_practice_content.json            (dry run, writes nothing)
    manage.py import_career_practice --file career_practice_content.json --commit   (creates the rows)

The file comes from E-Career's ``export_practice_content``. Every new row is INACTIVE and tagged ``career-import`` and
``career:<assessment id>:<question id>``. A question that is already imported is skipped, so the command can run again
safely. It never edits or deletes an existing problem and never touches ItemTemplate.
"""
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from api.practice.models import PracticeProblem
from services.career_practice_import import TAG_PREFIX, ImportFileError, load_export, map_assessment


class Command(BaseCommand):
    help = "Import Career practice content as inactive PracticeProblem rows. Dry run unless --commit."

    def add_arguments(self, parser):
        parser.add_argument("--file", required=True, help="JSON written by E-Career export_practice_content.")
        parser.add_argument("--commit", action="store_true", help="Create the rows. Without it nothing is written.")

    def handle(self, *args, **opts):
        path = Path(opts["file"])
        if not path.is_file():
            raise CommandError("file not found: %s" % path)
        try:
            data = load_export(path.read_text(encoding="utf-8"))
        except ImportFileError as exc:
            raise CommandError(str(exc)) from None

        created = existing = 0
        skipped = []
        # Read the tags in Python: a JSON "contains" lookup is not available on every database this repo runs on.
        known = set()
        for tags in PracticeProblem.objects.values_list("tags", flat=True):
            known.update(t for t in (tags or []) if isinstance(t, str) and t.startswith(TAG_PREFIX))
        with transaction.atomic():
            for assessment in data["assessments"]:
                problems, bad = map_assessment(assessment)
                skipped.extend(bad)
                for fields in problems:
                    tag = fields["tags"][1]  # the career:<assessment>:<question> tag
                    if tag in known:
                        existing += 1
                        continue
                    known.add(tag)
                    if opts["commit"]:
                        PracticeProblem.objects.create(**fields)
                    created += 1
        mode = "created" if opts["commit"] else "would create (dry run)"
        self.stdout.write("career practice import: %d %s, %d already imported, %d skipped" % (created, mode, existing, len(skipped)))
        for qid, reason in skipped:
            self.stdout.write(self.style.WARNING("SKIP %s: %s" % (qid, reason)))
