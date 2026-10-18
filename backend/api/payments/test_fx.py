"""
FX / display-currency engine tests.

Core guarantees:
  * EGP is the canonical base and is NEVER mutated by conversion.
  * Conversion is display-only, always FROM the base amount (no compounding).
  * Missing / stale / unsupported / provider-error -> EGP fallback.
"""
from decimal import Decimal

from django.test import TestCase, override_settings
from django.core.cache import cache
from django.utils import timezone
from datetime import timedelta
from rest_framework.test import APIClient

from api.payments.models import ExchangeRate
from api.payments.fx import CurrencyConversionService as S


@override_settings(
    CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}},
    FX_DISPLAY_CURRENCIES=["EGP", "USD", "SAR"],
    FX_PROVIDER="manual",
)
class FxConversionTest(TestCase):
    BASE_MINOR = 100000  # 1000.00 EGP

    def setUp(self):
        cache.clear()
        ExchangeRate.objects.create(
            quote_currency="USD", rate=Decimal("0.02050000"),
            source="manual", fetched_at=timezone.now(), is_active=True,
        )

    def tearDown(self):
        cache.clear()

    def test_egp_to_egp_is_exact_not_converted(self):
        r = S.convert(self.BASE_MINOR, "EGP")
        self.assertEqual(r.display_amount_minor, self.BASE_MINOR)
        self.assertEqual(r.display_currency, "EGP")
        self.assertFalse(r.converted)

    def test_egp_to_usd_converts_and_base_unchanged(self):
        r = S.convert(self.BASE_MINOR, "USD")
        self.assertTrue(r.converted)
        self.assertEqual(r.base_amount_minor, self.BASE_MINOR)      # base untouched
        self.assertEqual(r.base_currency, "EGP")
        # 1000.00 EGP * 0.0205 = 20.50 USD = 2050 minor
        self.assertEqual(r.display_amount_minor, 2050)
        self.assertEqual(r.display_currency, "USD")

    def test_repeated_conversion_does_not_compound(self):
        a = S.convert(self.BASE_MINOR, "USD")
        b = S.convert(self.BASE_MINOR, "USD")
        self.assertEqual(a.display_amount_minor, b.display_amount_minor)
        self.assertEqual(b.display_amount_minor, 2050)

    def test_unsupported_currency_falls_back_to_egp(self):
        r = S.convert(self.BASE_MINOR, "EUR")
        self.assertFalse(r.converted)
        self.assertEqual(r.display_currency, "EGP")
        self.assertEqual(r.display_amount_minor, self.BASE_MINOR)
        self.assertEqual(r.reason, "unsupported_display_currency")

    def test_missing_rate_falls_back_to_egp(self):
        # SAR is a supported display currency but has no rate row.
        r = S.convert(self.BASE_MINOR, "SAR")
        self.assertFalse(r.converted)
        self.assertEqual(r.display_currency, "EGP")

    def test_stale_rate_falls_back_to_egp(self):
        ExchangeRate.objects.filter(quote_currency="USD").update(
            fetched_at=timezone.now() - timedelta(hours=1000)
        )
        cache.clear()
        r = S.convert(self.BASE_MINOR, "USD")
        self.assertFalse(r.converted)
        self.assertEqual(r.display_currency, "EGP")

    @override_settings(FX_PROVIDER="external")
    def test_external_provider_stub_falls_back_to_egp(self):
        cache.clear()
        r = S.convert(self.BASE_MINOR, "USD")
        self.assertFalse(r.converted)       # stub not configured -> fallback
        self.assertEqual(r.display_currency, "EGP")

    def test_zero_amount_converts_to_zero(self):
        r = S.convert(0, "USD")
        self.assertEqual(r.display_amount_minor, 0)


@override_settings(
    CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}},
    FX_DISPLAY_CURRENCIES=["EGP", "USD"],
    FX_PROVIDER="manual",
)
class FxEndpointTest(TestCase):
    def setUp(self):
        cache.clear()
        ExchangeRate.objects.create(
            quote_currency="USD", rate=Decimal("0.02050000"),
            source="manual", fetched_at=timezone.now(), is_active=True,
        )
        self.api = APIClient()

    def tearDown(self):
        cache.clear()

    def test_currencies_endpoint(self):
        resp = self.api.get("/api/v1/payments/fx/currencies/")
        self.assertEqual(resp.status_code, 200, resp.content)
        data = resp.json()
        self.assertEqual(data["base_currency"], "EGP")
        self.assertIn("EGP", data["display_currencies"])
        self.assertEqual(data["display_currencies"][0], "EGP")  # base first

    def test_rates_endpoint(self):
        resp = self.api.get("/api/v1/payments/fx/rates/")
        self.assertEqual(resp.status_code, 200, resp.content)
        rates = {r["currency"]: r for r in resp.json()["rates"]}
        self.assertEqual(rates["EGP"]["rate"], "1")
        self.assertTrue(rates["USD"]["available"])
        self.assertEqual(rates["USD"]["rate"], "0.02050000")

    def test_convert_endpoint(self):
        resp = self.api.get("/api/v1/payments/fx/convert/",
                            {"base_amount_minor": 100000, "display_currency": "USD"})
        self.assertEqual(resp.status_code, 200, resp.content)
        data = resp.json()
        self.assertEqual(data["base_amount_minor"], 100000)
        self.assertEqual(data["base_currency"], "EGP")
        self.assertEqual(data["display_amount_minor"], 2050)
        self.assertTrue(data["converted"])
        self.assertTrue(data["is_display_only"])

    def test_convert_endpoint_bad_amount(self):
        resp = self.api.get("/api/v1/payments/fx/convert/",
                            {"base_amount_minor": "abc", "display_currency": "USD"})
        self.assertEqual(resp.status_code, 400, resp.content)

    def test_convert_endpoint_unsupported_falls_back(self):
        resp = self.api.get("/api/v1/payments/fx/convert/",
                            {"base_amount_minor": 100000, "display_currency": "JPY"})
        self.assertEqual(resp.status_code, 200, resp.content)
        data = resp.json()
        self.assertFalse(data["converted"])
        self.assertEqual(data["display_currency"], "EGP")
