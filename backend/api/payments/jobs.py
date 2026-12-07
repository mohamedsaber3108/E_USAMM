"""P07 T11: expire pending orders after ORDER_EXPIRY_MINUTES (rq job).

Everything here is a no-op while ORDER_EXPIRY_ENABLED is off. Only orders in
status "pending" are touched: paid, failed, refunded (and every other status)
are never changed.
"""
import logging
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django_rq import job

from .models import Order
from .money import from_minor, to_minor

logger = logging.getLogger(__name__)


def _enabled():
    return bool(getattr(settings, "ORDER_EXPIRY_ENABLED", False))


def _minutes():
    return int(getattr(settings, "ORDER_EXPIRY_MINUTES", 30))


def lock_until(now=None):
    """Price-lock end for a new order, or None while the flag is off."""
    if not _enabled():
        return None
    return (now or timezone.now()) + timedelta(minutes=_minutes())


def requote(order):
    """Current price (Decimal, order currency) for the order's item, from the live source.

    Promo codes are not re-applied: the buyer re-enters one on the new checkout.
    Returns None if the item is gone or no longer for sale.
    """
    if order.item_type == "bundle_v2":
        from api.bundles.adapter import SOURCE_BUNDLE, get_bundle
        if order.bundle_v2_id is None:
            return None
        view = get_bundle(SOURCE_BUNDLE, order.bundle_v2_id)
        if view is None or not view.is_purchasable:
            return None
        return from_minor(view.price_minor, view.currency)
    item = order.course if order.item_type == "course" else order.bundle
    if item is None:
        return None
    if order.item_type == "course" and getattr(item, "status", "") != "published":
        return None
    # Shared money helper: HALF_UP rounding to the currency's minor units.
    return from_minor(to_minor(Decimal(item.price or 0), order.currency), order.currency)


@job("default")
def expire_pending_orders(now=None):
    """Mark pending orders past their window as expired. Returns how many.

    Window: price_locked_until if set, else created_at + ORDER_EXPIRY_MINUTES.
    Safe to run twice: expired orders are no longer pending.
    """
    if not _enabled():
        return 0
    now = now or timezone.now()
    cutoff = now - timedelta(minutes=_minutes())
    ids = list(
        Order.objects.filter(status="pending")
        .filter(
            Q(price_locked_until__lte=now)
            | Q(price_locked_until__isnull=True, created_at__lte=cutoff)
        )
        .values_list("pk", flat=True)
    )
    expired = 0
    for pk in ids:
        with transaction.atomic():
            # Re-read under a lock: a payment may have landed since the query.
            order = Order.objects.select_for_update().filter(pk=pk, status="pending").first()
            if order is None:
                continue
            order.status = "expired"
            order.save(update_fields=["status", "updated_at"])
            expired += 1
    if expired:
        logger.info("Expired %s pending order(s)", expired)
    return expired
