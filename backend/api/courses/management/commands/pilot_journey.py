"""P01 T12: move several named courses to the guided path in one run, with a summary per course.

Default is a dry run. --apply converts. It only calls journeyize_courses, so it only adds rows
(modules, lessons, card links, a log row). It never deletes and never touches CardProgress or enrollments.
Safe to run twice: a course already on the guided path is reported as "already" and left alone.
Missing slugs are reported, and the run keeps going with the rest.

Scenes: a card plays its scene only when EXPERIENCE_ENGINE_ENABLED is on AND the card has a
PUBLISHED CardExperience row. This command never creates experience rows. It only reports the counts.
"""

from io import StringIO

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError

from api.courses.management.commands.report_card_scaffolding import bad_fields
from api.courses.models import Card, CardExperience, Course

DEFAULT_SLUGS = ["content-marketing-strategy", "javascript-essentials", "python-for-data-analysis"]


class Command(BaseCommand):
    help = "Dry-run by default. --apply moves the named legacy courses to the guided path. Idempotent."

    def add_arguments(self, parser):
        parser.add_argument("--slugs", nargs="+", default=DEFAULT_SLUGS)
        parser.add_argument("--apply", action="store_true")
        parser.add_argument("--by", default="pilot_journey")

    def handle(self, *args, **opts):
        slugs = list(dict.fromkeys(opts["slugs"]))
        flag = bool(getattr(settings, "EXPERIENCE_ENGINE_ENABLED", False))
        self.stdout.write(f"mode={'APPLY' if opts['apply'] else 'DRY RUN'} slugs={' '.join(slugs)}")
        self.stdout.write(f"JOURNEY_V2_ENABLED={'on' if getattr(settings, 'JOURNEY_V2_ENABLED', False) else 'off'}")
        self.stdout.write(f"EXPERIENCE_ENGINE_ENABLED={'on' if flag else 'off'}")
        results = {}
        rejected = {}
        for slug in slugs:
            course = Course.objects.filter(slug=slug).first()
            if course is None:
                results[slug] = "missing"
                self.stdout.write(f"{slug}: MISSING (no course with this slug)")
                continue
            if course.structure_version != 1:
                results[slug] = "already"
                self.stdout.write(f"{slug}: already on the guided path (structure_version={course.structure_version})")
                continue
            args_ = ["--course", slug]
            if opts["apply"]:
                args_ += ["--apply", "--by", opts["by"]]
            buf = StringIO()
            try:
                call_command("journeyize_courses", *args_, stdout=buf)
            except CommandError as exc:
                results[slug] = "error"
                self.stdout.write(f"{slug}: ERROR {exc}")
                continue
            first = buf.getvalue().splitlines()[0] if buf.getvalue() else ""
            course.refresh_from_db()
            if opts["apply"]:
                results[slug] = "converted" if course.structure_version == 2 else "unchanged"
            else:
                results[slug] = "would_convert" if first.startswith(f"{slug}: ") and "cards ->" in first else "unchanged"
            self.stdout.write(first)
            rejected[slug] = sum(1 for c in Card.objects.filter(course=course) if bad_fields(c))
            self.stdout.write(
                f"{slug}: old_save_would_reject={rejected[slug]} cards (text is left unchanged by the move; clean later)"
            )
            self.stdout.write(f"{slug}: {results[slug]}")
        for slug in slugs:
            course = Course.objects.filter(slug=slug).first()
            if course is None:
                continue
            cards = Card.objects.filter(course=course).count()
            placed = Card.objects.filter(course=course, lesson__isnull=False).count()
            pub = CardExperience.objects.filter(card__course=course, status=CardExperience.STATUS_PUBLISHED).count()
            self.stdout.write(
                f"SUMMARY|{slug}|{results[slug]}|v={course.structure_version}|cards={cards}|placed={placed}|"
                f"published_scenes={pub}|scenes_visible={'yes' if flag and pub else 'no'}"
            )
        if opts["apply"]:
            self.stdout.write("DONE. Undo one course: journeyize_courses --revert --course <slug>.")
        else:
            self.stdout.write("DRY RUN: nothing was changed.")
