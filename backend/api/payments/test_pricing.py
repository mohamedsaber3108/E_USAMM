"""
Central pricing service tests (api/payments/pricing.py).

Guarantees under test:
  * only the approved whole-EGP price points validate (200..450, step 50);
  * decimals / below-minimum / above-maximum / off-ladder values are rejected;
  * quotes are derived FROM the EGP integer, never stored, never mutate it;
  * changing an exchange rate changes the derived price automatically
    (cache invalidated), repeated conversion never compounds;
  * missing / stale rate => that currency is "unavailable" (UI falls back to EGP);
  * converted prices are rounded UP (ceiling); USD is whole dollars;
  * a discount can never take a paid course below the minimum.
"""
from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch

from django.core.cache import cache
from django.test import SimpleTestCase, TestCase, override_settings
from django.utils import timezone

from api.payments import pricing
from api.payments.models import ExchangeRate
from api.payments.pricing import PricingError

LOCMEM = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}

# The strict ladder tests below run with enforce_price_points ON (old behaviour).
ENFORCE_ON = patch("api.payments.pricing.enforce_price_points", new=lambda: True)


class FreeFormPricesOffTest(TestCase):
    """enforce_price_points OFF (default): any whole EGP price is valid; the ladder only warns."""

    def test_switch_defaults_off(self):
        from api.payments.models import PricingSettings
        self.assertFalse(PricingSettings.load().enforce_price_points)
        self.assertFalse(pricing.enforce_price_points())

    def test_275_is_accepted_with_a_warning(self):
        self.assertEqual(pricing.validate_course_base_price(275), 275)
        self.assertEqual(pricing.evaluate_course_pricing("one_time", 275), [])
        warnings = pricing.course_pricing_warnings("one_time", 275)
        self.assertEqual([w["code"] for w in warnings], ["not_approved_price"])

    def test_outside_band_warns_but_passes(self):
        self.assertEqual(pricing.validate_course_base_price(50), 50)
        self.assertEqual(pricing.validate_course_base_price(900), 900)
        self.assertEqual(pricing.course_pricing_warnings("both", 50)[0]["code"], "below_minimum")
        self.assertEqual(pricing.course_pricing_warnings("both", 900)[0]["code"], "above_maximum")

    def test_ladder_price_has_no_warning(self):
        self.assertEqual(pricing.course_pricing_warnings("one_time", 300), [])

    def test_decimals_still_rejected(self):
        with self.assertRaises(PricingError):
            pricing.validate_course_base_price("275.5")

    def test_discount_floor_is_one_egp_when_off(self):
        self.assertEqual(pricing.apply_discount(250, percent=Decimal("99")), 3)
        self.assertEqual(pricing.apply_discount(275, amount=Decimal("100")), 175)
        # fixed code >= price, and 99.6%+ code: never free
        self.assertEqual(pricing.apply_discount(275, amount=Decimal("275")), 1)
        self.assertEqual(pricing.apply_discount(275, amount=Decimal("9999")), 1)
        self.assertEqual(pricing.apply_discount(100, percent=Decimal("99.6")), 1)
        self.assertEqual(pricing.apply_discount(250, percent=Decimal("99.9")), 1)
        # explicit opt-in (100% code) can still reach 0
        self.assertEqual(pricing.apply_discount(250, percent=100, allow_below_minimum=True), 0)
        # a free item stays free; a sub-1 base is not raised
        self.assertEqual(pricing.apply_discount(0, percent=50), 0)

    def test_promo_v2_and_legacy_never_free_when_off(self):
        from types import SimpleNamespace as NS
        from api.payments import promo
        from api.bundles import redemption
        fixed = NS(discount_type="fixed", discount_value=Decimal("500"), currency="EGP")
        pct = NS(discount_type="percent", discount_value=Decimal("99.7"), currency="EGP")
        self.assertEqual(promo._discounted(fixed, Decimal("275"), "EGP"), 1)
        self.assertEqual(promo._discounted(pct, Decimal("100"), "EGP"), 1)
        lfixed = NS(promotion_type="fixed", discount_value=Decimal("500"))
        lpct = NS(promotion_type="percentage", discount_value=Decimal("99.7"))
        self.assertEqual(redemption._discounted_price(lfixed, Decimal("100"), "EGP"), 1)
        self.assertEqual(redemption._discounted_price(lpct, Decimal("100"), "EGP"), 1)

    def test_settings_read_error_fails_closed_to_on(self):
        with patch("api.payments.models.PricingSettings.load", side_effect=RuntimeError("db down")):
            self.assertTrue(pricing.enforce_price_points())

    def test_admin_row_carries_warnings(self):
        from api.courses.models import Course
        from api.courses.views_pricing_admin import course_row
        c = Course(title="x", pricing_type="one_time", price=275, currency="EGP")
        row = course_row(c)
        self.assertEqual([w["code"] for w in row["warnings"]], ["not_approved_price"])

    def test_switch_on_restores_old_behaviour(self):
        from api.payments.models import PricingSettings
        s = PricingSettings.load()
        s.enforce_price_points = True
        s.save()
        with self.assertRaises(PricingError):
            pricing.validate_course_base_price(275)
        self.assertEqual(pricing.apply_discount(250, percent=Decimal("99")), 200)
        self.assertEqual(pricing.course_pricing_warnings("one_time", 275), [])

    def test_serializer_accepts_275_and_carries_warning(self):
        from api.courses.serializers_pricing import CoursePricingUpdateSerializer
        ser = CoursePricingUpdateSerializer(data={"pricing_type": "one_time", "price": 275})
        self.assertTrue(ser.is_valid(), ser.errors)
        self.assertEqual(ser.validated_data["price"], 275)
        self.assertEqual(ser.price_warnings[0]["code"], "not_approved_price")

    def test_course_clean_does_not_reject_275(self):
        from api.courses.models import Course
        Course(title="x", pricing_type="one_time", price=275, currency="EGP").clean()


