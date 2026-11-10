"""
Refresh display exchange rates from the live source (settings.FX_RATES_SYNC_URL).

    python manage.py sync_exchange_rates             # fetch + store
    python manage.py sync_exchange_rates --dry-run   # fetch + show, write nothing

Schedule it (cron/systemd timer) a few times a day; rates older than
FX_RATE_STALE_HOURS are ignored and the site falls back to EGP. EGP base prices
are never changed — only derived display prices.
"""

from django.core.management.base import BaseCommand, CommandError

from api.payments.fx import FxSyncError, sync_rates_from_provider
from api.payments.pricing import approved_price_points, get_usd_surcharge, quote


class Command(BaseCommand):
    help = "Fetch current EGP-based exchange rates and store them for display conversion."

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true", help="Show changes without writing.")
        parser.add_argument("--url", default=None, help="Override FX_RATES_SYNC_URL for this run.")

    def handle(self, *args, **opts):
        try:
            summary = sync_rates_from_provider(url=opts["url"], dry_run=opts["dry_run"])
        except FxSyncError as exc:
            raise CommandError(str(exc))

        self.stdout.write(f"Source     : {summary['source']}")
        self.stdout.write(f"Rates as of: {summary['fetched_at']}")
        for cur, change in summary["updated"].items():
            self.stdout.write(f"  {cur}: {change['before']} -> {change['after']}")
        if summary["unchanged"]:
            self.stdout.write(f"  unchanged: {', '.join(summary['unchanged'])}")
        if summary["missing"]:
            self.stdout.write(self.style.WARNING(f"  missing from source: {', '.join(summary['missing'])}"))
        if summary["invalid"]:
            self.stdout.write(self.style.WARNING(f"  invalid values: {', '.join(summary['invalid'])}"))

        self.stdout.write(f"USD surcharge: {get_usd_surcharge()} USD")
        if not opts["dry_run"]:
            self.stdout.write("Ladder preview (EGP -> converted, rounded up):")
            for p in approved_price_points():
                q = quote(p)
                line = ", ".join(
                    f"{c} {v['amount']}" if v["available"] else f"{c} n/a"
                    for c, v in q.items() if c != "EGP"
                )
                self.stdout.write(f"  {p} EGP -> {line}")
        self.stdout.write(self.style.SUCCESS("DRY RUN - nothing written." if opts["dry_run"] else "Rates stored."))
