from django.core.management.base import BaseCommand

from api.billing.seed_registry import seed_registry


class Command(BaseCommand):
    help = "Seed the entitlement feature registry and the free package. Safe to run again; never deletes."

    def handle(self, *args, **options):
        result = seed_registry()
        self.stdout.write(
            "features created: {features_created}, free package created: {package_created}, "
            "package features added: {package_features_added}".format(**result)
        )
