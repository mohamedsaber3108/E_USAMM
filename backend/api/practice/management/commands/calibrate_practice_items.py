"""Recompute ItemStats from attempt rows (P14 T13, ADR-P14-004).

    manage.py calibrate_practice_items [--min-attempts N]

Idempotent: the same attempts give the same numbers. Flags ``needs_review`` for
a template with enough attempts and a success rate under 0.15 or over 0.97, or a
hint rate over 0.6. It never retires or edits a template: staff decides.
Run it nightly (cron or an rq job); no scheduler is wired here.
"""

from django.core.management.base import BaseCommand

from services.practice_rating import calibrate


class Command(BaseCommand):
    help = "Recompute practice item statistics and flag items that need a review."

    def add_arguments(self, parser):
        parser.add_argument("--min-attempts", type=int, default=None, help="Attempts needed before an item can be flagged.")

    def handle(self, *args, **opts):
        out = calibrate(opts["min_attempts"])
        self.stdout.write("calibrated %(templates)d templates, %(flagged)d flagged for review" % out)
