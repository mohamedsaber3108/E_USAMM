"""P19-A5-T1: which mailbox sends a cohort's mail.

P20 and P24 own the mailbox model and the adapters. This module only chooses a
row: the cohort's own, then its program's. None means the platform default.
A mailbox that is inactive or paused is skipped, so mail never goes through a
box staff turned off.
"""
from django.utils import timezone


def _usable(box, now):
    return box is not None and box.is_active and not (box.paused_until and box.paused_until > now)


def mailbox_for_cohort(cohort, now=None):
    now = now or timezone.now()
    for box in (cohort.default_mailbox, cohort.program.default_mailbox):
        if _usable(box, now):
            return box
    return None


def adapter_for_cohort(cohort, **fakes):
    """The P20 adapter for the chosen mailbox, or None when the platform default applies."""
    from services.mailbox_adapters import get_adapter

    box = mailbox_for_cohort(cohort)
    return get_adapter(box, **fakes) if box is not None else None
