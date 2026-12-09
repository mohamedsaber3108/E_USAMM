"""Run the ON email automations, or record a bounce or complaint event.

  manage.py mail_automations                       run every ON automation (stores mail only)
  manage.py mail_automations --event hard_bounce --email a@b.c   suppress the address

Stored mail still waits for its send mode, approval and the allowlist block.
"""

from django.core.management.base import BaseCommand, CommandError

from api.notifications import automations, suppression


class Command(BaseCommand):
    help = "Run ON automations (store mail in the outbox) or record a bounce/complaint."

    def add_arguments(self, parser):
        parser.add_argument("--event", choices=suppression.KINDS)
        parser.add_argument("--email")
        parser.add_argument("--provider-id", default="")

    def handle(self, *args, **opts):
        if opts["event"]:
            if not opts["email"]:
                raise CommandError("--email is required with --event")
            done = suppression.process_event(opts["email"], opts["event"], opts["provider_id"])
            self.stdout.write(f"suppressed={done}")
            return
        for key, res in automations.run_all().items():
            self.stdout.write(f"{key}: stored={res['stored']} skipped={res['skipped']}")
