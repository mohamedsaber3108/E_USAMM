"""
Promo engine v2 (P07 T7, ADR-P07-001). Used only while settings.PROMO_ENGINE_V2 is on.

  quote()    price a code for a user. Never counts a use.
  hold()     optional pending use; it only blocks the same user's parallel orders.
  redeem()   count the use. Called from Order.mark_paid inside its transaction.
  release()  drop a hold.
  reverse()  give the use back after a full refund.

A code string belongs to one engine. PromoCode is looked up first. If it is not
there, the old bundles.BundlePromotion is read through `legacy_promotion()`;
quote and redemption for those codes stay in api/bundles/redemption.py, which
is the only writer of BundlePromotion and PromotionRedemption. Nothing here
writes to them. One code per order, so a discount is never applied twice.
"""

from dataclasses import dataclass, field
from decimal import Decimal

from django.conf import settings
from django.db import transaction
from django.db.models import F, Q
from django.utils import timezone
from datetime import timedelta

from api.bundles import redemption as legacy
from api.bundles.models import BundlePromotion
from .models import PromoCode, PromoRedemption
from .pricing import PricingError, apply_discount

GENERIC_MESSAGE = legacy.GENERIC_MESSAGE
# "Already used" gives the same text as unknown and expired, so a user cannot
# tell a real code from a fake one (security review of PR 155).
ALREADY_USED_MESSAGE = GENERIC_MESSAGE
USED_UP_AT_PAYMENT_MESSAGE = legacy.USED_UP_AT_PAYMENT_MESSAGE


# Buyer-facing reasons (RQ-009 fix r1). Each one is about the buyer's own case or the code's
# own dates and total, never about another user. Unknown, disabled, deleted and not-yet-started
# codes all stay "invalid" so a guesser learns nothing about them.
REASON_MESSAGES = {
    "invalid": GENERIC_MESSAGE,
    "expired": "This promo code has expired.",
    "used_up": "This promo code has no uses left.",
    "not_for_item": "This promo code is not valid for this item.",
}  # "already used" stays the generic text (ALREADY_USED_MESSAGE): it would confirm the code is real.


class PromoRefused(legacy.PromotionRefused):
    """Subclass of the legacy error so Order.mark_paid handles both the same way."""

    def __init__(self, message=None, reason="invalid"):
        super().__init__(message or REASON_MESSAGES.get(reason, GENERIC_MESSAGE))
        self.reason = reason


def _invalid_reason(promo, now=None):
    now = now or timezone.now()
    if not promo.is_active or promo.deleted_at is not None:
        return "invalid"
    if promo.starts_at and now < promo.starts_at:
        return "invalid"
    if promo.expires_at and now >= promo.expires_at:
        return "expired"
    if promo.max_uses is not None and promo.uses_count >= promo.max_uses:
        return "used_up"
    return "invalid"


@dataclass
class PromoQuote:
    engine: str  # "v2" or "legacy"
    price: Decimal
    metadata: dict = field(default_factory=dict)  # merge into Order.metadata


def legacy_promotion(code):
    """Read-only adapter: the old BundlePromotion for `code`, or None."""
    code = (code or "").strip()
    return BundlePromotion.objects.filter(code=code).first() if code else None


def _discounted(promo, price, currency):
    if currency != "EGP" or (promo.currency or "EGP") != "EGP":
        raise PromoRefused(GENERIC_MESSAGE)
    value = Decimal(promo.discount_value)
    try:
        if promo.discount_type == "percent":
            # Only a 100% code may reach 0. Every other code keeps the price floor.
            return apply_discount(price, percent=value, allow_below_minimum=(value == 100))
        if promo.discount_type == "fixed":
            return apply_discount(price, amount=value)
    except PricingError:
        raise PromoRefused(GENERIC_MESSAGE)
    raise PromoRefused(GENERIC_MESSAGE)


def _user_uses(promo, user, exclude_order=None):
    """Redeemed uses plus live holds for this user."""
    now = timezone.now()
    qs = PromoRedemption.objects.filter(promo=promo, user=user).filter(
        Q(status="redeemed") | Q(status="held", hold_expires_at__gt=now)
    )
    if exclude_order is not None:
        qs = qs.exclude(order=exclude_order)
    return qs.count()


def _in_scope(promo, item_type, item_id):
    """Empty scope = any item. A scoped code needs the caller to name the item."""
    ids = promo.scope_item_ids or []
    if not promo.scope_item_type or not ids:
        return True
    return item_type == promo.scope_item_type and item_id in ids


def _order_item_id(order):
    return {
        "course": order.course_id, "bundle": order.bundle_id, "bundle_v2": order.bundle_v2_id,
    }.get(order.item_type)


def _has_paid_before(user, exclude_order=None):
    """
    Any order that took money: paid, partly or fully refunded, or disputed. A refund does NOT
    re-open a first-purchase code (safe rule: the buyer already bought once).
    shortcut: zero-amount orders (free grants, 100% codes) do not count; revisit if abused.
    """
    from .models import Order
    qs = Order.objects.filter(
        user=user, status__in=("paid", "partially_refunded", "refunded", "disputed"), amount__gt=0
    )
    if exclude_order is not None:
        qs = qs.exclude(pk=exclude_order.pk)
    return qs.exists()