@ENFORCE_ON
class ValidationTest(SimpleTestCase):
    def test_default_ladder(self):
        self.assertEqual(pricing.approved_price_points(), (200, 250, 300, 350, 400, 450))
        self.assertEqual(pricing.min_course_price(), 200)
        self.assertEqual(pricing.max_course_price(), 450)

    def test_every_approved_price_validates(self):
        for p in (200, 250, 300, 350, 400, 450):
            self.assertEqual(pricing.validate_course_base_price(p), p)

    def test_equivalent_representations_accepted(self):
        for v in ("250", " 250 ", Decimal("250"), Decimal("250.00"), 250.0, "250.00"):
            self.assertEqual(pricing.validate_course_base_price(v), 250, v)

    def test_below_minimum_rejected(self):
        for v in (0, 1, 50, 100, 199):
            with self.assertRaises(PricingError, msg=v) as cm:
                pricing.validate_course_base_price(v)
            self.assertIn(cm.exception.code, {"below_minimum"})

    def test_above_maximum_rejected(self):
        for v in (451, 500, 1000):
            with self.assertRaises(PricingError) as cm:
                pricing.validate_course_base_price(v)
            self.assertEqual(cm.exception.code, "above_maximum")

    def test_off_ladder_rejected(self):
        for v in (225, 275, 299, 301, 449):
            with self.assertRaises(PricingError) as cm:
                pricing.validate_course_base_price(v)
            self.assertEqual(cm.exception.code, "not_approved_price")

    def test_decimals_rejected_not_rounded(self):
        for v in ("249.99", 250.5, Decimal("300.01"), "200.5"):
            with self.assertRaises(PricingError) as cm:
                pricing.validate_course_base_price(v)
            self.assertEqual(cm.exception.code, "fractional_price")

    def test_garbage_rejected(self):
        for v in (None, "", "  ", "abc", True, False, float("nan"), float("inf"), -250, "-200"):
            with self.assertRaises(PricingError, msg=repr(v)):
                pricing.validate_course_base_price(v)

    def test_ladder_is_configurable(self):
        with override_settings(COURSE_PRICE_POINTS=[100, 150]):
            self.assertEqual(pricing.validate_course_base_price(150), 150)
            with self.assertRaises(PricingError):
                pricing.validate_course_base_price(200)

    def test_pricing_type_aliases(self):
        self.assertEqual(pricing.normalize_pricing_type("paid"), "one_time")
        self.assertEqual(pricing.normalize_pricing_type("FREE"), "free")
        with self.assertRaises(PricingError):
            pricing.normalize_pricing_type("lifetime")


