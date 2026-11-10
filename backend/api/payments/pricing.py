"""
Centralized course pricing service — the ONE place pricing rules live.

CANONICAL RULES
  * EGP is the single source of truth. A course's base price is stored once, in
    EGP, as a whole number, in `Course.price`. Prices in every other currency are
    DERIVED on demand from that number — they are never stored per currency.
  * A purchasable (paid) course may only use one of the approved price points
    (`settings.COURSE_PRICE_POINTS`, default 200/250/300/350/400/450 EGP).
  * Conversion is display-only and goes EGP -> target directly (no USD pivot,
    no compounding). Rates come from the existing FX layer
    (`api.payments.fx.CurrencyConversionService`: admin-managed `ExchangeRate`
    rows today, a live provider later). If a rate is missing/stale the quote for
    that currency is marked unavailable and callers fall back to EGP.
  * Nothing in this module ever writes a price. Converting can never change the
    EGP base price.

Everything that needs to validate a price, build a multi-currency quote, or
clear price-dependent caches should call this module instead of re-implementing
the logic (admin API, Django admin, serializers, management commands, tests).
"""

from __future__ import annotations

import logging
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Iterable, Optional

from django.conf import settings
from django.core.cache import cache

from .fx import CurrencyConversionService
from .money import BASE_CURRENCY, MoneyError, minor_units, to_minor

logger = logging.getLogger(__name__)

# pricing_type values whose `price` is an actual charged base price.
PURCHASABLE_TYPES = ("one_time", "both")
FREE_TYPE = "free"
# Subscription-only courses are priced by plan, not by `Course.price`.
SUBSCRIPTION_TYPE = "subscription"
VALID_PRICING_TYPES = (FREE_TYPE, "one_time", SUBSCRIPTION_TYPE, "both")
# Legacy vocabulary written by older admin endpoints ('paid' is not a model choice).
_PRICING_TYPE_ALIASES = {"paid": "one_time"}

DEFAULT_PRICE_POINTS = (200, 250, 300, 350, 400, 450)

CATALOG_VERSION_KEY = "course_catalog_version"
FEATURED_CACHE_KEY = "featured_courses"


class PricingError(ValueError):
    """A pricing rule was violated. `code` is stable and machine-readable."""

    def __init__(self, message: str, code: str = "invalid_price"):
        super().__init__(message)
        self.code = code
        self.message = message


# ── approved price ladder ────────────────────────────────────────────────────

def approved_price_points() -> tuple[int, ...]:
    """The approved EGP price ladder, ascending (configurable via settings)."""
    raw = getattr(settings, "COURSE_PRICE_POINTS", None) or DEFAULT_PRICE_POINTS
    points = sorted({int(p) for p in raw if int(p) > 0})
    return tuple(points) or DEFAULT_PRICE_POINTS


def min_course_price() -> int:
    return approved_price_points()[0]


def max_course_price() -> int:
    return approved_price_points()[-1]


# ── validation ───────────────────────────────────────────────────────────────

def normalize_whole_price(value) -> int:
    """
    Coerce `value` to a whole, non-negative integer or raise PricingError.

    Accepts int, an integral Decimal/float ('250', 250, Decimal('250.00'), 250.0)
    and digit strings. Rejects bool, None, blanks, NaN/Inf, negatives and any
    fractional value (e.g. 249.99) — "no decimals" is a hard rule.
    """
    if isinstance(value, bool) or value is None:
        raise PricingError("A price is required.", "missing_price")
    if isinstance(value, str):
        value = value.strip()
        if not value:
            raise PricingError("A price is required.", "missing_price")
    try:
        dec = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise PricingError(f"'{value}' is not a valid number.", "invalid_price")
    if not dec.is_finite():
        raise PricingError("Price must be a finite number.", "invalid_price")
    if dec < 0:
        raise PricingError("Price cannot be negative.", "negative_price")
    if dec != dec.to_integral_value():
        raise PricingError(
            "Price must be a whole number of EGP (decimals are not allowed).",
            "fractional_price",
        )
    return int(dec)


