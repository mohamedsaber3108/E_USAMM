"""
Payment funnel events (P07-S2-T14). Everything is behind PAYMENT_FUNNEL_ENABLED (default off).

  record()   best effort: a failure here is logged and never stops a payment.
  report()   counts per stage for the admin screen, read from the event table only.

Stages in order: pricing_viewed, checkout_started, promo_applied, order_paid, receipt_issued.
The server writes every stage except pricing_viewed, which the checkout page reports.
"""
import logging
from datetime import timedelta

from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import Count
from django.utils import timezone

from .models import PaymentFunnelEvent

logger = logging.getLogger(__name__)

STAGES = [s for s, _ in PaymentFunnelEvent.STAGES]
# pricing_viewed is the only stage a client may report. The rest come from server state.
CLIENT_STAGES = ("pricing_viewed",)
VIEW_DEDUPE = timedelta(hours=1)


def enabled() -> bool:
    return bool(getattr(settings, "PAYMENT_FUNNEL_ENABLED", False))


def record(stage, user, order=None, item_type="", item_id="", amount_minor=0, currency="EGP"):
    """Write one event. Returns the row, or None when off, duplicate or failed."""
    if not enabled() or stage not in STAGES or user is None:
        return None
    try:
        if order is not None:
            item_type = item_type or order.item_type
            amount_minor = order.amount_minor
            currency = order.currency
        with transaction.atomic():  # savepoint: a clash must not break the caller's transaction
            if order is None and stage == "pricing_viewed":
                recent = PaymentFunnelEvent.objects.filter(
                    stage=stage, user=user, item_type=item_type, item_id=str(item_id),
                    created_at__gte=timezone.now() - VIEW_DEDUPE)
                if recent.exists():
                    return None
            return PaymentFunnelEvent.objects.create(
                stage=stage, user=user, order=order, item_type=item_type,
                item_id=str(item_id)[:20], amount_minor=amount_minor, currency=currency)
    except IntegrityError:
        return None  # same order and stage already recorded
    except Exception:
        logger.error("funnel event %s not recorded", stage, exc_info=True)
        return None


def report(days=30):
    """Per stage: events, people, and the share of the previous stage's people."""
    since = timezone.now() - timedelta(days=days)
    rows = {
        r["stage"]: r for r in PaymentFunnelEvent.objects.filter(created_at__gte=since)
        .values("stage").annotate(events=Count("id"), people=Count("user", distinct=True))
    }
    out, prev = [], None
    for stage in STAGES:
        row = rows.get(stage, {})
        people = row.get("people", 0)
        side_step = stage == "promo_applied"  # optional, so it is not a step of the main chain
        out.append({
            "stage": stage,
            "events": row.get("events", 0),
            "people": people,
            # None when the step before had nobody: no number is better than a made-up one.
            "of_previous_pct": None if side_step or not prev else round(100 * people / prev, 1),
        })
        if not side_step:
            prev = people
    return {"days": days, "stages": out}
