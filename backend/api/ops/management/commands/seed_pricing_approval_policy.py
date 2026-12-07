"""Seed the pricing approval policy (P13C T6, ADR-P13C-002). Run by hand; nothing calls it.

Kept apart from seed_approval_policies so the refund and export seed stays as it was.
percent_gt is null on purpose: the owner has not given X, so approval is always required.
"""

from django.core.management.base import BaseCommand
from django.db import transaction

from api.core.audit import record
from api.ops.models import ApprovalPolicy

DEFAULT = {"percent_gt": None, "feature_removal": True, "approver": "super_admin"}


class Command(BaseCommand):
    help = "Create the pricing approval policy. Keeps an admin-edited threshold unless --force."

    def add_arguments(self, parser):
        parser.add_argument("--force", action="store_true", help="Overwrite a threshold that was changed.")

    def handle(self, *args, **options):
        with transaction.atomic():
            policy, created = ApprovalPolicy.objects.get_or_create(
                kind="pricing", defaults={"threshold": DEFAULT, "enabled": True, "required_approvals": 1}
            )
            if created:
                action = "created"
            elif policy.threshold is None or options["force"]:
                policy.threshold = DEFAULT
                policy.save(update_fields=["threshold"])
                action = "threshold set"
            else:
                self.stdout.write("pricing: kept existing threshold")
                return
            record(
                None,
                "approval_policy_seeded",
                "ApprovalPolicy",
                object_id=policy.pk,
                object_repr="pricing",
                changes={"kind": "pricing", "result": action, "threshold": DEFAULT},
                reason="seed pricing approval policy",
            )
            self.stdout.write(f"pricing: {action}")