def validate_course_base_price(value) -> int:
    """
    Validate a purchasable course's EGP base price. Returns the whole-number
    price or raises PricingError. Only the approved price points are accepted.
    """
    price = normalize_whole_price(value)
    points = approved_price_points()
    if price < points[0]:
        raise PricingError(
            f"Price {price} EGP is below the minimum of {points[0]} EGP.",
            "below_minimum",
        )
    if price > points[-1]:
        raise PricingError(
            f"Price {price} EGP is above the maximum standard price of {points[-1]} EGP.",
            "above_maximum",
        )
    if price not in points:
        allowed = ", ".join(str(p) for p in points)
        raise PricingError(
            f"Price {price} EGP is not an approved price point. Allowed: {allowed}.",
            "not_approved_price",
        )
    return price


def is_approved_course_price(value) -> bool:
    try:
        validate_course_base_price(value)
        return True
    except PricingError:
        return False


def normalize_pricing_type(value: Optional[str]) -> str:
    """Map legacy aliases ('paid') onto real model choices; reject unknowns."""
    v = (value or "").strip().lower()
    v = _PRICING_TYPE_ALIASES.get(v, v)
    if v not in VALID_PRICING_TYPES:
        raise PricingError(
            f"Unknown pricing type '{value}'. Allowed: {', '.join(VALID_PRICING_TYPES)}.",
            "invalid_pricing_type",
        )
    return v


def evaluate_course_pricing(pricing_type, price, currency=BASE_CURRENCY) -> list[dict]:
    """
    Return the list of rule violations for a course's pricing fields
    (`[{code, message}]`; empty = valid). Never raises.
    """
    issues: list[dict] = []

    def add(code, message):
        issues.append({"code": code, "message": message})

    try:
        ptype = normalize_pricing_type(pricing_type)
    except PricingError as e:
        add(e.code, e.message)
        return issues
    if ptype != (pricing_type or "").strip().lower():
        add("legacy_pricing_type", f"Legacy pricing type '{pricing_type}' should be '{ptype}'.")

    if (currency or "").upper() != BASE_CURRENCY:
        add("non_base_currency", f"Base price must be stored in {BASE_CURRENCY}, found '{currency}'.")

    if ptype == SUBSCRIPTION_TYPE:
        return issues  # priced by subscription plan, not Course.price

    if ptype == FREE_TYPE:
        try:
            if price is not None and normalize_whole_price(price) != 0:
                add("free_with_price", "A free course must have a price of 0.")
        except PricingError as e:
            add(e.code, e.message)
        return issues

    # purchasable
    if price is None or (not isinstance(price, bool) and Decimal(str(price or 0)) == 0):
        add("missing_price", "A paid course needs a base price.")
        return issues
    try:
        validate_course_base_price(price)
    except PricingError as e:
        add(e.code, e.message)
    return issues


def course_price_issues(course) -> list[dict]:
    return evaluate_course_pricing(course.pricing_type, course.price, course.currency)


# ── discounts ────────────────────────────────────────────────────────────────

def apply_discount(
    base_price,
    *,
    percent: Optional[Decimal] = None,
    amount: Optional[Decimal] = None,
    allow_below_minimum: bool = False,
) -> int:
    """
    Compute a discounted EGP price as a whole number. The result is FLOORED at
    the minimum approved price: a discount can never take a paid course below
    `min_course_price()` unless the caller explicitly passes
    `allow_below_minimum=True` (reserved for an explicitly approved promotional
    policy). No discount mechanism is wired into checkout today; any future one
    must go through this function.
    """
    base = normalize_whole_price(base_price)
    discounted = Decimal(base)
    if percent is not None:
        pct = Decimal(str(percent))
        if pct < 0 or pct > 100:
            raise PricingError("Discount percent must be between 0 and 100.", "invalid_discount")
        discounted -= discounted * pct / Decimal(100)
    if amount is not None:
        amt = Decimal(str(amount))
        if amt < 0:
            raise PricingError("Discount amount cannot be negative.", "invalid_discount")
        discounted -= amt
    result = max(int(discounted.quantize(Decimal(1), rounding=ROUND_HALF_UP)), 0)
    if not allow_below_minimum:
        # Floor at the platform minimum, but never above the original price: a
        # discount must not be able to RAISE a (legacy, sub-minimum) price.
        result = max(result, min(min_course_price(), base))
    return result


# ── multi-currency quotes (derived, display-only) ────────────────────────────

def _display_decimals(currency: str) -> int:
    configured = int(getattr(settings, "PRICE_DISPLAY_DECIMALS", 2))
    return max(0, min(configured, minor_units(currency)))


