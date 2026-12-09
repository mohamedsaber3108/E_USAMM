"""Create the P19 program mail templates (EN and AR). Safe to re-run: existing rows are not changed.

Use --preview KEY [--lang ar] to print one filled with sample values.
"""
from django.core.management.base import BaseCommand, CommandError

from api.notifications.models import EmailTemplate
from api.programs import mail_templates


class Command(BaseCommand):
    help = "Seed the program mail templates, or preview one."

    def add_arguments(self, parser):
        parser.add_argument("--preview", default="")
        parser.add_argument("--lang", default="en", choices=["en", "ar"])

    def handle(self, *args, **opts):
        if opts["preview"]:
            out = mail_templates.preview(opts["preview"], opts["lang"])
            if out is None:
                raise CommandError("No such program template. Seed first.")
            self.stdout.write(f"Subject: {out[0]}\n{out[2]}")
            return
        self.stdout.write(f"Created {mail_templates.seed(EmailTemplate)} program template(s).")
