"""
Centralized Money / Currency layer.

Why this exists (per Commerce spec §13 "Currency architecture" and §18):
  - EGP is the platform BASE currency.
  - Monetary values are stored and computed in INTEGER MINOR UNITS (e.g. piastres
    for EGP, cents for USD) — never floats. Decimal is used only at the
    presentation boundary. This eliminates floating-point rounding errors in
    financial math.
  - The system is multi-currency-READY without changing the base: a Money value
    always carries its own currency, and we distinguish base / display /
    transaction / settlement / refund currency at the model layer.
  - No silent conversion: converting between currencies requires an explicit FX
    rate (rate + timestamp + source), handled by a future FX service — this
    module never auto-converts.

This module is dependency-free (pure Python) so it is trivially unit-testable
and reusable by models, serializers, services, and management commands.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import Dict

# Minor-unit exponent per ISO-4217 currency (how many decimal places).
# EGP, SAR, AED, USD are all 2-decimal currencies. Extend as currencies are enabled.
CURRENCY_MINOR_UNITS: Dict[str, int] = {
    "EGP": 2,  # Egyptian Pound (base) — piastres
    "USD": 2,
    "SAR": 2,
    "AED": 2,
}

# Symbols / short codes for display. Arabic uses the common localized short form.
CURRENCY_DISPLAY: Dict[str, Dict[str, str]] = {
    "EGP": {"en": "EGP", "ar": "ج.م"},
    "USD": {"en": "USD", "ar": "دولار"},
    "SAR": {"en": "SAR", "ar": "ر.س"},
    "AED": {"en": "AED", "ar": "د.إ"},
}

BASE_CURRENCY = "EGP"


class MoneyError(ValueError):
    """Raised for invalid money operations (unknown currency, currency mismatch)."""


def minor_units(currency: str) -> int:
    currency = currency.upper()
    if currency not in CURRENCY_MINOR_UNITS:
        raise MoneyError(f"Unsupported currency: {currency!r}")
    return CURRENCY_MINOR_UNITS[currency]


def to_minor(amount: Decimal | str | int | float, currency: str) -> int:
    """
    Convert a human-readable amount (e.g. Decimal('1499.00')) to integer minor
    units (e.g. 149900). Uses Decimal + HALF_UP rounding; never trusts floats
    directly (floats are converted via str() to avoid binary artifacts).
    """
    currency = currency.upper()
    exp = minor_units(currency)
    if isinstance(amount, float):
        amount = Decimal(str(amount))
    elif not isinstance(amount, Decimal):
        amount = Decimal(str(amount))
    quantized = amount.quantize(Decimal(1).scaleb(-exp), rounding=ROUND_HALF_UP)
    return int(quantized.scaleb(exp))


def from_minor(amount_minor: int, currency: str) -> Decimal:
    """Convert integer minor units back to a Decimal human amount."""
    exp = minor_units(currency)
    return (Decimal(int(amount_minor)) / (Decimal(10) ** exp)).quantize(
        Decimal(1).scaleb(-exp)
    )


@dataclass(frozen=True)
class Money:
    """
    An immutable monetary value in integer minor units + an ISO currency code.

    Example:
        >>> Money(149900, "EGP").format("en")
        'EGP 1,499.00'
        >>> Money(149900, "EGP").format("ar")
        '١٬٤٩٩٫٠٠ ج.م'
    """

    amount_minor: int
    currency: str = BASE_CURRENCY

    def __post_init__(self):
        object.__setattr__(self, "currency", self.currency.upper())
        if self.currency not in CURRENCY_MINOR_UNITS:
            raise MoneyError(f"Unsupported currency: {self.currency!r}")
        if not isinstance(self.amount_minor, int):
            raise MoneyError("amount_minor must be an int (minor units)")

    # ── constructors ──────────────────────────────────────────────────────
    @classmethod
    def of(cls, amount: Decimal | str | int | float, currency: str = BASE_CURRENCY) -> "Money":
        return cls(to_minor(amount, currency), currency)

    @classmethod
    def zero(cls, currency: str = BASE_CURRENCY) -> "Money":
        return cls(0, currency)

    # ── arithmetic (same-currency only; no silent conversion) ───────────────
    def _check(self, other: "Money"):
        if self.currency != other.currency:
            raise MoneyError(
                f"Currency mismatch: {self.currency} vs {other.currency}. "
                "Explicit FX conversion is required; this layer never converts silently."
            )

    def add(self, other: "Money") -> "Money":
        self._check(other)
        return Money(self.amount_minor + other.amount_minor, self.currency)

    def subtract(self, other: "Money") -> "Money":
        self._check(other)
        return Money(self.amount_minor - other.amount_minor, self.currency)

    def is_zero(self) -> bool:
        return self.amount_minor == 0

    def is_positive(self) -> bool:
        return self.amount_minor > 0

    # ── presentation ────────────────────────────────────────────────────────
    @property
    def decimal(self) -> Decimal:
        return from_minor(self.amount_minor, self.currency)

    def format(self, lang: str = "en") -> str:
        """
        Localized display. English: 'EGP 1,499.00'. Arabic: Arabic-Indic digits
        with the localized currency short form, e.g. '١٬٤٩٩٫٠٠ ج.م'.
        """
        lang = (lang or "en").lower()
        value = self.decimal
        display = CURRENCY_DISPLAY.get(self.currency, {}).get(lang, self.currency)
        # Group with thousands separators using standard formatting.
        formatted = f"{value:,.{minor_units(self.currency)}f}"
        if lang == "ar":
            formatted = _to_arabic_digits(formatted)
            return f"{formatted} {display}"
        return f"{display} {formatted}"

    def to_dict(self) -> dict:
        """Serializer-friendly representation (safe for APIs)."""
        return {
            "amount_minor": self.amount_minor,
            "amount": str(self.decimal),
            "currency": self.currency,
            "display_en": self.format("en"),
            "display_ar": self.format("ar"),
        }


# Arabic-Indic digit mapping + localized separators.
_AR_DIGITS = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")
_AR_GROUP = "٬"  # Arabic thousands separator
_AR_DECIMAL = "٫"  # Arabic decimal separator


def _to_arabic_digits(s: str) -> str:
    return s.replace(",", "\x00").replace(".", _AR_DECIMAL).replace("\x00", _AR_GROUP).translate(_AR_DIGITS)
