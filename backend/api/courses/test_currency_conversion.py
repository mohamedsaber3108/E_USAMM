"""
Currency conversion + round-up + fixed USD surcharge (api/payments/pricing.py).

Formula under test (the ONE function `convert_course_price`):
    converted = EGP_base × rate(EGP→X) + surcharge_USD × rate(USD→X)
    final     = ceiling(converted)              (USD always whole dollars)
EGP itself is never converted, never surcharged, and is what checkout charges.
"""
import io
import math
from decimal import Decimal
from fractions import Fraction
from unittest.mock import patch

from django.core.cache import cache
from django.core.management import call_command
from django.test import SimpleTestCase, TestCase, override_settings
from django.utils import timezone

from api.core.models import AdminAuditLog
from api.courses.test_pricing_admin import BASE, PricingFixtureMixin
from api.payments import pricing
from api.payments.fx import CurrencyConversionService, FxSyncError, sync_rates_from_provider
from api.payments.models import ExchangeRate, Order, PricingSettings
from api.payments.pricing import PricingError, convert_course_price, quote, round_up_price

LOCMEM = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
CURRENCIES = ["EGP", "USD", "SAR", "AED"]
# Real EGP-based rates (open.er-api.com, 2026-11-10) — realistic, non-round values.
LIVE = {"USD": "0.01852700", "SAR": "0.06935300", "AED": "0.06791900"}
FX = dict(CACHES=LOCMEM, FX_DISPLAY_CURRENCIES=CURRENCIES, FX_PROVIDER="manual",
          PRICE_DISPLAY_DECIMALS=0, PRICE_WHOLE_UNIT_CURRENCIES=["USD"])


def set_rates(rates):
    for cur, value in rates.items():
        ExchangeRate.objects.filter(quote_currency=cur, is_active=True).update(is_active=False)
        ExchangeRate.objects.create(quote_currency=cur, rate=Decimal(value), source="manual",
                                    fetched_at=timezone.now(), is_active=True)


def set_surcharge(value):
    ps = PricingSettings.load()
    ps.usd_surcharge = Decimal(str(value))
    ps.save()


def expected(base, cur, surcharge, rates):
    """Independent reference implementation of the formula (exact fractions)."""
    if cur == "EGP":
        return Decimal(base)
    r = Fraction(Decimal(rates[cur]))
    usd = Fraction(Decimal(rates["USD"]))
    value = Fraction(base) * r + Fraction(Decimal(str(surcharge))) * r / usd
    return Decimal(math.ceil(value))


@override_settings(PRICE_DISPLAY_DECIMALS=0, PRICE_WHOLE_UNIT_CURRENCIES=["USD"])
class RoundUpTest(SimpleTestCase):
    def test_directive_examples_usd(self):
        for raw in ("3.10", "3.50", "3.99", "4.00", "3.0000001"):
            self.assertEqual(str(round_up_price(raw, "USD")), "4", raw)
        self.assertEqual(str(round_up_price("4.0000001", "USD")), "5")

    def test_never_rounds_down(self):
        for raw in ("0.01", "4.0001", "17.338250", "199.999"):
            got = round_up_price(raw, "SAR")
            self.assertGreaterEqual(got, Decimal(raw))
            self.assertLess(got - Decimal(raw), 1)

    def test_exact_values_stay(self):
        self.assertEqual(round_up_price("4", "USD"), Decimal("4"))
        self.assertEqual(round_up_price(Fraction(30), "SAR"), Decimal("30"))

    def test_decimal_currencies_use_their_precision_but_usd_stays_whole(self):
        with override_settings(PRICE_DISPLAY_DECIMALS=2):
            self.assertEqual(str(round_up_price("3.101", "SAR")), "3.11")
            self.assertEqual(str(round_up_price("3.10", "SAR")), "3.10")
            self.assertEqual(str(round_up_price("3.10", "USD")), "4")
        with override_settings(PRICE_DISPLAY_DECIMALS=5):   # clamped to 2 minor units
            self.assertEqual(str(round_up_price("3.1011", "AED")), "3.11")

    def test_negative_rejected(self):
        with self.assertRaises(PricingError):
            round_up_price("-1", "USD")