@ENFORCE_ON
class EvaluateCoursePricingTest(SimpleTestCase):
    def codes(self, *a):
        return {i["code"] for i in pricing.evaluate_course_pricing(*a)}

    def test_valid_cases(self):
        self.assertEqual(self.codes("one_time", Decimal("250.00"), "EGP"), set())
        self.assertEqual(self.codes("both", 450, "EGP"), set())
        self.assertEqual(self.codes("free", Decimal("0.00"), "EGP"), set())
        self.assertEqual(self.codes("subscription", 0, "EGP"), set())

    def test_invalid_cases(self):
        self.assertIn("missing_price", self.codes("one_time", Decimal("0.00"), "EGP"))
        self.assertIn("missing_price", self.codes("one_time", None, "EGP"))
        self.assertIn("below_minimum", self.codes("one_time", Decimal("49.00"), "EGP"))
        self.assertIn("fractional_price", self.codes("one_time", Decimal("250.50"), "EGP"))
        self.assertIn("not_approved_price", self.codes("one_time", Decimal("260.00"), "EGP"))
        self.assertIn("above_maximum", self.codes("one_time", Decimal("500.00"), "EGP"))
        self.assertIn("non_base_currency", self.codes("one_time", Decimal("250.00"), "USD"))
        self.assertIn("free_with_price", self.codes("free", Decimal("99.00"), "EGP"))
        self.assertIn("legacy_pricing_type", self.codes("paid", Decimal("250.00"), "EGP"))
        self.assertIn("invalid_pricing_type", self.codes("lifetime", Decimal("250.00"), "EGP"))


@ENFORCE_ON
class DiscountFloorTest(SimpleTestCase):
    def test_discount_cannot_go_below_minimum(self):
        self.assertEqual(pricing.apply_discount(250, percent=50), 200)   # would be 125
        self.assertEqual(pricing.apply_discount(200, percent=10), 200)
        self.assertEqual(pricing.apply_discount(450, amount=400), 200)

    def test_discount_above_floor_applies(self):
        self.assertEqual(pricing.apply_discount(450, percent=20), 360)

    def test_explicit_policy_may_go_below(self):
        self.assertEqual(pricing.apply_discount(250, percent=50, allow_below_minimum=True), 125)

    def test_discount_never_raises_a_price(self):
        # Legacy sub-minimum price (100): the floor is min(200, 100) = 100, so the
        # result is 100 — the floor never pushes a price UP, and no discount can
        # take it lower than the platform minimum allows.
        self.assertEqual(pricing.apply_discount(100, percent=10), 100)
        self.assertLessEqual(pricing.apply_discount(150, percent=10), 150)

    def test_invalid_discount_rejected(self):
        with self.assertRaises(PricingError):
            pricing.apply_discount(250, percent=150)
        with self.assertRaises(PricingError):
            pricing.apply_discount(250, amount=-5)


