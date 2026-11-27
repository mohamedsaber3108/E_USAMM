"""
Promotion redemption (T-31).

- `quote()`   validates a code for a user and returns the discounted price. It
              never counts a use. Used by the checkout (order path).
- `redeem_for_order()`  counts the use. Called from Order.mark_paid inside the
              same transaction as the paid-state change.
- `reverse_for_order()` undoes the count when a paid order is refunded.

Order model: api.payments.models.Order. Paid-state hook: Order.mark_paid().
"""

from decimal import Decimal

from django.db import IntegrityError, transaction
from django.db.models import F, Q
from django.utils import timezone

from api.payments.pricing import PricingError, apply_discount

from .models import BundlePromotion, PromotionRedemption

# One answer for unknown, expired, inactive and used-up codes, so codes cannot be guessed.
GENERIC_MESSAGE = "This promotion code cannot be used."
ALREADY_USED_MESSAGE = "You have already used this promotion code."
USED_UP_AT_PAYMENT_MESSAGE = (
    "This promotion code was used up before your payment finished. "
    "The order was not completed. If you were charged, the money will be returned to you within 7 working days. Please start a new order."
)


class PromotionRefused(Exception):
    """The promotion cannot be used. `str(exc)` is a message safe to show the user."""


def _discounted_price(promotion, price, currency):
    """Discounted whole-EGP price, floored at the platform minimum (cost floor)."""
    if currency != "EGP":
        raise PromotionRefused(GENERIC_MESSAGE)
    try:
        if promotion.promotion_type == "percentage":
            return apply_discount(price, percent=Decimal(promotion.discount_value))
        if promotion.promotion_type == "fixed":
            return apply_discount(price, amount=Decimal(promotion.discount_value))
    except PricingError:
        raise PromotionRefused(GENERIC_MESSAGE)
    raise PromotionRefused(GENERIC_MESSAGE)  # buy_one_get_one is not supported on orders


def quote(user, code, price, currency):
    """
    Validate `code` for `user` and return (promotion, discounted_price). No count.
    Stack cap: the checkout takes one code per order, and a code that is
    scoped to specific bundles does not apply to checkout items (different model).
    """
    code = (code or "").strip()
    promotion = BundlePromotion.objects.filter(code=code).first() if code else None
    if promotion is None or not promotion.is_valid() or promotion.bundle_type != "all":
        raise PromotionRefused(GENERIC_MESSAGE)
    if PromotionRedemption.objects.filter(user=user, promotion=promotion).exists():
        raise PromotionRefused(ALREADY_USED_MESSAGE)
    return promotion, _discounted_price(promotion, price, currency)


def redeem_for_order(order):
    """
    Count one use for the order's promotion. Call inside transaction.atomic().
    Raises PromotionRefused (and the caller's transaction must roll back) when
    the code is used up or the user already used it.
    """
    promotion_id = (order.metadata or {}).get("promotion_id")
    if not promotion_id:
        return
    if PromotionRedemption.objects.filter(order=order).exists():
        return  # already counted for this order

    # One conditional UPDATE: counts only while uses_count < max_uses.
    # (max_uses null or 0 means unlimited, same as BundlePromotion.is_valid.)
    counted = BundlePromotion.objects.filter(pk=promotion_id, is_active=True).filter(
        Q(max_uses__isnull=True) | Q(max_uses=0) | Q(uses_count__lt=F("max_uses"))
    ).update(uses_count=F("uses_count") + 1)
    if not counted:
        raise PromotionRefused(USED_UP_AT_PAYMENT_MESSAGE)

    try:
        with transaction.atomic():
            PromotionRedemption.objects.create(
                user=order.user, promotion_id=promotion_id, order=order
            )
    except IntegrityError:
        raise PromotionRefused(ALREADY_USED_MESSAGE)


def reverse_for_order(order):
    """Give the use back and mark the redemption reversed. Safe to call twice."""
    with transaction.atomic():
        redemption = (
            PromotionRedemption.objects.select_for_update()
            .filter(order=order, reversed=False)
            .first()
        )
        if redemption is None:
            return False
        BundlePromotion.objects.filter(pk=redemption.promotion_id, uses_count__gt=0).update(
            uses_count=F("uses_count") - 1
        )
        redemption.reversed = True
        redemption.reversed_at = timezone.now()
        redemption.save(update_fields=["reversed", "reversed_at"])
    return True
