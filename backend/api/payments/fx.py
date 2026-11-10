"""
Centralized FX / currency-display engine.

CANONICAL RULE (non-negotiable):
  * EGP is the single base/source-of-truth currency. Every monetary value in
    the platform is stored and settled in EGP (see money.py / Order model).
  * This module provides DISPLAY-ONLY conversion from the EGP base into a
    user-selected display currency. It NEVER mutates stored amounts and is
    never used for settlement.
  * All conversion originates from the canonical EGP amount. There is NO
    pivot chain (never EGP -> USD -> SAR). A rate is "1 EGP = rate <quote>".

SAFETY:
  * Decimal math only (ROUND_HALF_UP); never binary floats.
  * If a rate is missing, inactive, stale, or the provider fails, we FALL BACK
    to EGP (return the original base amount, flagged converted=False) — we never
    invent a rate and never corrupt the base price.
  * No external provider credentials are invented. The external adapter is a
    stub that raises until a real provider is configured
    (REQUIRES FX PROVIDER CONFIGURATION).

Providers:
  * ManualAdminRateProvider — reads admin-managed ExchangeRate rows. Works today.
  * ExternalRateProvider    — stub for a future live FX API (not configured).
Selected via settings.FX_PROVIDER ('manual' default).
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import Optional

from django.conf import settings
from django.core.cache import cache

from .money import BASE_CURRENCY, minor_units, from_minor, to_minor

logger = logging.getLogger(__name__)


# ── result type ───────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class ConversionResult:
    """
    The outcome of a display conversion. `converted=False` means we could not
    convert and fell back to the EGP base amount (callers must present it as
    EGP, not as the requested currency).
    """
    base_amount_minor: int          # original EGP amount (unchanged)
    base_currency: str              # always EGP
    display_amount_minor: int       # amount in display currency (or EGP on fallback)
    display_currency: str           # requested currency, or EGP on fallback
    rate: Optional[Decimal]         # 1 EGP = rate * display_currency (None on fallback/EGP)
    rate_source: str                # 'manual' | 'external' | 'fallback' | 'base'
    rate_fetched_at: Optional[str]  # ISO timestamp of the rate used (or None)
    converted: bool                 # True only if a real non-base conversion happened
    reason: str = ""                # why fallback happened, if applicable

    def to_dict(self) -> dict:
        return {
            "base_amount_minor": self.base_amount_minor,
            "base_currency": self.base_currency,
            "display_amount_minor": self.display_amount_minor,
            "display_currency": self.display_currency,
            "exchange_rate": str(self.rate) if self.rate is not None else None,
            "exchange_rate_source": self.rate_source,
            "exchange_rate_timestamp": self.rate_fetched_at,
            "converted": self.converted,
            "is_display_only": True,  # never implies settlement amount
        }


class FxProviderNotConfigured(RuntimeError):
    """Raised by the external adapter stub until a real FX provider is set up."""


# ── provider abstraction ───────────────────────────────────────────────────────

class ExchangeRateProvider:
    """Interface: resolve a Decimal rate '1 EGP = rate <quote_currency>'."""

    source_name = "base"

    def get_rate(self, quote_currency: str):
        """
        Return (rate: Decimal, fetched_at_iso: str) for 1 EGP -> quote_currency,
        or None if unavailable. Must never raise for a merely-missing rate;
        return None instead so the service can fall back to EGP.
        """
        raise NotImplementedError


class ManualAdminRateProvider(ExchangeRateProvider):
    """Reads the active, non-stale admin-managed ExchangeRate row for a currency."""

    source_name = "manual"

    def get_rate(self, quote_currency: str):
        from .models import ExchangeRate  # local import to avoid app-loading issues
        row = (
            ExchangeRate.objects.filter(quote_currency=quote_currency.upper(), is_active=True)
            .order_by("-fetched_at")
            .first()
        )
        if not row:
            return None
        if row.is_stale():
            logger.info("FX rate for %s is stale; falling back to EGP.", quote_currency)
            return None
        return (row.rate, row.fetched_at.isoformat())


class ExternalRateProvider(ExchangeRateProvider):
    """
    Stub for a future live FX API. No credentials, endpoints, or request shape
    are invented. Until a provider is approved and configured this raises, and
    the service treats it as 'rate unavailable' -> EGP fallback.

    REQUIRES FX PROVIDER CONFIGURATION.
    """

    source_name = "external"

    def get_rate(self, quote_currency: str):
        raise FxProviderNotConfigured(
            "External FX provider is not configured. REQUIRES FX PROVIDER "
            "CONFIGURATION: implement ExternalRateProvider.get_rate against the "
            "approved provider and set its credentials in the secrets store."
        )


def get_provider() -> ExchangeRateProvider:
    """Return the configured FX provider (defaults to manual/admin rates)."""
    name = getattr(settings, "FX_PROVIDER", "manual")
    if name == "external":
        return ExternalRateProvider()
    return ManualAdminRateProvider()


# ── conversion service ──────────────────────────────────────────────────────────

class CurrencyConversionService:
    """
    Convert a canonical EGP amount (minor units) into a display currency.
    Display-only; the EGP base is the source of truth and is never mutated.
    """

    @staticmethod
    def display_currencies() -> list[str]:
        base = getattr(settings, "PLATFORM_BASE_CURRENCY", BASE_CURRENCY)
        configured = getattr(settings, "FX_DISPLAY_CURRENCIES", [base])
        # Base is always first + always allowed.
        out = [base] + [c for c in configured if c != base]
        return out

    @classmethod
    def _rate_cache_key(cls, quote_currency: str) -> str:
        return f"fx_rate:{getattr(settings,'FX_PROVIDER','manual')}:{quote_currency.upper()}"

    @classmethod
    def invalidate_cache(cls) -> None:
        """Drop cached resolved rates (call after an exchange rate changes)."""
        base = getattr(settings, "PLATFORM_BASE_CURRENCY", BASE_CURRENCY)
        for cur in getattr(settings, "FX_DISPLAY_CURRENCIES", []):
            if cur.upper() != base:
                cache.delete(cls._rate_cache_key(cur))

    @classmethod
    def get_rate(cls, quote_currency: str):
        """Return (rate, source, fetched_at_iso) or None. Cached briefly."""
        quote_currency = quote_currency.upper()
        base = getattr(settings, "PLATFORM_BASE_CURRENCY", BASE_CURRENCY)
        if quote_currency == base:
            return (Decimal(1), "base", None)

        key = cls._rate_cache_key(quote_currency)
        cached = cache.get(key)
        if cached is not None:
            return cached

        provider = get_provider()
        try:
            result = provider.get_rate(quote_currency)
            if not result and cls._auto_sync_once():
                result = provider.get_rate(quote_currency)
        except FxProviderNotConfigured as e:
            logger.info("FX provider not configured: %s", e)
            result = None
        except Exception as e:  # never let FX break a request
            logger.warning("FX provider error for %s: %s", quote_currency, e)
            result = None

        if not result:
            return None
        rate, fetched_at = result
        resolved = (Decimal(str(rate)), provider.source_name, fetched_at)
        cache.set(key, resolved, getattr(settings, "FX_RATE_CACHE_TTL", 300))
        return resolved

    AUTO_SYNC_LOCK_KEY = "fx_auto_sync_attempt"

    @classmethod
    def _auto_sync_once(cls) -> bool:
        """
        Self-healing: when a rate is missing/stale and FX_AUTO_SYNC is on, pull
        live rates at most once per FX_AUTO_SYNC_INTERVAL seconds (cache lock, so
        concurrent requests don't all hit the network). Returns True if new rates
        were stored. Any failure is logged and the caller falls back to EGP.
        """
        if not getattr(settings, "FX_AUTO_SYNC", False) or not getattr(settings, "FX_RATES_SYNC_URL", ""):
            return False
        interval = getattr(settings, "FX_AUTO_SYNC_INTERVAL", 3600)
        if not cache.add(cls.AUTO_SYNC_LOCK_KEY, 1, interval):
            return False  # attempted recently (by this or another worker)
        try:
            summary = sync_rates_from_provider()
            logger.info("FX auto-sync stored rates: %s", list(summary["updated"]) + summary["unchanged"])
            return bool(summary["updated"] or summary["unchanged"])
        except Exception as exc:
            logger.warning("FX auto-sync failed: %s", exc)
            return False

    @classmethod
    def convert(cls, base_amount_minor: int, display_currency: str) -> ConversionResult:
        """
        Convert an EGP base amount (minor units) to `display_currency`.
        Falls back to EGP (converted=False) on any missing/stale/unknown rate.
        """
        base = getattr(settings, "PLATFORM_BASE_CURRENCY", BASE_CURRENCY)
        display_currency = (display_currency or base).upper()

        # Same-currency: no conversion, exact base.
        if display_currency == base:
            return ConversionResult(
                base_amount_minor=base_amount_minor, base_currency=base,
                display_amount_minor=base_amount_minor, display_currency=base,
                rate=None, rate_source="base", rate_fetched_at=None, converted=False,
            )

        # Unknown/unsupported display currency -> EGP fallback.
        if display_currency not in cls.display_currencies():
            return cls._fallback(base_amount_minor, base, "unsupported_display_currency")

        resolved = cls.get_rate(display_currency)
        if not resolved:
            return cls._fallback(base_amount_minor, base, "rate_unavailable_or_stale")

        rate, source, fetched_at = resolved
        if rate is None or rate <= 0:
            return cls._fallback(base_amount_minor, base, "invalid_rate")

        # Convert FROM the canonical EGP amount (no pivot): decimal math, HALF_UP.
        base_decimal = from_minor(base_amount_minor, base)
        display_decimal = (base_decimal * rate)
        display_amount_minor = to_minor(display_decimal, display_currency)

        return ConversionResult(
            base_amount_minor=base_amount_minor, base_currency=base,
            display_amount_minor=display_amount_minor, display_currency=display_currency,
            rate=rate, rate_source=source, rate_fetched_at=fetched_at, converted=True,
        )

    @staticmethod
    def _fallback(base_amount_minor: int, base: str, reason: str) -> ConversionResult:
        return ConversionResult(
            base_amount_minor=base_amount_minor, base_currency=base,
            display_amount_minor=base_amount_minor, display_currency=base,
            rate=None, rate_source="fallback", rate_fetched_at=None,
            converted=False, reason=reason,
        )


# ── live rate sync (writes ExchangeRate rows; display-only) ────────────────────

class FxSyncError(RuntimeError):
    """The live rate source could not be read or returned unusable data."""


def _fetch_json(url: str, timeout: int) -> dict:
    import json
    from urllib.request import Request, urlopen

    req = Request(url, headers={"Accept": "application/json", "User-Agent": "E-USAM-fx-sync/1.0"})
    with urlopen(req, timeout=timeout) as resp:  # nosec: fixed, admin-configured URL
        return json.loads(resp.read().decode("utf-8"))


def sync_rates_from_provider(*, url: Optional[str] = None, currencies=None,
                             dry_run: bool = False, fetch=None) -> dict:
    """
    Pull current EGP-based rates from settings.FX_RATES_SYNC_URL and store them
    as active `ExchangeRate` rows (source='external') for every display currency
    (+ USD, needed for the USD surcharge). The existing provider then serves them.

    Expected payload: {"result":"success","base_code":"EGP",
                       "rates":{"USD":0.0185,...},"time_last_update_unix":...}
    Never invents a rate: a currency missing from the payload is reported and
    left as it was. Returns a summary dict.
    """
    from datetime import datetime, timezone as dt_tz
    from django.db import transaction
    from .models import ExchangeRate

    url = url if url is not None else getattr(settings, "FX_RATES_SYNC_URL", "")
    if not url:
        raise FxSyncError("FX_RATES_SYNC_URL is empty; live rate sync is disabled.")
    base = getattr(settings, "PLATFORM_BASE_CURRENCY", BASE_CURRENCY)
    wanted = [c.upper() for c in (currencies or CurrencyConversionService.display_currencies())]
    if "USD" not in wanted:
        wanted.append("USD")
    wanted = [c for c in wanted if c != base]

    try:
        payload = (fetch or _fetch_json)(url, getattr(settings, "FX_RATES_SYNC_TIMEOUT", 15))
    except Exception as exc:
        raise FxSyncError(f"Could not read rates from {url}: {exc}") from exc
    if not isinstance(payload, dict) or payload.get("result", "success") != "success":
        raise FxSyncError(f"Rate source returned an error: {str(payload)[:200]}")
    if (payload.get("base_code") or base).upper() != base:
        raise FxSyncError(f"Rate source base is {payload.get('base_code')}, expected {base}.")
    raw_rates = payload.get("rates") or {}

    ts = payload.get("time_last_update_unix")
    fetched_at = (datetime.fromtimestamp(int(ts), tz=dt_tz.utc) if ts else None)
    from django.utils import timezone as dj_tz
    fetched_at = fetched_at or dj_tz.now()

    summary = {"source": url, "fetched_at": fetched_at.isoformat(), "updated": {},
               "unchanged": [], "missing": [], "invalid": [], "dry_run": dry_run}
    with transaction.atomic():
        for cur in wanted:
            value = raw_rates.get(cur)
            if value is None:
                summary["missing"].append(cur)
                continue
            try:
                rate = Decimal(str(value)).quantize(Decimal("0.00000001"), rounding=ROUND_HALF_UP)
            except Exception:
                summary["invalid"].append(cur)
                continue
            if not rate.is_finite() or rate <= 0 or rate >= Decimal("1000000"):
                summary["invalid"].append(cur)
                continue
            current = (ExchangeRate.objects.filter(quote_currency=cur, is_active=True)
                       .order_by("-fetched_at").first())
            if current and current.source == "external" and current.rate == rate:
                summary["unchanged"].append(cur)
                if not dry_run and current.fetched_at < fetched_at:
                    current.fetched_at = fetched_at
                    current.save(update_fields=["fetched_at", "updated_at"])
                continue
            summary["updated"][cur] = {"before": str(current.rate) if current else None, "after": str(rate)}
            if dry_run:
                continue
            ExchangeRate.objects.filter(quote_currency=cur, is_active=True).update(is_active=False)
            ExchangeRate.objects.create(
                quote_currency=cur, rate=rate, source="external", fetched_at=fetched_at,
                is_active=True, note="auto-sync: " + url[:200],
            )
    if not dry_run:
        CurrencyConversionService.invalidate_cache()
        try:
            from .pricing import invalidate_price_caches
            invalidate_price_caches()
        except Exception as exc:  # pragma: no cover
            logger.warning("Price cache invalidation after sync failed: %s", exc)
    return summary