@override_settings(**FX)
class ConversionFormulaTest(TestCase):
    def setUp(self):
        cache.clear()
        set_rates(LIVE)

    def tearDown(self):
        cache.clear()

    def test_default_surcharge_is_zero_and_single_row(self):
        self.assertEqual(pricing.get_usd_surcharge(), Decimal("0"))
        PricingSettings.load(); PricingSettings.load()
        self.assertEqual(PricingSettings.objects.count(), 1)

    def test_every_supported_currency_every_price_point(self):
        set_surcharge("2")
        self.assertEqual(CurrencyConversionService.display_currencies(), CURRENCIES)
        for base in pricing.approved_price_points():
            q = quote(base)
            self.assertEqual(set(q), set(CURRENCIES))
            for cur in CURRENCIES:
                want = expected(base, cur, "2", LIVE)
                self.assertTrue(q[cur]["available"], (base, cur))
                self.assertEqual(Decimal(q[cur]["amount"]), want, (base, cur, q[cur]))

    def test_worked_example_250_egp_with_2_usd(self):
        set_surcharge("2")
        q = quote(250)
        # USD: 250 × 0.018527 = 4.63175 ; + 2 = 6.63175 -> 7
        self.assertEqual(q["USD"]["amount"], "7")
        self.assertEqual(q["USD"]["unrounded_amount"], "6.631750")
        # SAR: 17.33825 + 2 × (0.069353 / 0.018527 = 3.743347...) = 24.824944... -> 25
        self.assertEqual(q["SAR"]["amount"], "25")
        # AED: 16.97975 + 2 × 3.665947... = 24.311644... -> 25
        self.assertEqual(q["AED"]["amount"], "25")
        self.assertEqual(q["EGP"]["amount"], "250")          # EGP: no surcharge, unchanged

    def test_without_surcharge(self):
        q = quote(250)
        self.assertEqual((q["USD"]["amount"], q["SAR"]["amount"], q["AED"]["amount"]), ("5", "18", "17"))

    def test_surcharge_added_exactly_once(self):
        set_rates({"USD": "0.02", "SAR": "0.075"})        # 1 USD = 3.75 SAR exactly
        set_surcharge("1")
        q = quote(250)
        self.assertEqual(q["USD"]["amount"], "6")           # 5 + 1, exact -> not 7, not 7 (twice)
        self.assertEqual(q["SAR"]["amount"], "23")          # 18.75 + 3.75 = 22.5 -> 23
        self.assertEqual(q["SAR"]["surcharge_amount"], "3.750000")
        set_surcharge("2")
        self.assertEqual(quote(300)["SAR"]["amount"], "30")  # 22.5 + 7.5 = 30 exact, stays 30

    def test_no_decimal_usd_ever(self):
        set_surcharge("1.37")
        for rate in ("0.018527", "0.0201", "0.0199999", "0.02"):
            set_rates({"USD": rate})
            for base in pricing.approved_price_points():
                usd = quote(base)["USD"]
                self.assertNotIn(".", usd["amount"], (rate, base))
                self.assertEqual(usd["amount_minor"] % 100, 0)
                self.assertGreaterEqual(Decimal(usd["amount"]), Decimal(usd["unrounded_amount"]))

    def test_changing_the_surcharge_updates_every_quote_immediately(self):
        self.assertEqual(quote(400)["USD"]["amount"], "8")    # 7.4108 -> 8
        set_surcharge("5")                                    # post_save clears caches
        self.assertEqual(quote(400)["USD"]["amount"], "13")   # 12.4108 -> 13
        self.assertEqual(quote(400)["EGP"]["amount"], "400")

    def test_rate_change_recalculates(self):
        set_surcharge("2")
        before = quote(250)["SAR"]["amount"]
        set_rates({"SAR": "0.08"})
        self.assertNotEqual(quote(250)["SAR"]["amount"], before)

    def test_missing_usd_rate_with_surcharge_means_unavailable_not_invented(self):
        ExchangeRate.objects.filter(quote_currency="USD").update(is_active=False)
        pricing.invalidate_price_caches()
        self.assertTrue(quote(250)["SAR"]["available"])      # no surcharge -> USD rate not needed
        set_surcharge("2")
        q = quote(250)
        self.assertFalse(q["SAR"]["available"])               # cannot convert the surcharge
        self.assertFalse(q["USD"]["available"])
        self.assertTrue(q["EGP"]["available"])

    def test_function_never_mutates_or_surcharges_egp(self):
        set_surcharge("3")
        r = convert_course_price(350, "EGP")
        self.assertEqual((r["amount"], r["surcharge_amount"]), (Decimal(350), Decimal(0)))
        with self.assertRaises(PricingError):
            convert_course_price(350, "USD", surcharge_usd="-1")


