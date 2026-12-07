"""Print the P15-S2-T06 activation checklist. Read-only. Exit 1 when a check fails."""

from django.core.management.base import BaseCommand, CommandError

from api.knowledge.activation import run_checks


class Command(BaseCommand):
    help = "Check that the public knowledge library is safe to turn on. Changes nothing."

    def handle(self, *args, **options):
        report = run_checks()
        self.stdout.write(f"KB_PUBLIC_LIBRARY_ENABLED: {'ON' if report['flag_enabled'] else 'OFF'}")
        for c in report["checks"]:
            self.stdout.write(f"[{'PASS' if c['ok'] else 'FAIL'}] {c['id']} ({c['count']}): {c['detail']}")
        if not report["ready"]:
            raise CommandError("Checklist failed. Do not turn the library on.")
        self.stdout.write("Checklist passed. The owner may turn the flag on.")
