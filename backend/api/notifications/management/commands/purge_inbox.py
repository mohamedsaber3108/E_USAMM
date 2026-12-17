"""C5a: delete stored inbox mail older than INBOX_RETENTION_DAYS, then threads left empty.

No cron line is registered. Add one to the deploy sheet when the inbox is switched on, for example
once a day. --dry-run only counts.
"""
from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db.models import Exists, OuterRef
from django.utils import timezone

from api.notifications import timeline
from api.notifications.models_inbox import InboxMessage, InboxThread


def purge(days, dry_run=False):
    """Return (messages, threads) deleted, or counted when dry_run."""
    if days < 1:
        raise ValueError("days must be 1 or more")
    cutoff = timezone.now() - timedelta(days=days)
    old = InboxMessage.objects.filter(received_at__lt=cutoff)
    n_msg = old.count()
    if not dry_run:
        old.delete()
    empty = InboxThread.objects.filter(
        ~Exists(InboxMessage.objects.filter(thread=OuterRef("pk")))
    )
    n_thr = empty.count()
    if not dry_run:
        empty.delete()
    return n_msg, n_thr


class Command(BaseCommand):
    help = "Delete inbox messages older than INBOX_RETENTION_DAYS (default 180) and empty threads."

    def add_arguments(self, parser):
        parser.add_argument("--days", type=int, default=None)
        parser.add_argument("--dry-run", action="store_true")

    def handle(self, *args, **opts):
        days = opts["days"] if opts["days"] is not None else getattr(settings, "INBOX_RETENTION_DAYS", 180)
        try:
            n_msg, n_thr = purge(days, opts["dry_run"])
        except ValueError as exc:
            raise CommandError(str(exc))
        verb = "would delete" if opts["dry_run"] else "deleted"
        self.stdout.write(f"purge_inbox: {verb} {n_msg} messages and {n_thr} empty threads (older than {days} days)")
        n_tl = timeline.purge_inbox_entries(days, opts["dry_run"])  # C3: timeline entries follow the same window
        self.stdout.write(f"purge_inbox: {verb} {n_tl} timeline entries")
