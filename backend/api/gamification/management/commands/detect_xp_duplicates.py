"""
Management command to detect duplicate XPTransaction rows before applying
the unique constraint migration.

Usage: python manage.py detect_xp_duplicates
"""

from django.core.management.base import BaseCommand
from django.db.models import Count


class Command(BaseCommand):
    help = "Detect duplicate XPTransaction rows that would violate the new unique constraint"

    def handle(self, *args, **options):
        from api.gamification.models import XPTransaction

        duplicates = (
            XPTransaction.objects.values("user_id", "source", "source_type", "source_id")
            .annotate(count=Count("id"))
            .filter(count__gt=1)
            .order_by("-count")
        )

        if not duplicates.exists():
            self.stdout.write(self.style.SUCCESS("No duplicates found. Safe to apply migration."))
            return

        self.stdout.write(self.style.WARNING(f"Found {duplicates.count()} duplicate groups:"))
        self.stdout.write("")

        total_extra_rows = 0
        for dup in duplicates[:50]:
            extra = dup["count"] - 1
            total_extra_rows += extra
            self.stdout.write(
                f"  user_id={dup['user_id']}, source={dup['source']}, "
                f"source_type={dup['source_type']}, source_id={dup['source_id']} "
                f"-> {dup['count']} rows ({extra} extra)"
            )

        if duplicates.count() > 50:
            self.stdout.write(f"  ... and {duplicates.count() - 50} more groups")

        self.stdout.write("")
        self.stdout.write(
            self.style.ERROR(
                f"Total extra rows to resolve: {total_extra_rows}. "
                f"These must be deduplicated before applying the migration."
            )
        )
        self.stdout.write(
            "To fix: keep the earliest row per group and delete the rest, or review manually."
        )
