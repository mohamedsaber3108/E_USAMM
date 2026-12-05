"""Break-glass: remove a staff user's TOTP device and recovery codes."""
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from api.users import staff_mfa


class Command(BaseCommand):
    help = "Reset staff MFA for one user (audited). Needs --email and --operator."

    def add_arguments(self, parser):
        parser.add_argument("--email", required=True)
        parser.add_argument("--operator", required=True,
                            help="Name of the person running this reset.")

    def handle(self, *args, **opts):
        operator = opts["operator"].strip()
        if not operator:
            raise CommandError("--operator must not be empty.")
        User = get_user_model()
        user = User.objects.filter(email__iexact=opts["email"].strip()).first()
        if user is None:
            raise CommandError("No user with that email.")
        staff_mfa.reset_mfa(user, operator)
        self.stdout.write(f"MFA reset for {user.email} by {operator}.")
