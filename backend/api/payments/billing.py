"""
BillingService — minimal subscription lifecycle facade.

The architecture lock chose a lightweight in-DB subscription model over Kill Bill
(complexity > current need). All subscription logic flows through this facade so
a future migration to a dedicated billing engine touches only this file.

Scope today: start, renew, cancel (at period end or immediately), grace handling,
expiry. Proration and coupons are deferred (documented in the lock).
"""

from __future__ import annotations

import logging
from datetime import timedelta

from django.utils import timezone

from .models import Plan, Subscription

logger = logging.getLogger(__name__)


def _period_delta(plan: Plan) -> timedelta:
    return timedelta(days=365) if plan.interval == "annual" else timedelta(days=30)


class BillingService:
    @staticmethod
    def start(user, plan: Plan, order=None) -> Subscription:
        """Start (or restart) a subscription for a user on a plan."""
        now = timezone.now()
        trialing = plan.trial_days > 0
        period_end = now + (timedelta(days=plan.trial_days) if trialing else _period_delta(plan))

        sub, _created = Subscription.objects.get_or_create(
            user=user, plan=plan,
            defaults={
                "status": "trialing" if trialing else "active",
                "current_period_start": now,
                "current_period_end": period_end,
                "last_order": order,
            },
        )
        # Reactivate a previously cancelled/expired subscription.
        if sub.status in ("cancelled", "expired"):
            sub.status = "trialing" if trialing else "active"
            sub.current_period_start = now
            sub.current_period_end = period_end
            sub.cancel_at_period_end = False
            sub.cancelled_at = None
            sub.last_order = order
            sub.save()
        return sub

    @staticmethod
    def renew(sub: Subscription, order=None) -> Subscription:
        """Advance the period after a successful renewal payment."""
        now = timezone.now()
        base = sub.current_period_end if (sub.current_period_end and sub.current_period_end > now) else now
        sub.current_period_start = now
        sub.current_period_end = base + _period_delta(sub.plan)
        sub.status = "active"
        if order:
            sub.last_order = order
        sub.save(update_fields=[
            "current_period_start", "current_period_end", "status", "last_order", "updated_at",
        ])
        return sub

    @staticmethod
    def cancel(sub: Subscription, *, at_period_end: bool = True) -> Subscription:
        """Cancel a subscription (at period end by default, or immediately)."""
        now = timezone.now()
        if at_period_end:
            sub.cancel_at_period_end = True
            # Access continues until current_period_end.
        else:
            sub.status = "cancelled"
            sub.cancelled_at = now
        sub.save(update_fields=["cancel_at_period_end", "status", "cancelled_at", "updated_at"])
        return sub

    @staticmethod
    def process_period_end(sub: Subscription) -> Subscription:
        """
        Transition a subscription whose period has ended:
          - cancel_at_period_end -> cancelled
          - otherwise enter grace, then expire after grace_days.
        Intended to be called by a scheduled job (django-rq).
        """
        now = timezone.now()
        if not sub.current_period_end or sub.current_period_end > now:
            return sub

        if sub.cancel_at_period_end:
            sub.status = "cancelled"
            sub.cancelled_at = now
            sub.save(update_fields=["status", "cancelled_at", "updated_at"])
            return sub

        grace_deadline = sub.current_period_end + timedelta(days=sub.plan.grace_days)
        if now <= grace_deadline:
            if sub.status != "grace":
                sub.status = "grace"
                sub.save(update_fields=["status", "updated_at"])
        else:
            sub.status = "expired"
            sub.save(update_fields=["status", "updated_at"])
        return sub
