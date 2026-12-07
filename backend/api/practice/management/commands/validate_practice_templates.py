"""Validate practice item templates and store the validation_report (P14 T7).

    manage.py validate_practice_templates            # every template not retired
    manage.py validate_practice_templates CODE ...   # only these codes
    manage.py validate_practice_templates --no-save  # check only, store nothing

Exit status is an error when any template fails. Publishing a template needs
a passing report for its current content (see ItemTemplate.save).
"""

from django.core.management.base import BaseCommand, CommandError

from api.practice.models import ItemTemplate
from services.practice_validator import validate_template


class Command(BaseCommand):
    help = "Render 50 seeds per practice template, check answers and mutants, store validation_report."

    def add_arguments(self, parser):
        parser.add_argument("codes", nargs="*", help="Template codes. Default: all not retired.")
        parser.add_argument("--no-save", action="store_true", help="Do not store the report.")

    def handle(self, *args, **opts):
        qs = ItemTemplate.objects.all().order_by("code")
        if opts["codes"]:
            qs = qs.filter(code__in=opts["codes"])
            missing = sorted(set(opts["codes"]) - set(qs.values_list("code", flat=True)))
            if missing:
                raise CommandError("Unknown template code(s): %s" % ", ".join(missing))
        else:
            qs = qs.exclude(status="retired")
        failed = []
        for tpl in qs:
            report = validate_template(tpl)
            if not opts["no_save"]:
                tpl.validation_report = report
                tpl.save(update_fields=["validation_report", "updated_at"])
            if report["passed"]:
                self.stdout.write("PASS %s (%d seeds)" % (tpl.code, report["seeds"]))
            else:
                failed.append(tpl.code)
                self.stdout.write("FAIL %s" % tpl.code)
                for line in report["failures"]:
                    self.stdout.write("    %s" % line)
        total = qs.count()
        self.stdout.write("%d checked, %d passed, %d failed" % (total, total - len(failed), len(failed)))
        if failed:
            raise CommandError("Validation failed for: %s" % ", ".join(failed))
