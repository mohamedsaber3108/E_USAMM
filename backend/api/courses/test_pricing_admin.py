"""
Admin pricing dashboard API + price write path tests.

Verifies, end to end:
  * RBAC (staff read; pricing_edit / currency_manage for writes)
  * SERVER-SIDE validation: only approved price points, no decimals, no < 200
  * atomic bulk updates, audit trail, enrollments/orders untouched
  * exchange-rate edits change derived prices (public API) but never EGP
  * catalog cache invalidation after price / rate changes
  * legacy endpoints now enforce the same rules
  * checkout charges the stored EGP amount
"""
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from api.core.models import AdminAuditLog
from api.courses.models import Course, CourseCategory, CourseEnrollment
from api.payments.models import ExchangeRate, Order

User = get_user_model()
LOCMEM = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
BASE = "/api/v1/pricing/admin"


def grant(user, *codenames):
    for code in codenames:
        user.user_permissions.add(
            Permission.objects.get(content_type__app_label="payments", codename=code)
        )
    return User.objects.get(pk=user.pk)  # fresh instance: no stale perm cache


def rows(resp):
    data = resp.json()
    return data["results"] if isinstance(data, dict) and "results" in data else data


class PricingFixtureMixin:
    def build(self):
        # Course post_save signals enqueue translation/notification jobs through
        # django_rq; there is no Redis in the test environment, so use a mock queue
        # (same approach as api/courses/tests.py). Pricing logic is unaffected.
        patcher = patch("django_rq.get_queue")
        patcher.start()
        self.addCleanup(patcher.stop)

        self.instructor = User.objects.create_user(email="inst@t.com", password="pw12345!", first_name="I", last_name="N")
        self.cat_tech = CourseCategory.objects.create(name="Technology", slug="technology")
        self.cat_soft = CourseCategory.objects.create(name="Soft Skills", slug="soft-skills")

        self.superuser = User.objects.create_superuser(email="root@t.com", password="pw12345!")
        self.staff_plain = User.objects.create_user(email="staff@t.com", password="pw12345!", is_staff=True)
        self.staff_pricing = grant(User.objects.create_user(email="p@t.com", password="pw12345!", is_staff=True), "pricing_edit")
        self.staff_currency = grant(User.objects.create_user(email="c@t.com", password="pw12345!", is_staff=True), "currency_manage")
        self.student = User.objects.create_user(email="s@t.com", password="pw12345!")

        self.c250 = self.course("c-250", "250.00", cat=self.cat_tech)
        self.c_low = self.course("c-low", "49.00", cat=self.cat_soft)               # below minimum
        self.c_free = self.course("c-free", "0.00", "free", cat=self.cat_soft)
        self.c_missing = self.course("c-missing", "0.00", "one_time", cat=self.cat_tech)  # missing price
        self.c_legacy = self.course("c-legacy", "300.00", "paid", cat=self.cat_tech)      # legacy type

    def course(self, slug, price, ptype="one_time", cat=None, status="published", **kw):
        return Course.objects.create(
            title=f"Course {slug}", slug=slug, description="d", category=cat or self.cat_tech,
            instructor=self.instructor, status=status, duration_hours=kw.pop("duration_hours", 5),
            pricing_type=ptype, price=Decimal(price), currency=kw.pop("currency", "EGP"), **kw,
        )

    def client_for(self, user):
        c = APIClient()
        if user:
            c.force_authenticate(user=user)
        return c

    def reload(self, c):
        return Course.objects.get(pk=c.pk)


