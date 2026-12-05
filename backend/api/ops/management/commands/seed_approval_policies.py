"""Seed the owner's starting approval thresholds (ADR-P06-007). Run by hand; nothing calls it."""

from django.core.management.base import BaseCommand

from api.ops.models import ApprovalPolicy

DEFAULTS = {
    "refund": {"currency": "EGP", "amount_gt": 1000, "approver": "super_admin"},
    "export": {"contains_pii": True, "approver": "super_admin"},
}


class Command(BaseCommand):
    help = "Create approval policies with the owner's starting values. Keeps admin edits unless --force."

    def add_arguments(self, parser):
        parser.add_argument("--force", action="store_true", help="Overwrite thresholds that were changed.")

    def handle(self, *args, **options):
        for kind, threshold in DEFAULTS.items():
            policy, created = ApprovalPolicy.objects.get_or_create(
                kind=kind, defaults={"threshold": threshold, "enabled": True, "required_approvals": 1}
            )
            if created:
                self.stdout.write(f"{kind}: created")
            elif policy.threshold is None or options["force"]:
                policy.threshold = threshold
                policy.save(update_fields=["threshold"])
                self.stdout.write(f"{kind}: threshold set")
            else:
                self.stdout.write(f"{kind}: kept existing threshold")
