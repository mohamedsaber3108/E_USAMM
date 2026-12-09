"""Recompute learner states and at-risk tasks for running cohorts. Does nothing while the flag is off."""
from django.core.management.base import BaseCommand

from api.programs.flags import learner_state_enabled
from api.programs.learner_state import sync_cohort
from api.programs.models import Cohort


class Command(BaseCommand):
    help = "Recompute learner states for running cohorts (PROGRAMS_LEARNER_STATE_ENABLED)."

    def handle(self, *args, **options):
        if not learner_state_enabled():
            self.stdout.write("PROGRAMS_LEARNER_STATE_ENABLED is off: nothing to do.")
            return
        n = 0
        for cohort in Cohort.objects.filter(status__in=[Cohort.STATUS_RUNNING, Cohort.STATUS_COMPLETED]):
            sync_cohort(cohort)
            n += 1
        self.stdout.write(f"Synced {n} cohorts.")