@override_settings(CACHES=LOCMEM, FX_DISPLAY_CURRENCIES=["EGP", "USD", "SAR", "AED"], FX_PROVIDER="manual")
class QuoteTest(TestCase):
    def setUp(self):
        cache.clear()

    def tearDown(self):
        cache.clear()

    def rate(self, cur, value, **kw):
        return ExchangeRate.objects.create(
            quote_currency=cur, rate=Decimal(value), source="manual",
            fetched_at=kw.pop("fetched_at", timezone.now()), is_active=True, **kw,
        )

    def test_egp_always_present_exact_and_not_converted(self):
        q = pricing.quote(250)
        self.assertEqual(q["EGP"]["amount"], "250")
        self.assertEqual(q["EGP"]["amount_minor"], 25000)
        self.assertTrue(q["EGP"]["available"])
        self.assertFalse(q["EGP"]["converted"])
        self.assertTrue(q["EGP"]["is_base"])

    def test_no_rates_means_unavailable_not_invented(self):
        q = pricing.quote(250)
        for cur in ("USD", "SAR", "AED"):
            self.assertFalse(q[cur]["available"], cur)
            self.assertIsNone(q[cur]["amount"], cur)
        # EGP unaffected
        self.assertEqual(q["EGP"]["amount"], "250")

    def test_automatic_conversion_for_every_configured_currency(self):
        self.rate("USD", "0.02000000")
        self.rate("SAR", "0.07500000")
        self.rate("AED", "0.07300000")
        q = pricing.quote(250)
        self.assertEqual(q["USD"]["amount"], "5")    # 5.00 stays 5
        self.assertEqual(q["SAR"]["amount"], "19")   # 18.75 rounds UP
        self.assertEqual(q["AED"]["amount"], "19")   # 18.25 rounds UP
        self.assertTrue(all(q[c]["converted"] and q[c]["is_display_only"] for c in ("USD", "SAR", "AED")))

    def test_each_price_point_scales_linearly_from_egp(self):
        self.rate("USD", "0.02000000")
        got = {p: pricing.quote(p)["USD"]["amount"] for p in pricing.approved_price_points()}
        self.assertEqual(got, {200: "4", 250: "5", 300: "6", 350: "7", 400: "8", 450: "9"})

    def test_changing_the_rate_changes_the_derived_price_and_never_the_egp(self):
        self.rate("USD", "0.02000000")
        self.assertEqual(pricing.quote(300)["USD"]["amount"], "6")
        # admin updates the rate: old row deactivated, new row created
        ExchangeRate.objects.filter(quote_currency="USD").update(is_active=False)
        self.rate("USD", "0.03000000")   # post_save signal invalidates cached rates
        q = pricing.quote(300)
        self.assertEqual(q["USD"]["amount"], "9")
        self.assertEqual(q["EGP"]["amount"], "300")          # base untouched

    def test_repeated_quotes_never_compound(self):
        self.rate("USD", "0.02000000")
        first = pricing.quote(350)["USD"]["amount"]
        for _ in range(5):
            self.assertEqual(pricing.quote(350)["USD"]["amount"], first)

    def test_quote_is_always_computed_from_the_egp_integer(self):
        self.rate("USD", "0.02000000")
        self.rate("SAR", "0.07500000")
        # EGP -> SAR directly, not EGP -> USD -> SAR
        direct = pricing.quote(400)["SAR"]["amount"]
        self.assertEqual(direct, "30")

    def test_ceiling_rounding_and_configurable_decimals(self):
        self.rate("USD", "0.01230000")       # 250 * 0.0123 = 3.075
        self.rate("SAR", "0.01230000")
        self.assertEqual(pricing.quote(250)["USD"]["amount"], "4")      # always UP, whole USD
        self.assertEqual(pricing.quote(250)["USD"]["amount_minor"], 400)
        self.assertEqual(pricing.quote(250)["SAR"]["amount"], "4")
        with override_settings(PRICE_DISPLAY_DECIMALS=2):
            self.assertEqual(pricing.quote(250)["SAR"]["amount"], "3.08")   # ceiling at 2 dp
            self.assertEqual(pricing.quote(250)["USD"]["amount"], "4")      # USD stays whole

    def test_stale_rate_is_unavailable(self):
        self.rate("USD", "0.02000000", fetched_at=timezone.now() - timedelta(hours=500))
        self.assertFalse(pricing.quote(250)["USD"]["available"])

    def test_inactive_rate_is_ignored(self):
        ExchangeRate.objects.create(
            quote_currency="USD", rate=Decimal("0.02"), source="manual",
            fetched_at=timezone.now(), is_active=False,
        )
        self.assertFalse(pricing.quote(250)["USD"]["available"])

    def test_unsupported_display_currency_is_skipped(self):
        with override_settings(FX_DISPLAY_CURRENCIES=["EGP", "USD", "XYZ"]):
            q = pricing.quote(250)
            self.assertNotIn("XYZ", q)
            self.assertIn("USD", q)

    def test_quote_rejects_non_whole_base(self):
        with self.assertRaises(PricingError):
            pricing.quote("249.99")