def payload(**rates):
    return {"result": "success", "base_code": "EGP", "time_last_update_unix": int(timezone.now().timestamp()),
            "rates": {"EGP": 1, **rates}}


@override_settings(**FX, FX_RATES_SYNC_URL="https://rates.example/latest/EGP")
class RateSyncTest(TestCase):
    def setUp(self):
        cache.clear()

    def test_sync_stores_every_display_currency(self):
        fake = lambda url, timeout: payload(USD=0.018527, SAR=0.069353, AED=0.067919, EUR=0.016)
        s = sync_rates_from_provider(fetch=fake)
        self.assertEqual(set(s["updated"]), {"USD", "SAR", "AED"})
        self.assertEqual(ExchangeRate.objects.filter(is_active=True, source="external").count(), 3)
        self.assertFalse(ExchangeRate.objects.filter(quote_currency="EUR").exists())   # not displayed
        self.assertEqual(quote(250)["USD"]["amount"], "5")

    def test_second_identical_sync_is_unchanged_and_new_rate_replaces(self):
        fake = lambda url, timeout: payload(USD=0.0185, SAR=0.0693, AED=0.0679)
        sync_rates_from_provider(fetch=fake)
        s = sync_rates_from_provider(fetch=fake)
        self.assertEqual(sorted(s["unchanged"]), ["AED", "SAR", "USD"])
        sync_rates_from_provider(fetch=lambda u, t: payload(USD=0.03, SAR=0.0693, AED=0.0679))
        self.assertEqual(ExchangeRate.objects.filter(quote_currency="USD", is_active=True).count(), 1)
        self.assertEqual(quote(250)["USD"]["amount"], "8")    # 7.5 -> 8

    def test_usd_is_synced_even_if_not_displayed(self):
        with override_settings(FX_DISPLAY_CURRENCIES=["EGP", "SAR"]):
            s = sync_rates_from_provider(fetch=lambda u, t: payload(USD=0.02, SAR=0.075))
        self.assertIn("USD", s["updated"])

    def test_missing_and_bad_data_never_invent_rates(self):
        s = sync_rates_from_provider(fetch=lambda u, t: payload(USD=0.02, SAR=-1))
        self.assertEqual((s["missing"], s["invalid"]), (["AED"], ["SAR"]))
        self.assertFalse(ExchangeRate.objects.filter(quote_currency__in=["SAR", "AED"]).exists())
        for bad in ({"result": "error", "error-type": "x"}, {"result": "success", "base_code": "USD", "rates": {}}):
            with self.assertRaises(FxSyncError):
                sync_rates_from_provider(fetch=lambda u, t, b=bad: b)
        def boom(u, t):
            raise OSError("network down")
        with self.assertRaises(FxSyncError):
            sync_rates_from_provider(fetch=boom)

    def test_dry_run_writes_nothing(self):
        s = sync_rates_from_provider(fetch=lambda u, t: payload(USD=0.02, SAR=0.075, AED=0.07), dry_run=True)
        self.assertEqual(len(s["updated"]), 3)
        self.assertEqual(ExchangeRate.objects.count(), 0)

    def test_management_command(self):
        with patch("api.payments.fx._fetch_json", return_value=payload(USD=0.02, SAR=0.075, AED=0.07)):
            out = io.StringIO()
            call_command("sync_exchange_rates", stdout=out)
        self.assertEqual(ExchangeRate.objects.filter(is_active=True).count(), 3)
        self.assertIn("250 EGP -> USD 5", out.getvalue())


