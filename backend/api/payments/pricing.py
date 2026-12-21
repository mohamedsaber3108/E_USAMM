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
  * Converted prices = EGP base × rate + fixed USD surcharge (converted to the
    target currency), then ROUNDED UP (ceiling) — see `convert_course_price`
    and `round_up_price`. USD is always whole dollars. The surcharge lives in
    one place (`PricingSettings.usd_surcharge`) and is never added to EGP.
  * Nothing in this module ever writes a price. Converting can never change the
    EGP base price.

Everything that needs to validate a price, build a multi-currency quote, or
clear price-dependent caches should call this module instead of re-implementing
the logic (admin API, Django admin, serializers, management commands, tests).
"""

from __future__ import annotations

import logging
import math
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from fractions import Fraction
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


def enforce_price_points() -> bool:
    """
    PricingSettings.enforce_price_points. OFF (default): prices are free-form
    whole EGP and the ladder is guidance only. ON: the old strict ladder.
    shortcut: one tiny DB read per call, no cache, so a toggle is instant;
    add a cache keyed in invalidate_price_caches if bulk loops get slow.
    
    FAIL-CLOSED: on DB error, returns True (enforce ladder) for security.
    """
    try:
        from .models import PricingSettings
        return bool(PricingSettings.load().enforce_price_points)
    except Exception as exc:  # e.g. migration not applied yet
        logger.warning("PricingSettings unavailable (%s); fail-closed to ON.", exc)
        return True


def promo_field_visible_for(item_type=None, item_id=None) -> bool:
    """
    Should the checkout show the promo field? A per-item override wins over the
    global PricingSettings.promo_field_visible. On a DB error: visible (today's
    behaviour), because this only hides a field and the server checks every code.
    """
    try:
        from .models import PricingSettings, PromoFieldOverride
        if item_type and item_id:
            row = PromoFieldOverride.objects.filter(item_type=item_type, item_id=item_id).first()
            if row is not None:
                return bool(row.visible)
        return bool(PricingSettings.load().promo_field_visible)
    except Exception as exc:
        logger.warning("promo field switch unavailable (%s); field stays visible.", exc)
        return True


def record_price_change(item_type, item_id, old_price, new_price, *, actor=None, reason="", label=""):
    """Append one PriceChange row. Call inside the same transaction as the price write."""
    from .models import PriceChange
    if getattr(actor, "is_authenticated", False) is not True:
        actor = None
    return PriceChange.objects.create(
        item_type=item_type, item_id=item_id, item_label=(label or "")[:200],
        old_price=old_price, new_price=new_price, actor=actor, reason=(reason or "")[:255],
    )


def price_point_warnings(value) -> list[dict]:
    """Non-blocking `[{code, message}]` when a whole price is outside the ladder/band."""
    price = normalize_whole_price(value)
    points = approved_price_points()
    if price == 0:
        return []
    if price < points[0]:
        return [{"code": "below_minimum",
                 "message": f"Price {price} EGP is below the guidance minimum of {points[0]} EGP."}]
    if price > points[-1]:
        return [{"code": "above_maximum",
                 "message": f"Price {price} EGP is above the guidance maximum of {points[-1]} EGP."}]
    if price not in points:
        allowed = ", ".join(str(p) for p in points)
        return [{"code": "not_approved_price",
                 "message": f"Price {price} EGP is not a guidance price point ({allowed})."}]
    return []


def validate_course_base_price(value) -> int:
    """
    Validate a purchasable course's EGP base price. Returns the whole-number
    price or raises PricingError. With enforce_price_points OFF any whole price
    is accepted (see `price_point_warnings`); ON, only the approved price points.
    """
    price = normalize_whole_price(value)
    if not enforce_price_points():
        return price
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
    """True when `value` is on the approved ladder (regardless of the enforce switch)."""
    try:
        return normalize_whole_price(value) in approved_price_points()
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
    (`[{code, message}]`; empty = valid). Never raises. With
    enforce_price_points OFF the ladder is not a violation; use
    `course_pricing_warnings` for that.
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


def course_pricing_warnings(pricing_type, price) -> list[dict]:
    """Guidance warnings for a purchasable price; [] when ON (those are errors) or not purchasable."""
    try:
        if normalize_pricing_type(pricing_type) not in PURCHASABLE_TYPES or price is None:
            return []
        if enforce_price_points():
            return []
        return price_point_warnings(price)
    except PricingError:
        return []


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
    if not allow_below_minimum and base > 0:
        # ON: floor at the platform minimum. OFF: price points are guidance, but
        # a discounted paid item still never drops below 1 EGP (never free by
        # accident). Never above the original price: a discount must not RAISE
        # a (legacy, sub-minimum) price.
        floor = min_course_price() if enforce_price_points() else 1
        result = max(result, min(floor, base))
    return result


# ── multi-currency quotes (derived, display-only) ────────────────────────────

USD = "USD"
SURCHARGE_CACHE_KEY = "pricing_usd_surcharge"


def price_decimals(currency: str) -> int:
    """
    Decimal places kept on a converted price in `currency`.
    USD (and any PRICE_WHOLE_UNIT_CURRENCIES) -> 0 (whole units, always).
    Others -> PRICE_DISPLAY_DECIMALS (default 0), clamped to the currency's minor units.
    """
    cur = currency.upper()
    whole = {c.upper() for c in getattr(settings, "PRICE_WHOLE_UNIT_CURRENCIES", [USD])}
    if cur in whole:
        return 0
    configured = int(getattr(settings, "PRICE_DISPLAY_DECIMALS", 0))
    return max(0, min(configured, minor_units(cur)))


# Backwards-compatible alias (older callers).
_display_decimals = price_decimals


def round_up_price(amount, currency: str) -> Decimal:
    """
    THE rounding rule for converted prices: always round UP (ceiling) at the
    currency's price precision, never down. Exact (uses Fraction, so a value
    that is mathematically 4.00 stays 4, and 4.0000001 becomes 5).

        round_up_price("3.10", "USD") -> 4      round_up_price("4.00", "USD") -> 4
        round_up_price("3.50", "USD") -> 4      round_up_price("3.99", "USD") -> 4
    """
    frac = amount if isinstance(amount, Fraction) else Fraction(Decimal(str(amount)))
    if frac < 0:
        raise PricingError("A converted price cannot be negative.", "negative_price")
    decimals = price_decimals(currency)
    scale = 10 ** decimals
    units = math.ceil(frac * scale)
    return (Decimal(units) / Decimal(scale)).quantize(Decimal(1).scaleb(-decimals))


def get_usd_surcharge() -> Decimal:
    """
    The fixed USD surcharge (PricingSettings.usd_surcharge), cached. Falls back to
    settings.PRICING_USD_SURCHARGE_DEFAULT if the settings table is unavailable.
    """
    cached = cache.get(SURCHARGE_CACHE_KEY)
    if cached is not None:
        return Decimal(str(cached))
    try:
        from .models import PricingSettings
        value = PricingSettings.load().usd_surcharge
    except Exception as exc:  # e.g. migration not applied yet
        logger.warning("PricingSettings unavailable (%s); using default surcharge.", exc)
        return Decimal(str(getattr(settings, "PRICING_USD_SURCHARGE_DEFAULT", "0") or "0"))
    value = Decimal(str(value))
    cache.set(SURCHARGE_CACHE_KEY, str(value), getattr(settings, "FX_RATE_CACHE_TTL", 300))
    return value


def convert_course_price(base_price_egp, currency: str, *, surcharge_usd=None) -> Optional[dict]:
    """
    THE course-price conversion formula (single source of truth):

        converted = EGP_base × rate(EGP→target) + surcharge_USD × rate(USD→target)
        final     = round_up_price(converted, target)

    where rate(USD→target) = rate(EGP→target) / rate(EGP→USD), so for USD itself
    the surcharge is added as-is. The surcharge is added exactly once, only to
    converted (non-EGP) prices; the EGP base price is returned unchanged and is
    what checkout charges.

    Returns None when a required rate (target, or USD when a surcharge is set)
    is missing/stale: callers must then show EGP only, never an invented number.
    """
    base = normalize_whole_price(base_price_egp)
    cur = currency.upper()
    if cur == BASE_CURRENCY:
        return {
            "currency": cur, "amount": Decimal(base), "unrounded": Decimal(base),
            "rate": None, "usd_rate": None, "surcharge_usd": Decimal(0),
            "surcharge_amount": Decimal(0), "rate_source": "base", "rate_timestamp": None,
        }

    surcharge = Decimal(str(get_usd_surcharge() if surcharge_usd is None else surcharge_usd))
    if surcharge < 0:
        raise PricingError("The USD surcharge cannot be negative.", "invalid_surcharge")

    resolved = CurrencyConversionService.get_rate(cur)
    if not resolved or resolved[0] is None or resolved[0] <= 0:
        return None
    rate = Decimal(str(resolved[0]))

    usd_rate = None
    surcharge_frac = Fraction(0)
    if surcharge > 0:
        if cur == USD:
            usd_rate = rate
            surcharge_frac = Fraction(surcharge)
        else:
            usd_resolved = CurrencyConversionService.get_rate(USD)
            if not usd_resolved or usd_resolved[0] is None or usd_resolved[0] <= 0:
                return None  # cannot convert the surcharge -> no honest quote
            usd_rate = Decimal(str(usd_resolved[0]))
            surcharge_frac = Fraction(surcharge) * Fraction(rate) / Fraction(usd_rate)

    converted = Fraction(base) * Fraction(rate) + surcharge_frac
    return {
        "currency": cur,
        "amount": round_up_price(converted, cur),
        "unrounded": Decimal(converted.numerator) / Decimal(converted.denominator),
        "rate": rate,
        "usd_rate": usd_rate,
        "surcharge_usd": surcharge,
        "surcharge_amount": Decimal(surcharge_frac.numerator) / Decimal(surcharge_frac.denominator),
        "rate_source": resolved[1],
        "rate_timestamp": resolved[2],
    }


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

    EGP is always present and exact (no surcharge: it is the charged amount).
    Every other currency comes from `convert_course_price` (rate + fixed USD
    surcharge, then rounded UP). If a needed rate is missing the entry has
    `available=False, amount=None` and the caller must show EGP instead.

    Read-only: never mutates the base price.
    """
    base = normalize_whole_price(base_price)
    base_minor = to_minor(Decimal(base), BASE_CURRENCY)
    surcharge = get_usd_surcharge()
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
                "surcharge_usd": "0",
                "surcharge_amount": "0",
                "unrounded_amount": str(base),
            }
            continue

        result = convert_course_price(base, cur, surcharge_usd=surcharge)
        if result is None:
            quotes[cur] = {
                "currency": cur, "amount": None, "amount_minor": None,
                "available": False, "converted": False, "is_base": False,
                "is_display_only": True, "rate": None,
                "rate_source": "fallback", "rate_timestamp": None,
                "surcharge_usd": str(surcharge), "surcharge_amount": None,
                "unrounded_amount": None,
            }
            continue

        decimals = price_decimals(cur)
        amount = result["amount"]
        quotes[cur] = {
            "currency": cur,
            "amount": f"{amount:.{decimals}f}",
            "amount_minor": to_minor(amount, cur),
            "available": True,
            "converted": True,
            "is_base": False,
            "is_display_only": True,
            "rate": str(result["rate"]),
            "rate_source": result["rate_source"],
            "rate_timestamp": result["rate_timestamp"],
            "surcharge_usd": str(surcharge),
            "surcharge_amount": f"{result['surcharge_amount']:.6f}",
            "unrounded_amount": f"{result['unrounded']:.6f}",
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
        cache.delete(SURCHARGE_CACHE_KEY)
        CurrencyConversionService.invalidate_cache()
        # USD rate is needed for the surcharge even if USD is not displayed.
        cache.delete(CurrencyConversionService._rate_cache_key(USD))
    except Exception as exc:  # cache outage must never block a price change
        logger.warning("Price cache invalidation failed: %s", exc)
