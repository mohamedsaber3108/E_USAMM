"""P24-A4-T2/T3 (RQ-009): single-code admin API, scope, first purchase, soft delete."""
from decimal import Decimal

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

    def test_deleted_code_cannot_redeem(self):
        p = PromoCode.objects.create(code="DEL", discount_type="percent", discount_value=Decimal("10"))
        o = Order.objects.create(user=self.user, item_type="course", amount=Decimal("270"), currency="EGP",
                                 provider="manual", status="pending", metadata={"promo_code_id": p.pk})
        self.api.delete(f"{BASE}{p.pk}/")
        with self.assertRaises(promo.PromoRefused):
            promo.redeem(o)