def quote(user, code, price, currency, item_type=None, item_id=None):
    """Return a PromoQuote or raise PromoRefused / PromotionRefused (same message rules)."""
    code = (code or "").strip()
    promo = (
        PromoCode.objects.filter(Q(code__iexact=code) | Q(code=PromoCode.normalize(code))).first()
        if code
        else None
    )
    if promo is None:
        try:
            legacy_promo, new_price = legacy.quote(user, code, price, currency)
        except legacy.PromotionRefused:
            raise PromoRefused(GENERIC_MESSAGE)  # also hides the legacy "already used" text
        return PromoQuote(
            "legacy",
            new_price,
            {"promotion_id": legacy_promo.pk, "promotion_code": legacy_promo.code},
        )
    price = Decimal(price)
    if not promo.is_valid():
        raise PromoRefused(reason=_invalid_reason(promo))
    if price < Decimal(promo.min_order_amount) or not _in_scope(promo, item_type, item_id):
        raise PromoRefused(reason="not_for_item")
    if promo.first_purchase_only and _has_paid_before(user):
        raise PromoRefused(GENERIC_MESSAGE)
    if _user_uses(promo, user) >= promo.per_user_limit:
        raise PromoRefused(ALREADY_USED_MESSAGE)
    new_price = Decimal(_discounted(promo, price, currency))
    return PromoQuote(
        "v2",
        new_price,
        {
            "promo_code_id": promo.pk,
            "promo_code": promo.code,
            "promo_original_amount": str(price),
            "promo_discount": str(price - new_price),
        },
    )


def hold(order):
    """Pending use for the order. Idempotent. Counts for the per-user limit only."""
    promo_id = (order.metadata or {}).get("promo_code_id")
    if not promo_id:
        return None
    with transaction.atomic():
        promo = PromoCode.objects.select_for_update().get(pk=promo_id)
        existing = PromoRedemption.objects.filter(order=order).first()
        if existing is not None:
            return existing
        if not promo.is_valid():
            raise PromoRefused(GENERIC_MESSAGE)
        if _user_uses(promo, order.user) >= promo.per_user_limit:
            raise PromoRefused(ALREADY_USED_MESSAGE)
        return PromoRedemption.objects.create(
            promo=promo,
            user=order.user,
            order=order,
            status="held",
            hold_expires_at=timezone.now() + timedelta(minutes=settings.PROMO_HOLD_MINUTES),
            discount_amount=Decimal(order.metadata.get("promo_discount", "0")),
        )


def redeem(order):
    """
    Count one use. Call inside transaction.atomic() (Order.mark_paid does).
    The code row is locked, so two payments for the last use cannot both count.
    """
    promo_id = (order.metadata or {}).get("promo_code_id")
    if not promo_id:
        return
    # Lock order (same in reverse): code row first, then the redemption row.
    promo = PromoCode.objects.select_for_update().get(pk=promo_id)
    row = PromoRedemption.objects.select_for_update().filter(order=order).first()
    if row is not None and row.status in ("redeemed", "reversed"):
        return  # already counted for this order
    if _user_uses(promo, order.user, exclude_order=order) >= promo.per_user_limit:
        raise PromoRefused(ALREADY_USED_MESSAGE)
    # Scope again, on the order's own item, under the code lock (RQ-009 fix r1): a code made for
    # item A cannot be redeemed on an order for item B, whatever the metadata says.
    if not _in_scope(promo, order.item_type, _order_item_id(order)):
        raise PromoRefused(reason="not_for_item")
    # First purchase, decided from paid orders of any kind. mark_paid holds the user's row lock,
    # so a non-promo order paying at the same time cannot slip in between check and count.
    if promo.first_purchase_only and _has_paid_before(order.user, exclude_order=order):
        raise PromoRefused(ALREADY_USED_MESSAGE)
    # Conditional UPDATE as well as the lock: counts only while a use is left.
    counted = PromoCode.objects.filter(pk=promo.pk, is_active=True, deleted_at__isnull=True).filter(
        Q(max_uses__isnull=True) | Q(uses_count__lt=F("max_uses"))
    ).update(uses_count=F("uses_count") + 1)
    if not counted:
        raise PromoRefused(USED_UP_AT_PAYMENT_MESSAGE)
    discount = Decimal(order.metadata.get("promo_discount", "0"))
    if row is None:
        PromoRedemption.objects.create(
            promo=promo, user=order.user, order=order, status="redeemed", discount_amount=discount
        )
    else:
        row.status = "redeemed"
        row.hold_expires_at = None
        row.save(update_fields=["status", "hold_expires_at", "updated_at"])


def release(order):
    """Drop a hold. Returns True if a hold was released."""
    return bool(
        PromoRedemption.objects.filter(order=order, status="held").update(
            status="released", updated_at=timezone.now()
        )
    )


def reverse(order):
    """Give the use back and mark the row reversed. Safe to call twice."""
    with transaction.atomic():
        # Same lock order as redeem: code row first, then the redemption row.
        promo_id = (
            PromoRedemption.objects.filter(order=order, status="redeemed")
            .values_list("promo_id", flat=True)
            .first()
        )
        if promo_id is None:
            return False
        PromoCode.objects.select_for_update().get(pk=promo_id)
        row = (
            PromoRedemption.objects.select_for_update()
            .filter(order=order, status="redeemed")
            .first()
        )
        if row is None:
            return False
        PromoCode.objects.filter(pk=row.promo_id, uses_count__gt=0).update(
            uses_count=F("uses_count") - 1
        )
        row.status = "reversed"
        row.save(update_fields=["status", "updated_at"])
    return True
