"""Seed the pilot practice templates as DRAFT (P14 T11).

    manage.py seed_practice_pilot

Update-or-create by ``code``. Idempotent: a second run changes nothing.
Never publishes: new rows are draft, and a row the owner already moved past
draft (review, published, retired) is left as it is. A template whose course
slug is missing is skipped with a warning.
"""

from django.core.management.base import BaseCommand

from api.courses.models import Course
from api.practice.models import ItemTemplate
from api.practice.pilot_templates import PILOT_TEMPLATES

CONTENT_FIELDS = (
    "family", "title", "title_ar", "stem", "stem_ar", "param_schema", "answer_spec",
    "hints", "worked_solution", "worked_solution_ar", "bloom", "estimated_seconds",
)


class Command(BaseCommand):
    help = "Create or update the 12 pilot practice templates as draft. Never publishes."

    def handle(self, *args, **opts):
        created = updated = same = skipped = 0
        courses = {}
        for row in PILOT_TEMPLATES:
            slug = row["course_slug"]
            if slug not in courses:
                courses[slug] = Course.objects.filter(slug=slug).first()
            course = courses[slug]
            if course is None:
                self.stdout.write(self.style.WARNING("SKIP %s: course %r not found" % (row["code"], slug)))
                skipped += 1
                continue
            values = {name: row[name] for name in CONTENT_FIELDS}
            values["course"] = course
            tpl = ItemTemplate.objects.filter(code=row["code"]).first()
            if tpl is None:
                ItemTemplate.objects.create(code=row["code"], status="draft", **values)
                created += 1
                continue
            if tpl.status not in ("draft",):
                self.stdout.write("KEEP %s: status is %s, left unchanged" % (tpl.code, tpl.status))
                skipped += 1
                continue
            changed = [n for n, v in values.items() if getattr(tpl, n) != v]
            if not changed:
                same += 1
                continue
            for name in changed:
                setattr(tpl, name, values[name])
            tpl.save()
            updated += 1
        self.stdout.write(
            "pilot templates: %d created, %d updated, %d unchanged, %d skipped (all draft)"
            % (created, updated, same, skipped)
        )
