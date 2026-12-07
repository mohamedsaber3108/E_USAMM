"""P07-S2-T11: promo batch generation, impact preview, kill switch, audit, permission."""
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from api.core.models import AdminAuditLog
from api.courses.models import Course, CourseCategory
from api.payments import promo_batch
from api.payments.models import Order, PromoCode

User = get_user_model()
BATCH = "/api/v1/payments/admin/promo/batch/"
IMPACT = "/api/v1/payments/admin/promo/impact/"
GOOD = {"count": 5, "prefix": "spring", "discount_type": "percent", "discount_value": "10"}


def _paid_order(user, amount, n):
    cat, _ = CourseCategory.objects.get_or_create(name="B", slug="b")
    course = Course.objects.create(
        title=f"B{n}", slug=f"pb-{n}", description="d", category=cat, instructor=user,
        status="published", duration_hours=1, currency="EGP", pricing_type="one_time",
        price=Decimal(amount))
    return Order.objects.create(
        user=user, item_type="course", course=course, amount=Decimal(amount), currency="EGP",
        provider="manual", status="paid", paid_at=timezone.now())


class _Base(TestCase):
    def setUp(self):
        self.root = User.objects.create_superuser(
            email="root@t.com", password="pw12345!", first_name="R", last_name="T")
        self.learner = User.objects.create_user(
            email="l@t.com", password="pw12345!", first_name="L", last_name="T")
        self.client = APIClient()
        self.client.force_authenticate(self.root)