def _supported_display_currencies(currencies: Optional[Iterable[str]]) -> list[str]:
    candidates = list(currencies) if currencies else CurrencyConversionService.display_currencies()
    out = []
    for cur in candidates:
        cur = cur.upper()
        try:
            minor_units(cur)
        except MoneyError:
            logger.info("Skipping unsupported display currency %s", cur)
            continue
        if cur not in out:
            out.append(cur)
    return out


def quote(base_price, currencies: Optional[Iterable[str]] = None) -> dict:
    """
    Build the equivalent price of `base_price` (whole EGP) in every supported
    display currency, keyed by currency code.

    EGP is always present and exact. Each other currency is derived from the
    EGP integer with the current rate and ROUND_HALF_UP at the configured
    display precision. If no usable rate exists the entry has
    `available=False, amount=None` and the caller must show EGP instead.

    Read-only: never mutates the base price.
    """
    base = normalize_whole_price(base_price)
    base_minor = to_minor(Decimal(base), BASE_CURRENCY)
    quotes: dict[str, dict] = {}
    for cur in _supported_display_currencies(currencies):
        if cur == BASE_CURRENCY:
            quotes[cur] = {
                "currency": cur,
                "amount": str(base),
                "amount_minor": base_minor,
                "available": True,
                "converted": False,
                "is_base": True,
                "is_display_only": False,
                "rate": None,
                "rate_source": "base",
                "rate_timestamp": None,
            }
            continue

        resolved = CurrencyConversionService.get_rate(cur)
        rate = resolved[0] if resolved else None
        if not resolved or rate is None or rate <= 0:
            quotes[cur] = {
                "currency": cur, "amount": None, "amount_minor": None,
                "available": False, "converted": False, "is_base": False,
                "is_display_only": True, "rate": None,
                "rate_source": "fallback", "rate_timestamp": None,
            }
            continue

        decimals = _display_decimals(cur)
        exp = Decimal(1).scaleb(-decimals)
        amount = (Decimal(base) * rate).quantize(exp, rounding=ROUND_HALF_UP)
        quotes[cur] = {
            "currency": cur,
            "amount": f"{amount:.{decimals}f}",
            "amount_minor": to_minor(amount, cur),
            "available": True,
            "converted": True,
            "is_base": False,
            "is_display_only": True,
            "rate": str(rate),
            "rate_source": resolved[1],
            "rate_timestamp": resolved[2],
        }
    return quotes


# ── API payload shared by every serializer ───────────────────────────────────

def is_free_course(pricing_type, price) -> bool:
    """Same rule checkout uses: explicit 'free', or a non-positive price."""
    try:
        non_positive = Decimal(str(price or 0)) <= 0
    except (InvalidOperation, ValueError):
        non_positive = True
    return (pricing_type or "").strip().lower() == FREE_TYPE or non_positive


def course_price_payload(course) -> dict:
    """
    The pricing fields every course API response carries, computed in one place:
      currency        always the canonical base currency
      is_free         same rule as checkout
      base_price_egp  whole-number EGP price (None when free / unparseable)
      price_quotes    derived equivalents per display currency ({} when free)
    """
    free = is_free_course(course.pricing_type, course.price)
    base_price = None
    quotes: dict = {}
    if not free:
        try:
            base_price = normalize_whole_price(course.price)
            quotes = quote(base_price)
        except PricingError:
            # A legacy fractional price: expose it honestly, derive nothing.
            base_price = None
    return {
        "currency": BASE_CURRENCY,
        "is_free": free,
        "base_price_egp": base_price,
        "price_quotes": quotes,
    }


# ── cache invalidation ───────────────────────────────────────────────────────

def get_catalog_cache_version() -> int:
    """Version token baked into the catalog cache key (bump = instant invalidation)."""
    return cache.get(CATALOG_VERSION_KEY) or 1


def invalidate_price_caches() -> None:
    """
    Drop every cache that can hold a stale price: the catalog list responses
    (via version bump — no cache flush, so unrelated keys are untouched), the
    featured-courses object cache, and the resolved FX rates.
    Call after ANY price or exchange-rate change, including bulk updates that
    bypass model signals.
    """
    try:
        cache.set(CATALOG_VERSION_KEY, get_catalog_cache_version() + 1, None)
        cache.delete(FEATURED_CACHE_KEY)
        CurrencyConversionService.invalidate_cache()
    except Exception as exc:  # cache outage must never block a price change
        logger.warning("Price cache invalidation failed: %s", exc)