@override_settings(**FX)
class SurchargeAdminAndConsistencyTest(PricingFixtureMixin, TestCase):
    def setUp(self):
        cache.clear()
        self.build()
        set_rates(LIVE)

    def put(self, user, value):
        return self.client_for(user).put(f"{BASE}/settings/", {"usd_surcharge": value}, format="json")

    def test_permissions(self):
        self.assertEqual(self.client_for(self.staff_plain).get(f"{BASE}/settings/").status_code, 200)
        self.assertIn(self.client_for(None).get(f"{BASE}/settings/").status_code, (401, 403))
        for user in (None, self.student, self.staff_plain, self.staff_currency):
            self.assertIn(self.put(user, "3").status_code, (401, 403), user)
        self.assertEqual(PricingSettings.load().usd_surcharge, Decimal("0"))
        self.assertEqual(self.put(self.superuser, "1").status_code, 200)

    def test_validation(self):
        for bad in ("-1", "abc", "1.234", "5000", None, ""):
            self.assertEqual(self.put(self.staff_pricing, bad).status_code, 400, bad)
        self.assertEqual(PricingSettings.load().usd_surcharge, Decimal("0"))

    def test_update_applies_everywhere_and_is_audited(self):
        r = self.put(self.staff_pricing, "2")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()["usd_surcharge"], "2.00")
        self.assertEqual(r.json()["price_decimals"]["USD"], 0)
        log = AdminAuditLog.objects.filter(model_name="PricingSettings").latest("id")
        self.assertEqual((log.changes["before"], log.changes["after"]), ("0.00", "2.00"))

        want = {c: str(expected(250, c, "2", LIVE)) for c in CURRENCIES}
        public = self.client_for(None)
        detail = public.get(f"/api/v1/courses/{self.c250.slug}/").json()["price_quotes"]
        listing = {i["slug"]: i for i in rows_of(public.get("/api/v1/courses/"))}["c-250"]["price_quotes"]
        legacy = {i["slug"]: i for i in rows_of(public.get("/api/v1/pricing/courses/"))
                  if i.get("slug")}.get("c-250", {}).get("price_quotes")
        admin_row = {i["slug"]: i for i in rows_of(self.client_for(self.staff_plain).get(f"{BASE}/courses/"))}["c-250"]["price_quotes"]
        for name, quotes in (("detail", detail), ("list", listing), ("pricing", legacy), ("admin", admin_row)):
            self.assertIsNotNone(quotes, name)
            self.assertEqual({c: quotes[c]["amount"] for c in CURRENCIES}, want, name)
        self.assertEqual(want["USD"], "7")

    def test_checkout_still_charges_egp_base_without_surcharge(self):
        self.put(self.staff_pricing, "4")
        self.client_for(self.student).post("/api/v1/payments/checkout/",
                                           {"item_type": "course", "item_id": self.c250.pk}, format="json")
        order = Order.objects.get(user=self.student, course=self.c250)
        self.assertEqual((order.amount, order.currency), (Decimal("250.00"), "EGP"))
        self.assertEqual(self.reload(self.c250).price, Decimal("250.00"))

    def test_sync_endpoint_requires_currency_manage(self):
        self.assertEqual(self.client_for(self.staff_pricing).post(f"{BASE}/rates/sync/").status_code, 403)
        with patch("api.courses.views_pricing_admin.sync_rates_from_provider",
                   return_value={"updated": {"USD": {}}, "missing": [], "unchanged": [], "invalid": []}):
            r = self.client_for(self.staff_currency).post(f"{BASE}/rates/sync/")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertIn("sync", r.json())


def rows_of(resp):
    data = resp.json()
    return data["results"] if isinstance(data, dict) and "results" in data else data


@override_settings(**FX, FX_AUTO_SYNC=True, FX_RATES_SYNC_URL="https://rates.example/latest/EGP")
class AutoSyncTest(TestCase):
    """A fresh install with no rates converts as soon as a price is requested."""

    def setUp(self):
        cache.clear()

    def test_missing_rates_are_fetched_once_and_used(self):
        calls = []
        def fake(url, timeout):
            calls.append(url)
            return payload(USD=0.018527, SAR=0.069353, AED=0.067919)
        with patch("api.payments.fx._fetch_json", side_effect=fake):
            q = quote(250)
            quote(400)
        self.assertEqual((q["USD"]["amount"], q["SAR"]["amount"], q["AED"]["amount"]), ("5", "18", "17"))
        self.assertEqual(len(calls), 1)                      # one fetch, not one per currency/request

    def test_source_down_falls_back_to_egp_and_does_not_retry_every_request(self):
        with patch("api.payments.fx._fetch_json", side_effect=OSError("down")) as m:
            self.assertFalse(quote(250)["USD"]["available"])
            self.assertFalse(quote(300)["SAR"]["available"])
        self.assertEqual(m.call_count, 1)

    @override_settings(FX_AUTO_SYNC=False)
    def test_disabled(self):
        with patch("api.payments.fx._fetch_json") as m:
            self.assertFalse(quote(250)["USD"]["available"])
        m.assert_not_called()