@override_settings(CACHES=LOCMEM)
@patch("api.payments.pricing.enforce_price_points", new=lambda: True)
class AdminPricingApiTest(PricingFixtureMixin, TestCase):
    def setUp(self):
        cache.clear()
        self.build()

    # ── access control ──────────────────────────────────────────────────────
    def test_list_requires_staff(self):
        self.assertIn(self.client_for(None).get(f"{BASE}/courses/").status_code, (401, 403))
        self.assertEqual(self.client_for(self.student).get(f"{BASE}/courses/").status_code, 403)
        self.assertEqual(self.client_for(self.staff_plain).get(f"{BASE}/courses/").status_code, 200)

    def test_writes_require_pricing_edit_permission(self):
        for user in (self.student, self.staff_plain, self.staff_currency):
            r = self.client_for(user).patch(f"{BASE}/courses/{self.c250.pk}/", {"price": 300}, format="json")
            self.assertEqual(r.status_code, 403, user.email)
            b = self.client_for(user).post(f"{BASE}/bulk/", {"course_ids": [self.c250.pk], "price": 300}, format="json")
            self.assertEqual(b.status_code, 403, user.email)
        self.assertEqual(self.reload(self.c250).price, Decimal("250.00"))

    # ── list / filters ──────────────────────────────────────────────────────
    def test_list_exposes_base_price_validity_and_issues(self):
        r = self.client_for(self.staff_plain).get(f"{BASE}/courses/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["approved_price_points"], [200, 250, 300, 350, 400, 450])
        by_slug = {x["slug"]: x for x in rows(r)}
        self.assertTrue(by_slug["c-250"]["is_valid"])
        self.assertEqual(by_slug["c-250"]["base_price_egp"], 250)
        self.assertFalse(by_slug["c-low"]["is_valid"])
        self.assertEqual(by_slug["c-low"]["issues"][0]["code"], "below_minimum")
        self.assertEqual(by_slug["c-missing"]["issues"][0]["code"], "missing_price")
        self.assertIn("legacy_pricing_type", {i["code"] for i in by_slug["c-legacy"]["issues"]})
        self.assertTrue(by_slug["c-free"]["is_valid"])
        self.assertTrue(by_slug["c-free"]["is_free"])

    def test_filters_ordering_and_paging(self):
        c = self.client_for(self.staff_plain)
        bad = {x["slug"] for x in rows(c.get(f"{BASE}/courses/", {"validity": "invalid"}))}
        self.assertEqual(bad, {"c-low", "c-missing", "c-legacy"})
        good = {x["slug"] for x in rows(c.get(f"{BASE}/courses/", {"validity": "valid"}))}
        self.assertEqual(good, {"c-250", "c-free"})
        self.assertEqual([x["slug"] for x in rows(c.get(f"{BASE}/courses/", {"price": "250"}))], ["c-250"])
        zero = {x["slug"] for x in rows(c.get(f"{BASE}/courses/", {"price": "free"}))}
        self.assertEqual(zero, {"c-free", "c-missing"})          # price == 0 (free or missing)
        soft = {x["slug"] for x in rows(c.get(f"{BASE}/courses/", {"category": self.cat_soft.pk}))}
        self.assertEqual(soft, {"c-low", "c-free"})
        desc = [x["slug"] for x in rows(c.get(f"{BASE}/courses/", {"ordering": "-price"}))]
        self.assertEqual(desc[0], "c-legacy")  # 300 is the highest stored price
        page = c.get(f"{BASE}/courses/", {"page_size": 2, "page": 2}).json()
        self.assertEqual(page["count"], 5)
        self.assertEqual(len(page["results"]), 2)
        self.assertEqual(c.get(f"{BASE}/courses/", {"category": "x"}).status_code, 400)

    # ── single update: server-side validation ───────────────────────────────
    def test_valid_price_update_is_saved_and_audited(self):
        r = self.client_for(self.staff_pricing).patch(f"{BASE}/courses/{self.c_low.pk}/", {"price": 300}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(self.reload(self.c_low).price, Decimal("300.00"))
        self.assertEqual(r.json()["base_price_egp"], 300)
        self.assertTrue(r.json()["is_valid"])
        log = AdminAuditLog.objects.filter(model_name="Course", object_id=str(self.c_low.pk)).latest("created_at")
        self.assertEqual(log.user_id, self.staff_pricing.pk)
        self.assertEqual(log.changes["after"]["price"], "300")
        self.assertEqual(log.changes["before"]["price"], "49.00")

    def test_invalid_prices_are_rejected_by_the_server(self):
        c = self.client_for(self.staff_pricing)
        for bad in (0, 1, 100, 199, 225, 260, 299, 451, 500, 249.99, "249.99", "abc", -250, None, True, ""):
            r = c.patch(f"{BASE}/courses/{self.c250.pk}/", {"price": bad}, format="json")
            self.assertEqual(r.status_code, 400, f"{bad!r} -> {r.status_code} {r.content}")
            self.assertEqual(self.reload(self.c250).price, Decimal("250.00"), f"{bad!r} changed the price")

    def test_every_approved_price_point_is_accepted(self):
        c = self.client_for(self.staff_pricing)
        for p in (200, 250, 300, 350, 400, 450):
            r = c.patch(f"{BASE}/courses/{self.c250.pk}/", {"price": p}, format="json")
            self.assertEqual(r.status_code, 200, f"{p}: {r.content}")
            self.assertEqual(self.reload(self.c250).price, Decimal(p))

    def test_superuser_can_edit_without_explicit_permission(self):
        r = self.client_for(self.superuser).patch(f"{BASE}/courses/{self.c250.pk}/", {"price": 400}, format="json")
        self.assertEqual(r.status_code, 200)

    def test_free_to_paid_needs_explicit_type_and_valid_price(self):
        c = self.client_for(self.staff_pricing)
        # price alone on a FREE course is rejected (free must stay 0)
        self.assertEqual(c.patch(f"{BASE}/courses/{self.c_free.pk}/", {"price": 250}, format="json").status_code, 400)
        # paid without a price is rejected
        self.assertEqual(c.patch(f"{BASE}/courses/{self.c_free.pk}/", {"pricing_type": "one_time"}, format="json").status_code, 400)
        # paid with price 0 is rejected
        self.assertEqual(c.patch(f"{BASE}/courses/{self.c_free.pk}/", {"pricing_type": "one_time", "price": 0}, format="json").status_code, 400)
        self.assertEqual(self.reload(self.c_free).pricing_type, "free")
        ok = c.patch(f"{BASE}/courses/{self.c_free.pk}/", {"pricing_type": "one_time", "price": 250}, format="json")
        self.assertEqual(ok.status_code, 200, ok.content)
        self.assertEqual(self.reload(self.c_free).price, Decimal("250.00"))

    def test_paid_to_free_zeroes_the_price(self):
        r = self.client_for(self.staff_pricing).patch(f"{BASE}/courses/{self.c250.pk}/", {"pricing_type": "free"}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        course = self.reload(self.c250)
        self.assertEqual((course.pricing_type, course.price), ("free", Decimal("0.00")))

    def test_legacy_paid_alias_is_normalised(self):
        r = self.client_for(self.staff_pricing).patch(f"{BASE}/courses/{self.c250.pk}/", {"pricing_type": "paid", "price": 300}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(self.reload(self.c250).pricing_type, "one_time")

    def test_unknown_course_is_404_and_empty_body_400(self):
        c = self.client_for(self.staff_pricing)
        self.assertEqual(c.patch(f"{BASE}/courses/999999/", {"price": 300}, format="json").status_code, 404)
        self.assertEqual(c.patch(f"{BASE}/courses/{self.c250.pk}/", {}, format="json").status_code, 400)

    def test_update_does_not_touch_enrollments_or_existing_orders(self):
        CourseEnrollment.objects.create(user=self.student, course=self.c250, status="active")
        order = Order.objects.create(
            user=self.student, item_type="course", course=self.c250,
            amount=Decimal("250.00"), currency="EGP", provider="manual", status="paid",
        )
        self.client_for(self.staff_pricing).patch(f"{BASE}/courses/{self.c250.pk}/", {"price": 450}, format="json")
        self.assertTrue(CourseEnrollment.objects.filter(user=self.student, course=self.c250).exists())
        order.refresh_from_db()
        self.assertEqual((order.amount, order.status), (Decimal("250.00"), "paid"))   # snapshot intact

    # ── bulk ────────────────────────────────────────────────────────────────
    def test_bulk_update_applies_to_all_selected(self):
        ids = [self.c250.pk, self.c_low.pk, self.c_missing.pk]
        r = self.client_for(self.staff_pricing).post(f"{BASE}/bulk/", {"course_ids": ids, "price": 350}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()["updated_count"], 3)
        for pk in ids:
            self.assertEqual(Course.objects.get(pk=pk).price, Decimal("350.00"))

    def test_bulk_is_all_or_nothing(self):
        c = self.client_for(self.staff_pricing)
        r = c.post(f"{BASE}/bulk/", {"course_ids": [self.c250.pk, self.c_low.pk, 999999], "price": 400}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(self.reload(self.c250).price, Decimal("250.00"))
        self.assertEqual(self.reload(self.c_low).price, Decimal("49.00"))
        # an off-ladder bulk price is rejected before any write
        r = c.post(f"{BASE}/bulk/", {"course_ids": [self.c250.pk], "price": 360}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(self.reload(self.c250).price, Decimal("250.00"))

    def test_bulk_input_validation(self):
        c = self.client_for(self.staff_pricing)
        for body in ({}, {"course_ids": []}, {"course_ids": "x", "price": 300}, {"course_ids": ["a"], "price": 300}, {"course_ids": [self.c250.pk]}):
            self.assertEqual(c.post(f"{BASE}/bulk/", body, format="json").status_code, 400, body)

    # ── summary ─────────────────────────────────────────────────────────────
    def test_summary_distribution_and_invalid_rows(self):
        self.course("c-400a", "400.00")
        self.course("c-400b", "400.00")
        s = self.client_for(self.staff_plain).get(f"{BASE}/summary/").json()
        self.assertEqual(s["total"], 7)
        self.assertEqual(s["free"], 1)
        self.assertEqual(s["paid_valid"], 3)
        self.assertEqual(s["invalid_count"], 3)
        dist = {d["price"]: d["count"] for d in s["distribution"]}
        self.assertEqual(dist[250], 1)
        self.assertEqual(dist[400], 2)
        self.assertEqual(sum(d["count"] for d in s["distribution"]), s["paid_valid"])
        self.assertEqual({r["slug"] for r in s["invalid"]}, {"c-low", "c-missing", "c-legacy"})
        self.assertEqual(s["invalid_by_issue"]["below_minimum"], 1)
        self.assertEqual((s["min_price"], s["max_price"]), (250, 400))
        self.assertTrue({c["category_name"] for c in s["by_category"]} >= {"Technology", "Soft Skills"})

    # ── exchange rates ──────────────────────────────────────────────────────
    def test_rates_view_needs_staff_and_shows_ladder_preview(self):
        self.assertEqual(self.client_for(self.student).get(f"{BASE}/rates/").status_code, 403)
        r = self.client_for(self.staff_plain).get(f"{BASE}/rates/").json()
        self.assertEqual(r["base_currency"], "EGP")
        self.assertEqual([x["price"] for x in r["ladder_preview"]], [200, 250, 300, 350, 400, 450])
        self.assertFalse({x["currency"]: x for x in r["rates"]}["USD"]["available"])

    def test_rate_update_requires_currency_manage(self):
        for user in (self.student, self.staff_plain, self.staff_pricing):
            self.assertEqual(self.client_for(user).put(f"{BASE}/rates/USD/", {"rate": "0.02"}, format="json").status_code, 403)
        self.assertEqual(ExchangeRate.objects.count(), 0)

    def test_rate_update_validation(self):
        c = self.client_for(self.staff_currency)
        for code, rate in (("EGP", "1"), ("XYZ", "0.5"), ("USD", "0"), ("USD", "-1"), ("USD", "abc"),
                           ("USD", None), ("USD", "0.123456789"), ("USD", "99999999")):
            r = c.put(f"{BASE}/rates/{code}/", {"rate": rate}, format="json")
            self.assertEqual(r.status_code, 400, f"{code} {rate!r}: {r.content}")
        self.assertEqual(ExchangeRate.objects.count(), 0)

    def test_rate_update_keeps_one_active_row_and_audits(self):
        c = self.client_for(self.staff_currency)
        self.assertEqual(c.put(f"{BASE}/rates/USD/", {"rate": "0.02", "note": "first"}, format="json").status_code, 200)
        self.assertEqual(c.put(f"{BASE}/rates/usd/", {"rate": "0.03"}, format="json").status_code, 200)
        self.assertEqual(ExchangeRate.objects.filter(quote_currency="USD").count(), 2)   # history kept
        active = ExchangeRate.objects.filter(quote_currency="USD", is_active=True)
        self.assertEqual(active.count(), 1)
        self.assertEqual(active.first().rate, Decimal("0.03000000"))
        self.assertTrue(AdminAuditLog.objects.filter(model_name="ExchangeRate").exists())

    def test_rate_change_updates_public_quotes_and_never_the_egp_price(self):
        rc = self.client_for(self.staff_currency)
        public = self.client_for(None)
        url = f"/api/v1/courses/{self.c250.slug}/"

        before = public.get(url).json()
        self.assertFalse(before["price_quotes"]["USD"]["available"])        # no rate yet => EGP only
        self.assertEqual(before["price"], "250.00")

        rc.put(f"{BASE}/rates/USD/", {"rate": "0.02"}, format="json")
        d1 = public.get(url).json()
        self.assertEqual(d1["price_quotes"]["USD"]["amount"], "5")
        self.assertTrue(d1["price_quotes"]["USD"]["is_display_only"])

        rc.put(f"{BASE}/rates/USD/", {"rate": "0.03"}, format="json")
        d2 = public.get(url).json()
        self.assertEqual(d2["price_quotes"]["USD"]["amount"], "8")          # 7.50 -> rounded UP, recalculated
        self.assertEqual(d2["price"], "250.00")                              # base untouched
        self.assertEqual(d2["base_price_egp"], 250)
        self.assertEqual(d2["currency"], "EGP")

    # ── public API fields & cache ───────────────────────────────────────────
    def test_public_course_api_carries_currency_and_quotes(self):
        data = self.client_for(None).get("/api/v1/courses/").json()
        items = data["results"] if isinstance(data, dict) else data
        by_slug = {i["slug"]: i for i in items}
        paid, free = by_slug["c-250"], by_slug["c-free"]
        self.assertEqual((paid["currency"], paid["is_free"], paid["base_price_egp"]), ("EGP", False, 250))
        self.assertIn("EGP", paid["price_quotes"])
        self.assertEqual((free["is_free"], free["base_price_egp"], free["price_quotes"]), (True, None, {}))

    def test_catalog_cache_is_invalidated_by_price_change(self):
        public = self.client_for(None)
        def price_of(slug):
            data = public.get("/api/v1/courses/").json()
            items = data["results"] if isinstance(data, dict) else data
            return {i["slug"]: i["price"] for i in items}[slug]
        self.assertEqual(price_of("c-250"), "250.00")
        self.assertEqual(price_of("c-250"), "250.00")                         # now cached
        self.client_for(self.staff_pricing).patch(f"{BASE}/courses/{self.c250.pk}/", {"price": 450}, format="json")
        self.assertEqual(price_of("c-250"), "450.00")                         # not stale
        self.client_for(self.staff_pricing).post(f"{BASE}/bulk/", {"course_ids": [self.c250.pk], "price": 200}, format="json")
        self.assertEqual(price_of("c-250"), "200.00")                         # bulk (QuerySet.update) too

    # ── legacy endpoints now share the same rules ───────────────────────────
    def test_legacy_update_pricing_endpoint_enforces_ladder_and_rbac(self):
        url = f"/api/v1/pricing/courses/{self.c250.pk}/update_pricing/"
        self.assertEqual(self.client_for(self.staff_plain).patch(url, {"price": 300}, format="json").status_code, 403)
        c = self.client_for(self.staff_pricing)
        self.assertEqual(c.patch(url, {"pricing_type": "paid", "price": 225}, format="json").status_code, 400)
        self.assertEqual(c.patch(url, {"pricing_type": "paid", "price": 249.99}, format="json").status_code, 400)
        self.assertEqual(self.reload(self.c250).price, Decimal("250.00"))
        ok = c.patch(url, {"pricing_type": "paid", "price": 350}, format="json")
        self.assertEqual(ok.status_code, 200, ok.content)
        self.assertEqual(self.reload(self.c250).pricing_type, "one_time")
        self.assertEqual(self.reload(self.c250).price, Decimal("350.00"))
        self.assertEqual(ok.json()["formatted_price"], "EGP 350")             # no hardcoded '$'

    def test_legacy_write_endpoints_are_not_open_to_anonymous_or_students(self):
        """
        Regression: these actions are mounted with as_view({'patch': ...}), where
        the @action(permission_classes=...) is NOT applied by DRF. They used to be
        reachable with the viewset's AllowAny. They must require a real admin.
        """
        from api.courses.models import CourseBundle
        bundle = CourseBundle.objects.create(
            title="Official", pricing_type="paid", price=Decimal("500.00"), currency="EGP",
            is_official=True, is_active=True,
        )
        course_url = f"/api/v1/pricing/courses/{self.c250.pk}/update_pricing/"
        bundle_url = f"/api/v1/pricing/bundles/{bundle.pk}/update_pricing/"
        for user in (None, self.student):
            c = self.client_for(user)
            self.assertIn(c.patch(course_url, {"price": 200}, format="json").status_code, (401, 403), user)
            self.assertIn(c.patch(bundle_url, {"price": "1.00"}, format="json").status_code, (401, 403), user)
            self.assertIn(c.post("/api/v1/pricing/bulk-update/", {"item_type": "course", "item_ids": [self.c250.pk], "price": 200},
                                 format="json").status_code, (401, 403), user)
        self.assertEqual(self.reload(self.c250).price, Decimal("250.00"))
        bundle.refresh_from_db()
        self.assertEqual(bundle.price, Decimal("500.00"))
        # T-09a: plain staff no longer edits bundle prices; pricing_edit staff does.
        no = self.client_for(self.staff_plain).patch(bundle_url, {"pricing_type": "paid", "price": "450.00"}, format="json")
        self.assertEqual(no.status_code, 403)
        ok = self.client_for(self.staff_pricing).patch(bundle_url, {"pricing_type": "paid", "price": "450.00"}, format="json")
        self.assertEqual(ok.status_code, 200, ok.content)

    def test_legacy_bulk_update_enforces_ladder(self):
        c = self.client_for(self.superuser)
        bad = c.post("/api/v1/pricing/bulk-update/", {"item_type": "course", "item_ids": [self.c250.pk], "price": 199}, format="json")
        self.assertEqual(bad.status_code, 400)
        usd = c.post("/api/v1/pricing/bulk-update/", {"item_type": "course", "item_ids": [self.c250.pk], "currency": "USD"}, format="json")
        self.assertEqual(usd.status_code, 400)
        ok = c.post("/api/v1/pricing/bulk-update/", {"item_type": "course", "item_ids": [self.c250.pk], "price": 400}, format="json")
        self.assertEqual(ok.status_code, 200, ok.content)
        self.assertEqual(self.reload(self.c250).price, Decimal("400.00"))
        self.assertEqual(self.client_for(self.staff_plain).post(
            "/api/v1/pricing/bulk-update/", {"item_type": "course", "item_ids": [self.c250.pk], "price": 300}, format="json"
        ).status_code, 403)


@patch("api.payments.pricing.enforce_price_points", new=lambda: True)
class CourseModelValidationTest(PricingFixtureMixin, TestCase):
    def setUp(self):
        self.build()

    def test_clean_rejects_invalid_and_accepts_valid(self):
        for price in ("225.00", "199.00", "500.00", "250.50", "0.00"):
            c = Course(pricing_type="one_time", price=Decimal(price), currency="EGP")
            with self.assertRaises(ValidationError, msg=price):
                c.clean()
        for price in ("200.00", "250.00", "300.00", "350.00", "400.00", "450.00"):
            Course(pricing_type="one_time", price=Decimal(price), currency="EGP").clean()
        Course(pricing_type="free", price=Decimal("0.00"), currency="EGP").clean()

    def test_clean_rejects_non_base_currency_and_free_with_price(self):
        with self.assertRaises(ValidationError):
            Course(pricing_type="one_time", price=Decimal("250.00"), currency="USD").clean()
        with self.assertRaises(ValidationError):
            Course(pricing_type="free", price=Decimal("99.00"), currency="EGP").clean()

    def test_field_validator_blocks_fractions(self):
        field = Course._meta.get_field("price")
        with self.assertRaises(ValidationError):
            field.run_validators(Decimal("249.99"))
        field.run_validators(Decimal("250.00"))


@override_settings(CACHES=LOCMEM)
class CheckoutChargesStoredEgpPriceTest(PricingFixtureMixin, TestCase):
    def setUp(self):
        cache.clear()
        self.build()

    def checkout(self, course):
        return self.client_for(self.student).post(
            "/api/v1/payments/checkout/", {"item_type": "course", "item_id": course.pk}, format="json"
        )

    def test_paid_checkout_charges_the_stored_egp_price(self):
        self.client_for(self.staff_pricing).patch(f"{BASE}/courses/{self.c250.pk}/", {"price": 350}, format="json")
        r = self.checkout(self.reload(self.c250))
        self.assertIn(r.status_code, (200, 201, 501), r.content)
        order = Order.objects.get(user=self.student, course=self.c250)
        self.assertEqual((order.amount, order.currency), (Decimal("350.00"), "EGP"))
        self.assertEqual(order.amount_minor, 35000)
        self.assertEqual((order.base_amount_minor, order.base_currency), (35000, "EGP"))

    def test_legacy_usd_row_is_never_charged_in_the_wrong_currency(self):
        legacy = self.course("c-usd", "300.00", currency="USD")
        self.checkout(legacy)
        order = Order.objects.get(user=self.student, course=legacy)
        self.assertEqual(order.currency, "EGP")
        self.assertEqual(order.amount, Decimal("300.00"))

    def test_free_course_still_enrolls_with_zero_amount(self):
        r = self.checkout(self.c_free)
        self.assertEqual(r.status_code, 201, r.content)
        order = Order.objects.get(user=self.student, course=self.c_free)
        self.assertEqual(order.amount, Decimal("0.00"))
        self.assertTrue(CourseEnrollment.objects.filter(user=self.student, course=self.c_free).exists())

    def test_order_snapshot_is_independent_of_later_price_changes(self):
        self.checkout(self.c250)
        order = Order.objects.get(user=self.student, course=self.c250)
        self.client_for(self.staff_pricing).patch(f"{BASE}/courses/{self.c250.pk}/", {"price": 450}, format="json")
        order.refresh_from_db()
        self.assertEqual(order.amount, Decimal("250.00"))
