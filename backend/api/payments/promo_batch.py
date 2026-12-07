"""
Promo batch tools (P07-S2-T11). Staff only, behind PROMO_BATCH_TOOLS_ENABLED (default off).

  generate_batch()   make N random single-purpose PromoCode rows in one transaction.
  impact_preview()   what a proposed discount would have cost on past paid orders.

Stacking rule: one code per order. The checkout takes a single promo_code, and
promo.quote() prices that one code on the full price, so two discounts are never
added together. The preview below states the same rule.

Brute-force limit: unchanged. Codes are 10 characters from a 30-character alphabet
(about 5.9e14 values) and the preview and checkout routes are throttled per user
(throttles.PromoPreviewThrottle, PromoCheckoutThrottle).

Money is read and written through api.payments.money (integer minor units).
"""
import secrets
from datetime import timedelta
from decimal import Decimal, ROUND_HALF_UP

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from .models import Order, PromoCode
from .money import Money, to_minor

STACKING_RULE = "one_code_per_order"
MAX_BATCH = 500
CODE_LENGTH = 10
# No 0/O/1/I/L/U look-alikes, so a code read aloud or typed by hand is not misread.
ALPHABET = "ABCDEFGHJKMNPQRSTVWXYZ23456789"
PREFIX_MAX = 20


class BatchError(ValueError):
    pass


def enabled() -> bool:
    return bool(getattr(settings, "PROMO_BATCH_TOOLS_ENABLED", False))


INT_MAX = 2147483647  # PositiveIntegerField ceiling


def _money_decimal(value, name, max_digits):
    """Finite Decimal, at most 2 decimals, inside the DecimalField(max_digits, 2) range."""
    if isinstance(value, bool) or not isinstance(value, (str, int, float, Decimal)):
        raise BatchError(f"{name} must be a number.")
    try:
        number = Decimal(str(value).strip())
    except Exception:
        raise BatchError(f"{name} must be a number.")
    if not number.is_finite():
        raise BatchError(f"{name} must be a finite number.")
    if abs(number) >= Decimal(10) ** (max_digits - 2):
        raise BatchError(f"{name} is too large.")
    if number.as_tuple().exponent < -2 and number != number.quantize(Decimal("0.01")):
        raise BatchError(f"{name} can have at most 2 decimal places.")
    return number


def _clean_prefix(prefix) -> str:
    if not isinstance(prefix, str):
        raise BatchError("The prefix must be text.")
    prefix = PromoCode.normalize(prefix)
    if len(prefix) > PREFIX_MAX or not all(c.isalnum() or c == "-" for c in prefix):
        raise BatchError("The prefix may hold letters, digits and dashes, up to 20 characters.")
    return prefix


def _check_discount(discount_type, value):
    if discount_type not in ("percent", "fixed"):
        raise BatchError("discount_type must be percent or fixed.")
    value = _money_decimal(value, "discount_value", 8)
    if discount_type == "percent" and not (0 < value <= 100):
        raise BatchError("A percent discount must be above 0 and at most 100.")
    if discount_type == "fixed" and value <= 0:
        raise BatchError("A fixed discount must be above 0.")
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _min_order(value):
    number = _money_decimal(value or 0, "min_order_amount", 10)
    if number < 0:
        raise BatchError("min_order_amount cannot be negative.")
    return number


def _random_code(prefix):
    body = "".join(secrets.choice(ALPHABET) for _ in range(CODE_LENGTH))
    return f"{prefix}-{body}" if prefix else body


def generate_batch(*, count, prefix="", discount_type, discount_value, currency="EGP",
                   min_order_amount=0, max_uses=1, per_user_limit=1,
                   starts_at=None, expires_at=None):
    """Create `count` codes. All or none. Returns the list of code strings."""
    if isinstance(count, bool) or not isinstance(count, int) or not (1 <= count <= MAX_BATCH):
        raise BatchError(f"count must be a whole number from 1 to {MAX_BATCH}.")
    prefix = _clean_prefix(prefix)
    value = _check_discount(discount_type, discount_value)
    if currency != "EGP":
        raise BatchError("Only EGP codes are supported.")  # same rule as promo._discounted
    if max_uses is not None and (
            isinstance(max_uses, bool) or not isinstance(max_uses, int) or not (1 <= max_uses <= INT_MAX)):
        raise BatchError("max_uses must be a whole number from 1 to 2147483647.")
    if isinstance(per_user_limit, bool) or not isinstance(per_user_limit, int) \
            or not (1 <= per_user_limit <= INT_MAX):
        raise BatchError("per_user_limit must be a whole number from 1 to 2147483647.")
    min_order = _min_order(min_order_amount)
    try:
        if starts_at and expires_at and expires_at <= starts_at:
            raise BatchError("expires_at must be after starts_at.")
    except TypeError:
        raise BatchError("starts_at and expires_at must both have a time zone, or both none.")

    with transaction.atomic():
        codes = set()
        while len(codes) < count:
            codes.add(_random_code(prefix))
        taken = set(
            PromoCode.objects.filter(code__in=codes).values_list("code", flat=True)
        )
        # A clash with an old code is a one in 1e14 event; draw again for those only.
        while taken:
            codes -= taken
            while len(codes) < count:
                codes.add(_random_code(prefix))
            taken = set(PromoCode.objects.filter(code__in=codes).values_list("code", flat=True))
        PromoCode.objects.bulk_create([
            PromoCode(
                code=c, discount_type=discount_type, discount_value=value, currency=currency,
                min_order_amount=min_order, max_uses=max_uses, per_user_limit=per_user_limit,
                starts_at=starts_at, expires_at=expires_at, is_active=True,
            )
            for c in sorted(codes)
        ])
    return sorted(codes)


def _discount_minor(amount_minor, discount_type, value):
    """Discount in minor units on one order. Never more than the order. HALF_UP rounding."""
    if discount_type == "percent":
        cut = (Decimal(amount_minor) * value / Decimal(100)).quantize(Decimal(1), rounding=ROUND_HALF_UP)
        cut = int(cut)
    else:
        cut = to_minor(value, "EGP")
    return max(0, min(cut, amount_minor))


def impact_preview(*, discount_type, discount_value, min_order_amount=0, days=30):
    """
    Replay the discount on paid EGP orders of the last `days` days. Read-only.
    The result is an estimate: it assumes every eligible order would have used the code.
    """
    value = _check_discount(discount_type, discount_value)
    if not isinstance(days, int) or not (1 <= days <= 365):
        raise BatchError("days must be a whole number from 1 to 365.")
    floor_minor = to_minor(_min_order(min_order_amount), "EGP")
    since = timezone.now() - timedelta(days=days)
    qs = Order.objects.filter(
        status__in=["paid", "partially_refunded", "refunded"], currency="EGP",
        paid_at__gte=since, amount_minor__gt=0, amount_minor__gte=floor_minor,
    ).values_list("amount_minor", flat=True)
    orders = revenue = discount = 0
    for amount_minor in qs.iterator():
        orders += 1
        revenue += amount_minor
        discount += _discount_minor(amount_minor, discount_type, value)
    return {
        "days": days,
        "stacking_rule": STACKING_RULE,
        "eligible_orders": orders,
        "revenue": Money(revenue, "EGP").to_dict(),
        "discount": Money(discount, "EGP").to_dict(),
        "revenue_after": Money(revenue - discount, "EGP").to_dict(),
        "estimate": True,
    }