@override_settings(CACHES=LOCMEM)
class CacheInvalidationTest(TestCase):
    def test_invalidate_bumps_catalog_version_and_clears_featured(self):
        cache.clear()
        v0 = pricing.get_catalog_cache_version()
        cache.set(pricing.FEATURED_CACHE_KEY, ["stale"], 3600)
        pricing.invalidate_price_caches()
        self.assertEqual(pricing.get_catalog_cache_version(), v0 + 1)
        self.assertIsNone(cache.get(pricing.FEATURED_CACHE_KEY))

    def test_exchange_rate_save_invalidates(self):
        cache.clear()
        v0 = pricing.get_catalog_cache_version()
        ExchangeRate.objects.create(
            quote_currency="USD", rate=Decimal("0.02"), source="manual",
            fetched_at=timezone.now(), is_active=True,
        )
        self.assertGreater(pricing.get_catalog_cache_version(), v0)


class FreeFormPricingTests(SimpleTestCase):
    """P24-A5: Free-form pricing tests when enforce_price_points is OFF."""

    @override_settings(PAYMENTS_ENABLED=True)
    def test_validate_course_base_price_free_form_accepts_any_whole_price(self):
        """With enforce_price_points OFF, any whole price >= 1 should be accepted."""
        from .pricing import validate_course_base_price

        # Mock PricingSettings to return enforce_price_points=False
        with mock.patch('api.payments.pricing.PricingSettings.load') as mock_load:
            mock_settings = mock.Mock()
            mock_settings.enforce_price_points = False
            mock_load.return_value = mock_settings

            # Test various prices
            self.assertEqual(validate_course_base_price(1), 1)
            self.assertEqual(validate_course_base_price(137), 137)
            self.assertEqual(validate_course_base_price(999), 999)
            self.assertEqual(validate_course_base_price(2000), 2000)
            self.assertEqual(validate_course_base_price(10000), 10000)

    @override_settings(PAYMENTS_ENABLED=True)
    def test_validate_course_base_price_free_form_rejects_fractional(self):
        """Free-form still rejects fractional prices."""
        from .pricing import validate_course_base_price, PricingError

        with mock.patch('api.payments.pricing.PricingSettings.load') as mock_load:
            mock_settings = mock.Mock()
            mock_settings.enforce_price_points = False
            mock_load.return_value = mock_settings

            with self.assertRaises(PricingError) as ctx:
                validate_course_base_price(137.50)
            self.assertEqual(ctx.exception.code, 'fractional_price')

    @override_settings(PAYMENTS_ENABLED=True)
    def test_validate_course_base_price_free_form_rejects_zero(self):
        """Free-form rejects price of 0 (must be at least 1)."""
        from .pricing import validate_course_base_price, PricingError

        with mock.patch('api.payments.pricing.PricingSettings.load') as mock_load:
            mock_settings = mock.Mock()
            mock_settings.enforce_price_points = False
            mock_load.return_value = mock_settings

            with self.assertRaises(PricingError) as ctx:
                validate_course_base_price(0)
            self.assertEqual(ctx.exception.code, 'negative_price')

    @override_settings(PAYMENTS_ENABLED=True)
    def test_price_point_warnings_free_form_off(self):
        """With enforce_price_points OFF, price_point_warnings returns suggestions only."""
        from .pricing import price_point_warnings

        with mock.patch('api.payments.pricing.PricingSettings.load') as mock_load:
            mock_settings = mock.Mock()
            mock_settings.enforce_price_points = False
            mock_load.return_value = mock_settings

            # For 275 (not on ladder but free-form), should get warnings
            warnings = price_point_warnings(275)
            self.assertTrue(len(warnings) > 0)  # Suggestions exist
            self.assertEqual(warnings[0]['code'], 'not_approved_price')

            # For 137 (below minimum)
            warnings = price_point_warnings(137)
            self.assertTrue(len(warnings) > 0)
            self.assertEqual(warnings[0]['code'], 'below_minimum')

            # For 500 (above maximum)
            warnings = price_point_warnings(500)
            self.assertTrue(len(warnings) > 0)
            self.assertEqual(warnings[0]['code'], 'above_maximum')
