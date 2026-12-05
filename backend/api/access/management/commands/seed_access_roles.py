from django.core.management.base import BaseCommand

from api.access.seed import seed_roles


class Command(BaseCommand):
    help = "Create or refresh the system roles (idempotent)."

    def handle(self, *args, **options):
        seed_roles()
        self.stdout.write("access roles seeded")
