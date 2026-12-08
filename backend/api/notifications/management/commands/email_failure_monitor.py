"""Run every 15 minutes (systemd timer or cron). Alerts when more than 5% of the
last hour's Gmail-path sends failed and there were at least 10 sends.
One alert per hour. Switch off with EMAIL_FAILURE_MONITOR_ENABLED=0."""

from django.core.management.base import BaseCommand

from api.notifications import email_health


class Command(BaseCommand):
    help = "Alert when the email failure rate in the last hour is above 5%."

    def handle(self, *args, **options):
        if not email_health.monitor_enabled():
            self.stdout.write("MONITOR|status=disabled")
            return
        total, failed = email_health.window_stats()
        result = email_health.raise_alert(total, failed)
        self.stdout.write(f"MONITOR|status={result}|total={total}|failed={failed}")
