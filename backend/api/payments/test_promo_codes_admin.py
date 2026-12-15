"""P24-A4-T2/T3 (RQ-009): single-code admin API, scope, first purchase, soft delete."""
from datetime import timedelta
from decimal import Decimal

from django.utils import timezone
from api.bundles.models import BundlePromotion
from api.courses.models import Course, CourseCategory
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from api.core.models import AdminAuditLog
from api.payments import promo
from api.payments.models import Order, PromoCode, PromoRedemption

User = get_user_model()
BASE = "/api/v1/payments/admin/promo/codes/"


@override_settings(PROMO_BATCH_TOOLS_ENABLED=True, PROMO_ENGINE_V2=True)
class PromoCodeAdminTests(TestCase):
    def setUp(self):
        cache.clear()
        self.admin = User.objects.create_superuser(email="a@t.com", password="pw12345!")
        self.user = User.objects.create_user(email="u@t.com", password="pw12345!")
        self.api = APIClient()
        self.api.force_authenticate(self.admin)

    def _make(self, code="SAVE10", **kw):
        body = {"code": code, "discount_type": "percent", "discount_value": "10", **kw}
        return self.api.post(BASE, body, format="json")

    def test_flag_off_is_404(self):
        with override_settings(PROMO_BATCH_TOOLS_ENABLED=False):
            self.assertEqual(self.api.get(BASE).status_code, 404)
            self.assertEqual(self._make().status_code, 404)

    def test_anonymous_and_non_staff_refused(self):
        self.assertIn(APIClient().get(BASE).status_code, (401, 403))
        c = APIClient()
        c.force_authenticate(self.user)
        self.assertEqual(c.get(BASE).status_code, 403)

    def test_create_audits_and_uppercases(self):
        r = self._make("save10")
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(r.data["code"], "SAVE10")
        self.assertTrue(AdminAuditLog.objects.filter(action="promo_code_create").exists())
        self.assertEqual(self._make("Save10").status_code, 400)  # case-insensitive duplicate

    def test_create_rejects_bad_values(self):
        for bad in ({"discount_value": "0"}, {"discount_value": "101"}, {"discount_value": "abc"},
                    {"discount_value": "-5"}, {"discount_type": "fixed", "discount_value": "0"},
                    {"max_uses": 0}, {"per_user_limit": True}, {"scope_item_type": "course"},
                    {"scope_item_type": "x", "scope_item_ids": [1]}, {"scope_item_ids": [1]},
                    {"starts_at": "2030-01-02T00:00:00Z", "expires_at": "2030-01-01T00:00:00Z"}):
            r = self.api.post(BASE, {"code": "BAD", "discount_type": "percent", "discount_value": "10", **bad},
                              format="json")
            self.assertEqual(r.status_code, 400, bad)
        self.assertFalse(PromoCode.objects.filter(code="BAD").exists())

    def test_hidden_listing_and_soft_delete_and_restore(self):
        pid = self._make("HID", hidden=True).data["id"]
        self.assertEqual(self.api.get(BASE).data["results"], [])
        self.assertEqual(len(self.api.get(BASE + "?include_hidden=1").data["results"]), 1)
        self.assertEqual(self.api.delete(f"{BASE}{pid}/").status_code, 200)
        p = PromoCode.objects.get(pk=pid)
        self.assertIsNotNone(p.deleted_at)
        self.assertFalse(p.is_valid())
        self.assertEqual(self.api.get(BASE + "?include_hidden=1").data["results"], [])
        self.assertEqual(self.api.post(f"{BASE}{pid}/enable/").status_code, 400)
        self.assertEqual(self.api.patch(f"{BASE}{pid}/", {"hidden": False}, format="json").status_code, 400)
        self.api.post(f"{BASE}{pid}/restore/")
        p.refresh_from_db()
        self.assertIsNone(p.deleted_at)
        self.assertFalse(p.is_active)  # restore leaves it disabled
        for a in ("delete", "restore"):
            self.assertTrue(AdminAuditLog.objects.filter(action=f"promo_code_{a}").exists())

    def test_disable_enable_audited_and_blocks_quote(self):
        pid = self._make("OFF1").data["id"]
        self.api.post(f"{BASE}{pid}/disable/")
        with self.assertRaises(promo.PromoRefused):
            promo.quote(self.user, "off1", Decimal("300"), "EGP")
        self.api.post(f"{BASE}{pid}/enable/")
        self.assertEqual(promo.quote(self.user, "off1", Decimal("300"), "EGP").price, Decimal("270"))
        self.assertTrue(AdminAuditLog.objects.filter(action="promo_code_disable").exists())
        self.assertTrue(AdminAuditLog.objects.filter(action="promo_code_enable").exists())

    def test_duplicate_copies_settings_not_uses(self):
        pid = self._make("ORIG", max_uses=5).data["id"]
        PromoCode.objects.filter(pk=pid).update(uses_count=3)
        r = self.api.post(f"{BASE}{pid}/duplicate/", {"code": "orig-2"}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual((r.data["code"], r.data["uses_count"], r.data["max_uses"]), ("ORIG-2", 0, 5))
        self.assertFalse(r.data["is_active"])
        self.assertEqual(self.api.post(f"{BASE}{pid}/duplicate/", {"code": "ORIG"}, format="json").status_code, 400)

    def test_edit_rules_after_use(self):
        pid = self._make("USED", max_uses=5).data["id"]
        PromoCode.objects.filter(pk=pid).update(uses_count=2)
        self.assertEqual(self.api.patch(f"{BASE}{pid}/", {"discount_value": "50"}, format="json").status_code, 400)
        self.assertEqual(self.api.patch(f"{BASE}{pid}/", {"max_uses": 1}, format="json").status_code, 400)
        self.assertEqual(self.api.patch(f"{BASE}{pid}/", {"max_uses": 9}, format="json").status_code, 200)
        self.assertTrue(AdminAuditLog.objects.filter(action="promo_code_update").exists())

    def test_edit_before_use_changes_discount(self):
        pid = self._make("EDIT").data["id"]
        r = self.api.patch(f"{BASE}{pid}/", {"discount_value": "25.50"}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.data["discount_value"], "25.50")

    def test_scope_and_min_amount_in_quote(self):
        self._make("SCOPED", scope_item_type="course", scope_item_ids=[7], min_order_amount="100")
        ok = promo.quote(self.user, "scoped", Decimal("300"), "EGP", "course", 7)
        self.assertEqual(ok.price, Decimal("270"))
        for args in (("course", 8), ("bundle", 7), (None, None)):
            with self.assertRaises(promo.PromoRefused):
                promo.quote(self.user, "scoped", Decimal("300"), "EGP", *args)
        with self.assertRaises(promo.PromoRefused):
            promo.quote(self.user, "scoped", Decimal("99"), "EGP", "course", 7)

    def test_first_purchase_only(self):
        self._make("FIRST", first_purchase_only=True)
        promo.quote(self.user, "first", Decimal("300"), "EGP")
        Order.objects.create(user=self.user, item_type="course", amount=Decimal("300"),
                             currency="EGP", provider="manual", status="paid")
        with self.assertRaises(promo.PromoRefused):
            promo.quote(self.user, "first", Decimal("300"), "EGP")
        other = User.objects.create_user(email="o@t.com", password="pw12345!")
        self.assertEqual(promo.quote(other, "first", Decimal("300"), "EGP").price, Decimal("270"))

    def test_first_purchase_rechecked_at_redeem(self):
        p = PromoCode.objects.create(code="F2", discount_type="percent", discount_value=Decimal("10"),
                                     first_purchase_only=True)
        a = Order.objects.create(user=self.user, item_type="course", amount=Decimal("270"), currency="EGP",
                                 provider="manual", status="pending", metadata={"promo_code_id": p.pk})
        Order.objects.create(user=self.user, item_type="course", amount=Decimal("300"), currency="EGP",
                             provider="manual", status="paid")
        with self.assertRaises(promo.PromoRefused):
            promo.redeem(a)
        p.refresh_from_db()
        self.assertEqual(p.uses_count, 0)
        self.assertFalse(PromoRedemption.objects.filter(order=a).exists())

    # ── fix r1 ──────────────────────────────────────────────────────────────
    def _course(self, slug):
        inst = User.objects.create_user(email=f"i-{slug}@t.com", password="pw12345!")
        cat = CourseCategory.objects.create(name=f"C{slug}", slug=f"c{slug}")
        return Course.objects.create(
            title=slug, slug=slug, description="d", category=cat, instructor=inst, status="published",
            duration_hours=1, currency="EGP", pricing_type="one_time", price=Decimal("300.00"))

    def test_redeem_rechecks_scope_on_the_orders_own_item(self):
        a, b = self._course("ca"), self._course("cb")
        p = PromoCode.objects.create(code="ONLYA", discount_type="percent", discount_value=Decimal("10"),
                                     scope_item_type="course", scope_item_ids=[a.pk])
        def order(course):
            return Order.objects.create(
                user=self.user, item_type="course", course=course, amount=Decimal("270"), currency="EGP",
                provider="manual", status="pending", metadata={"promo_code_id": p.pk, "promo_discount": "30"})
        with self.assertRaises(promo.PromoRefused) as ctx:
            promo.redeem(order(b))
        self.assertEqual(ctx.exception.reason, "not_for_item")
        p.refresh_from_db()
        self.assertEqual(p.uses_count, 0)
        promo.redeem(order(a))
        p.refresh_from_db()
        self.assertEqual(p.uses_count, 1)

    def test_refunded_order_does_not_reopen_first_purchase(self):
        self._make("FIRST2", first_purchase_only=True)
        for st in ("refunded", "partially_refunded", "disputed"):
            o = Order.objects.create(user=self.user, item_type="course", amount=Decimal("300"),
                                     currency="EGP", provider="manual", status=st)
            with self.assertRaises(promo.PromoRefused):
                promo.quote(self.user, "first2", Decimal("300"), "EGP")
            o.delete()
        promo.quote(self.user, "first2", Decimal("300"), "EGP")  # no money-taking order: allowed

    def test_mark_paid_refuses_first_purchase_after_a_non_promo_paid_order(self):
        c = self._course("cf")
        p = PromoCode.objects.create(code="FIRST3", discount_type="percent", discount_value=Decimal("10"),
                                     first_purchase_only=True)
        pending = Order.objects.create(
            user=self.user, item_type="course", course=c, amount=Decimal("270"), currency="EGP",
            provider="manual", status="pending", metadata={"promo_code_id": p.pk, "promo_discount": "30"})
        Order.objects.create(user=self.user, item_type="course", amount=Decimal("300"), currency="EGP",
                             provider="manual", status="paid")  # a non-promo order got there first
        with self.assertRaises(promo.PromoRefused):
            pending.mark_paid(provider_reference="x")
        pending.refresh_from_db()
        self.assertEqual(pending.status, "failed")
        p.refresh_from_db()
        self.assertEqual(p.uses_count, 0)

    def test_buyer_reasons_are_separate_and_leak_nothing_else(self):
        now = timezone.now()
        PromoCode.objects.create(code="OLD", discount_type="percent", discount_value=Decimal("10"),
                                 expires_at=now - timedelta(days=1))
        PromoCode.objects.create(code="GONE", discount_type="percent", discount_value=Decimal("10"),
                                 max_uses=1, uses_count=1)
        PromoCode.objects.create(code="ITEMX", discount_type="percent", discount_value=Decimal("10"),
                                 scope_item_type="course", scope_item_ids=[999])
        PromoCode.objects.create(code="OFF", discount_type="percent", discount_value=Decimal("10"),
                                 is_active=False)
        PromoCode.objects.create(code="LATER", discount_type="percent", discount_value=Decimal("10"),
                                 starts_at=now + timedelta(days=1))
        got = {}
        for code in ("OLD", "GONE", "ITEMX", "OFF", "LATER", "NOPE"):
            with self.assertRaises(promo.PromoRefused) as ctx:
                promo.quote(self.user, code, Decimal("300"), "EGP", "course", 1)
            got[code] = (ctx.exception.reason, str(ctx.exception))
        self.assertEqual(got["OLD"][0], "expired")
        self.assertEqual(got["GONE"][0], "used_up")
        self.assertEqual(got["ITEMX"][0], "not_for_item")
        self.assertEqual(len({got[c][1] for c in ("OLD", "GONE", "ITEMX")}), 3)
        for c in ("OFF", "LATER", "NOPE"):  # nothing told about these
            self.assertEqual(got[c], ("invalid", promo.GENERIC_MESSAGE))

    def test_preview_api_returns_the_reason_code(self):
        c = self._course("cp")
        PromoCode.objects.create(code="OLD2", discount_type="percent", discount_value=Decimal("10"),
                                 expires_at=timezone.now() - timedelta(days=1))
        api = APIClient()
        api.force_authenticate(self.user)
        r = api.post("/api/v1/payments/promo/preview/",
                     {"item_type": "course", "item_id": c.pk, "promo_code": "old2"}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.json()["code"], "promo_expired")

    def test_legacy_code_text_is_refused_any_case(self):
        now = timezone.now()
        BundlePromotion.objects.create(
            name="Old", promotion_type="percentage", discount_value=Decimal("10"),
            start_date=now - timedelta(days=1), end_date=now + timedelta(days=1), max_uses=1, code="OLDTEN")
        self.assertEqual(self._make("oldten").status_code, 400)
        self.assertFalse(PromoCode.objects.filter(code="OLDTEN").exists())
        pid = self._make("SRC").data["id"]
        self.assertEqual(self.api.post(f"{BASE}{pid}/duplicate/", {"code": "OldTen"}, format="json").status_code, 400)

    def test_duplicate_starts_inactive_and_takes_new_settings(self):
        pid = self._make("DUPSRC").data["id"]
        r = self.api.post(f"{BASE}{pid}/duplicate/",
                          {"code": "DUP2", "discount_value": "20", "expires_at": "2031-01-01T00:00:00Z"},
                          format="json")
        self.assertEqual(r.status_code, 201, r.content)
        self.assertFalse(r.data["is_active"])
        self.assertEqual(r.data["discount_value"], "20.00")
        self.assertTrue(r.data["expires_at"].startswith("2031-01-01"))

    def test_deleted_code_cannot_redeem(self):
        p = PromoCode.objects.create(code="DEL", discount_type="percent", discount_value=Decimal("10"))
        o = Order.objects.create(user=self.user, item_type="course", amount=Decimal("270"), currency="EGP",
                                 provider="manual", status="pending", metadata={"promo_code_id": p.pk})
        self.api.delete(f"{BASE}{p.pk}/")
        with self.assertRaises(promo.PromoRefused):
            promo.redeem(o)
