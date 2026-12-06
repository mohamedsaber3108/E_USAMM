import sys

from django.core.management.base import BaseCommand

from api.core import synthetic


class Command(BaseCommand):
    help = "Run the synthetic HTTP checks, store one row each, exit 1 if any check fails."

    def handle(self, *args, **options):
        try:
            rows = synthetic.run_checks()
        except synthetic.SyntheticConfigError as exc:
            self.stderr.write(f"REFUSED: {exc}")
            sys.exit(1)
        failed = 0
        for row in rows:
            label = "OK  " if row.ok else "FAIL"
            failed += 0 if row.ok else 1
            self.stdout.write(f"{label} {row.check_name} status={row.http_status} {row.duration_ms}ms {row.detail}")
        self.stdout.write(f"{len(rows) - failed} ok, {failed} failed")
        if failed:
            sys.exit(1)
