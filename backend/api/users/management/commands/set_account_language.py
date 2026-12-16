import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from api.users.models import UserProfile


class Command(BaseCommand):
    help = (
        "Set one account's saved language (default ar). The account email is read from "
        "the environment variable whose NAME is given with --email-env."
    )

    def add_arguments(self, parser):
        parser.add_argument("--email-env", required=True, help="Name of the env var that holds the email")
        parser.add_argument("--language", default="ar", choices=["ar", "en"])

    def handle(self, *args, **opts):
        name = opts["email_env"]
        email = os.environ.get(name, "").strip()
        if not email:
            raise CommandError(f"Environment variable {name} is not set or empty.")
        user = get_user_model().objects.filter(email__iexact=email).first()
        if user is None:
            raise CommandError(f"No account found for the address in {name}.")
        profile, _ = UserProfile.objects.get_or_create(user=user)
        profile.language = opts["language"]
        profile.language_set = True
        profile.save(update_fields=["language", "language_set"])
        self.stdout.write(f"Language set to {opts['language']} for the account in {name}.")
