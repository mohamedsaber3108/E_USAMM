"""
D5 / P24-A4-T5: partner attribution for orders. Flag PARTNER_ATTRIBUTION_ENABLED (default off).

Rules:
- Attribution is written only for a NEW order (not yet paid, never paid before) and only once.
- It never touches an order's amount or status. The report reads order amounts as they are.
- With the flag off nothing is written and the admin API answers 404.
- A failure here is logged and never breaks order creation.
"""
import logging

from django.conf import settings
from django.db import transaction
from django.db.models import Count, Q, Sum
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import OrderAttribution, PartnerPromoLink, PromoRedemption

logger = logging.getLogger(__name__)

_NEW_STATUSES = ("created", "pending", "requires_action", "processing", "authorized")


def enabled() -> bool:
    return bool(getattr(settings, "PARTNER_ATTRIBUTION_ENABLED", False))


def _is_new(order) -> bool:
    return order.paid_at is None and order.status in _NEW_STATUSES


def attribute_order(order, partner=None, promo=None, source="promo"):
    """Credit `order` to a partner. Returns the OrderAttribution, or None when not recorded.

    partner is taken from the promo code's link when not given. Existing attribution is kept.
    """
    if not enabled() or not _is_new(order):
        return None
    if partner is None and promo is not None:
        link = PartnerPromoLink.objects.select_related("partner").filter(promo=promo).first()
        partner = link.partner if link else None
    if partner is None or not partner.is_active:
        return None
    with transaction.atomic():
        row, _ = OrderAttribution.objects.get_or_create(
            order=order, defaults={"partner": partner, "promo": promo, "source": source}
        )
    return row


@receiver(post_save, sender=PromoRedemption, dispatch_uid="d5_partner_attribution")
def _on_redemption_created(sender, instance, created, **kwargs):
    if not created or not enabled():
        return
    try:
        attribute_order(instance.order, promo=instance.promo, source="promo")
    except Exception:  # never break checkout for a reporting feature
        logger.exception("partner attribution failed for order %s", instance.order_id)


def partner_report(partner_id=None):
    """Per partner and currency: attributed orders, paid orders, revenue (paid, minor units)."""
    qs = OrderAttribution.objects.all()
    if partner_id is not None:
        qs = qs.filter(partner_id=partner_id)
    rows = (
        qs.values("partner_id", "partner__name", "partner__slug", "order__currency")
        .annotate(
            orders=Count("id"),
            paid_orders=Count("id", filter=Q(order__status="paid")),
            revenue_minor=Sum("order__amount_minor", filter=Q(order__status="paid")),
        )
        .order_by("partner__name", "order__currency")
    )
    return [
        {
            "partner_id": r["partner_id"], "partner": r["partner__name"], "slug": r["partner__slug"],
            "currency": r["order__currency"], "orders": r["orders"], "paid_orders": r["paid_orders"],
            "revenue_minor": int(r["revenue_minor"] or 0),
        }
        for r in rows
    ]
