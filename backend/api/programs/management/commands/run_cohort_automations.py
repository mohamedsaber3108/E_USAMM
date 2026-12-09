"""Run the ON cohort automations. Stores mail in the P20 outbox only; sends nothing itself.

  manage.py run_cohort_automations

Does nothing unless PROGRAMS_AUTOMATIONS_ENABLED and the platform email_automation_enabled are on.
"""
from django.core.management.base import BaseCommand

from api.programs import cohort_automations
from api.programs.flags import automations_enabled


class Command(BaseCommand):
    help = "Store cohort automation mail in the outbox (stores only)."

    def handle(self, *args, **opts):
        if not automations_enabled():
            self.stdout.write("PROGRAMS_AUTOMATIONS_ENABLED is off: nothing done.")
            return
        for key, res in cohort_automations.run_all().items():
            self.stdout.write(f"{key}: stored={res['stored']} skipped={res['skipped']}")