@override_settings(PROMO_BATCH_TOOLS_ENABLED=True)
class BatchOnTest(_Base):
    def test_creates_unique_upper_codes_with_prefix(self):
        res = self.client.post(BATCH, GOOD, format="json")
        self.assertEqual(res.status_code, 201)
        codes = res.json()["codes"]
        self.assertEqual(len(set(codes)), 5)
        self.assertTrue(all(c.startswith("SPRING-") and len(c) == 17 for c in codes))
        self.assertEqual(PromoCode.objects.count(), 5)
        row = PromoCode.objects.get(code=codes[0])
        self.assertEqual((row.max_uses, row.per_user_limit, row.discount_value), (1, 1, Decimal("10.00")))

    def test_writes_one_audit_row_without_the_codes(self):
        self.client.post(BATCH, GOOD, format="json")
        row = AdminAuditLog.objects.get(action="promo_batch_create")
        self.assertEqual(row.changes["count"], 5)
        self.assertNotIn("SPRING-", str(row.changes))

    def test_bad_input_creates_nothing(self):
        for bad in (
            {**GOOD, "count": 0}, {**GOOD, "count": 501}, {**GOOD, "discount_value": "101"},
            {**GOOD, "discount_type": "x"}, {**GOOD, "prefix": "a b"}, {**GOOD, "currency": "USD"},
            {**GOOD, "max_uses": 0}, {**GOOD, "discount_type": "fixed", "discount_value": "0"},
        ):
            self.assertEqual(self.client.post(BATCH, bad, format="json").status_code, 400, bad)
        self.assertEqual(PromoCode.objects.count(), 0)

    def test_non_finite_huge_negative_precise_values_are_400(self):
        cases = [
            {"discount_value": "NaN"}, {"discount_value": "Infinity"}, {"discount_value": "-Infinity"},
            {"discount_value": "sNaN"}, {"discount_value": "1e500"}, {"discount_value": "-5"},
            {"discount_value": "10.123"}, {"discount_value": None}, {"discount_value": [1]},
            {"discount_value": True},
            {"discount_type": "fixed", "discount_value": "1000000"},
            {"min_order_amount": "NaN"}, {"min_order_amount": "Infinity"},
            {"min_order_amount": "-1"}, {"min_order_amount": "1e12"}, {"min_order_amount": "5.001"},
            {"max_uses": 2147483648}, {"per_user_limit": 2147483648}, {"max_uses": True},
            {"count": True}, {"count": "1e999"},
            {"expires_at": "2026-02-30T00:00:00Z"},
            {"starts_at": "2026-01-01T00:00:00Z", "expires_at": "2026-02-01T00:00:00"},
        ]
        for extra in cases:
            res = self.client.post(BATCH, {**GOOD, **extra}, format="json")
            self.assertEqual(res.status_code, 400, extra)
            self.assertIn("detail", res.json())
        self.assertEqual(PromoCode.objects.count(), 0)

    def test_non_string_prefix_is_400(self):
        for bad in (None, 5, ["a"], {"a": 1}, True):
            res = self.client.post(BATCH, {**GOOD, "prefix": bad}, format="json")
            self.assertEqual(res.status_code, 400, bad)
        self.assertEqual(PromoCode.objects.count(), 0)

    def test_impact_bad_numbers_are_400(self):
        for extra in ({"discount_value": "NaN"}, {"discount_value": "Infinity"},
                      {"discount_value": "1e500"}, {"discount_value": "10.123"},
                      {"min_order_amount": "NaN"}, {"min_order_amount": "Infinity"},
                      {"min_order_amount": "1e12"}, {"min_order_amount": "-1"}):
            res = self.client.get(IMPACT, {"discount_type": "percent", "discount_value": "10", **extra})
            self.assertEqual(res.status_code, 400, extra)

    def test_audit_stores_normalised_values(self):
        self.client.post(BATCH, {
            **GOOD, "prefix": " spring ", "discount_value": " 10.500 ", "max_uses": "3",
            "per_user_limit": "2"}, format="json")
        ch = AdminAuditLog.objects.get(action="promo_batch_create").changes
        self.assertEqual(ch["prefix"], "SPRING")
        self.assertEqual(ch["discount_value"], "10.50")
        self.assertEqual((ch["max_uses"], ch["per_user_limit"]), (3, 2))

    def test_many_codes_do_not_collide(self):
        codes = promo_batch.generate_batch(
            count=500, discount_type="fixed", discount_value="25")
        self.assertEqual(len(set(codes)), 500)
        self.assertEqual(PromoCode.objects.count(), 500)

    def test_learner_and_anonymous_are_refused(self):
        self.client.force_authenticate(self.learner)
        self.assertEqual(self.client.post(BATCH, GOOD, format="json").status_code, 403)
        self.assertEqual(self.client.get(IMPACT).status_code, 403)
        self.client.force_authenticate(None)
        self.assertIn(self.client.post(BATCH, GOOD, format="json").status_code, (401, 403))
        self.assertEqual(PromoCode.objects.count(), 0)

    def test_impact_percent_and_fixed_use_minor_units(self):
        _paid_order(self.learner, "100.00", 1)
        _paid_order(self.learner, "50.00", 2)
        res = self.client.get(IMPACT, {"discount_type": "percent", "discount_value": "10"})
        body = res.json()
        self.assertEqual(body["eligible_orders"], 2)
        self.assertEqual(body["revenue"]["amount_minor"], 15000)
        self.assertEqual(body["discount"]["amount_minor"], 1500)
        self.assertEqual(body["revenue_after"]["amount_minor"], 13500)
        self.assertEqual(body["stacking_rule"], "one_code_per_order")
        # A fixed discount never goes above the order: 80 off a 50 order is 50.
        res = self.client.get(IMPACT, {"discount_type": "fixed", "discount_value": "80"})
        self.assertEqual(res.json()["discount"]["amount_minor"], 8000 + 5000)

    def test_impact_respects_min_order_and_window(self):
        _paid_order(self.learner, "100.00", 1)
        _paid_order(self.learner, "50.00", 2)
        res = self.client.get(IMPACT, {
            "discount_type": "percent", "discount_value": "10", "min_order_amount": "60"})
        self.assertEqual(res.json()["eligible_orders"], 1)
        Order.objects.update(paid_at=timezone.now() - timedelta(days=40))
        res = self.client.get(IMPACT, {"discount_type": "percent", "discount_value": "10"})
        self.assertEqual(res.json()["eligible_orders"], 0)

    def test_impact_changes_no_rows(self):
        _paid_order(self.learner, "100.00", 1)
        self.client.get(IMPACT, {"discount_type": "percent", "discount_value": "10"})
        self.assertEqual(PromoCode.objects.count(), 0)
        self.assertEqual(AdminAuditLog.objects.filter(action="promo_batch_create").count(), 0)

    def test_impact_bad_days_is_400(self):
        res = self.client.get(IMPACT, {"discount_type": "percent", "discount_value": "10", "days": "999"})
        self.assertEqual(res.status_code, 400)


@override_settings(PROMO_BATCH_TOOLS_ENABLED=False)
class BatchOffTest(_Base):
    def test_everything_is_404_even_for_a_superuser(self):
        self.assertEqual(self.client.post(BATCH, GOOD, format="json").status_code, 404)
        self.assertEqual(self.client.get(BATCH).status_code, 404)
        self.assertEqual(self.client.get(IMPACT, {"discount_type": "percent", "discount_value": "10"}).status_code, 404)
        self.assertEqual(PromoCode.objects.count(), 0)
