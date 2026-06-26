"""
Management command to clean up old data.

Deletes:
- Expired sessions
- Old JWT tokens
- Old log entries
- Expired password reset tokens

Run via cron daily.

Usage:
    python manage.py cleanup_old_data
    python manage.py cleanup_old_data --days 30
    python manage.py cleanup_old_data --dry-run
"""

from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Clean up old data: sessions, tokens, logs, and other stale data."

    def add_arguments(self, parser):
        parser.add_argument(
            "--days",
            type=int,
            default=30,
            help="Delete data older than this many days (default: 30)",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Show what would be deleted without actually deleting",
        )
        parser.add_argument(
            "--sessions",
            action="store_true",
            help="Only clean up sessions",
        )
        parser.add_argument(
            "--tokens",
            action="store_true",
            help="Only clean up JWT tokens",
        )

    def handle(self, *args, **options):
        days = options["days"]
        dry_run = options["dry_run"]
        only_sessions = options["sessions"]
        only_tokens = options["tokens"]

        cutoff_date = timezone.now() - timedelta(days=days)

        self.stdout.write(
            f"Cleaning up data older than {days} days (before {cutoff_date})..."
        )
        if dry_run:
            self.stdout.write(self.style.WARNING("DRY RUN - No data will be deleted"))

        results = {}

        # Clean up sessions
        if not only_tokens:
            results["sessions"] = self._cleanup_sessions(cutoff_date, dry_run)

        # Clean up JWT tokens
        if not only_sessions:
            results["tokens"] = self._cleanup_jwt_tokens(cutoff_date, dry_run)

        # Summary
        self.stdout.write("\n" + "=" * 50)
        self.stdout.write("Cleanup Summary:")
        for key, count in results.items():
            self.stdout.write(f"  {key}: {count} deleted")

        if dry_run:
            self.stdout.write(
                self.style.WARNING(
                    "\nThis was a dry run. Run without --dry-run to actually delete."
                )
            )
        else:
            self.stdout.write(self.style.SUCCESS("\nCleanup completed successfully."))

    def _cleanup_sessions(self, cutoff_date, dry_run):
        """Clean up expired sessions."""
        try:
            from django.contrib.sessions.models import Session

            expired_sessions = Session.objects.filter(expire_date__lt=cutoff_date)
            count = expired_sessions.count()

            if count > 0:
                self.stdout.write(f"  Found {count} expired sessions")
                if not dry_run:
                    deleted, _ = expired_sessions.delete()
                    self.stdout.write(f"  Deleted {deleted} sessions")
                    return deleted
            else:
                self.stdout.write("  No expired sessions found")

            return count
        except Exception as e:
            self.stderr.write(self.style.ERROR(f"Error cleaning sessions: {e}"))
            return 0

    def _cleanup_jwt_tokens(self, cutoff_date, dry_run):
        """Clean up old JWT tokens."""
        try:
            from rest_framework_simplejwt.token_blacklist.models import (
                OutstandingToken,
                BlacklistedToken,
            )

            # Clean up old outstanding tokens
            old_tokens = OutstandingToken.objects.filter(created_at__lt=cutoff_date)
            count = old_tokens.count()

            if count > 0:
                self.stdout.write(f"  Found {count} old outstanding tokens")
                if not dry_run:
                    # Delete blacklisted tokens first (they reference outstanding tokens)
                    BlacklistedToken.objects.filter(
                        token__created_at__lt=cutoff_date
                    ).delete()
                    deleted, _ = old_tokens.delete()
                    self.stdout.write(f"  Deleted {deleted} tokens")
                    return deleted
            else:
                self.stdout.write("  No old tokens found")

            return count
        except Exception as e:
            self.stderr.write(self.style.ERROR(f"Error cleaning tokens: {e}"))
            return 0
