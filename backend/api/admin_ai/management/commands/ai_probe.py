from django.core.management.base import BaseCommand

from services.ai_probe import run_probe


class Command(BaseCommand):
    help = (
        "Run one AI health probe (one cheap real AI call). Capped by AI_PROBE_DAILY_MAX per day. "
        "Does nothing but a dry run when no AI key is configured. Schedule it every 5 minutes."
    )

    def handle(self, *args, **options):
        result = run_probe()
        self.stdout.write(
            f"ai_probe status={result['status']} latency_ms={result['latency_ms']} detail={result['detail']}"
        )
