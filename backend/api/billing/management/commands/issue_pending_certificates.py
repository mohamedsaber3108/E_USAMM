"""Issue certificates that were held back by the plan and are now allowed.

Grants, overrides and subscriptions already trigger this on save. Run this command after the flag or
the catalogue changes (a package gets cert.completion), when no per-user save happens.

    python manage.py issue_pending_certificates
"""

from django.core.management.base import BaseCommand

from api.billing.models import PendingCertificate
from api.billing.pending_certificates import resolve_for_user


class Command(BaseCommand):
    help = "Issue pending certificates for learners whose plan now allows them"

    def handle(self, *args, **options):
        users = {r.user for r in PendingCertificate.objects.filter(resolved_at__isnull=True).select_related("user")}
        issued = sum(resolve_for_user(u) for u in users)
        self.stdout.write(f"Pending learners: {len(users)}. Certificates issued: {issued}.")
