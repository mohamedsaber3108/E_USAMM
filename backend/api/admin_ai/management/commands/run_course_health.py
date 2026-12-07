"""Write today's course health report rows (P08-S2-T13). Does nothing unless COURSE_HEALTH_JOB is on."""
from django.core.management.base import BaseCommand

from api.admin_ai import course_health


class Command(BaseCommand):
    help = "Check every published course for stale content, weak completion and bad quiz questions."

    def handle(self, *args, **options):
        if not course_health.enabled():
            self.stdout.write("COURSE_HEALTH_JOB is off: nothing was written")
            return
        self.stdout.write(f"wrote {course_health.run()} course health rows")
