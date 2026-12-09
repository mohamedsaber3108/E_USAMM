"""
P24-A4 (promo field switch + per-item override) and P24-A5 (price change history).
"""
from decimal import Decimal

from django.core.cache import cache
from django.test import TestCase, override_settings

from api.core.models import AdminAuditLog
from api.courses.test_pricing_admin import LOCMEM, BASE, PricingFixtureMixin
from api.payments.models import PriceChange, PricingSettings, PromoFieldOverride
from api.payments.pricing import promo_field_visible_for


@override_settings(CACHES=LOCMEM)
class PromoFieldSwitchTest(PricingFixtureMixin, TestCase):
    def setUp(self):
        cache.clear()
        self.build()

    def providers(self, user=None, **params):
        r = self.client_for(user or self.student).get("/api/v1/payments/providers/", params)
        self.assertEqual(r.status_code, 200)
        return r.json()

    def put_settings(self, user, body):
        return self.client_for(user).put(f"{BASE}/settings/", body, format="json")

    def test_default_is_visible_today_behaviour(self):
        self.assertTrue(PricingSettings.load().promo_field_visible)
        self.assertTrue(self.providers()["promo_field_visible"])

    def test_global_off_hides_for_every_item(self):
        r = self.put_settings(self.staff_pricing, {"promo_field_visible": False})
        self.assertEqual(r.status_code, 200)
        self.assertFalse(r.json()["promo_field_visible"])
        self.assertFalse(self.providers()["promo_field_visible"])
        self.assertFalse(self.providers(item_type="course", item_id=self.c250.pk)["promo_field_visible"])

    def test_override_shows_one_product_while_hidden_globally(self):
        self.put_settings(self.staff_pricing, {"promo_field_visible": False})
        r = self.client_for(self.staff_pricing).put(
            f"{BASE}/promo-field/", {"item_type": "course", "item_id": self.c250.pk, "visible": True}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(self.providers(item_type="course", item_id=self.c250.pk)["promo_field_visible"])
        self.assertFalse(self.providers(item_type="course", item_id=self.c_low.pk)["promo_field_visible"])
        self.assertFalse(self.providers()["promo_field_visible"])
        # null removes the override
        self.client_for(self.staff_pricing).put(
            f"{BASE}/promo-field/", {"item_type": "course", "item_id": self.c250.pk, "visible": None}, format="json")
        self.assertFalse(promo_field_visible_for("course", self.c250.pk))
        self.assertFalse(PromoFieldOverride.objects.exists())

    def test_override_can_hide_one_product_while_shown_globally(self):
        PromoFieldOverride.objects.create(item_type="course", item_id=self.c250.pk, visible=False)
        self.assertFalse(self.providers(item_type="course", item_id=self.c250.pk)["promo_field_visible"])
        self.assertTrue(self.providers(item_type="course", item_id=self.c_low.pk)["promo_field_visible"])

    def test_bad_item_query_falls_back_to_global(self):
        self.assertTrue(self.providers(item_type="nope", item_id="x")["promo_field_visible"])

    def test_writes_need_pricing_edit_and_validate(self):
        for user in (self.student, self.staff_plain, self.staff_currency):
            self.assertEqual(self.put_settings(user, {"promo_field_visible": False}).status_code, 403)
            r = self.client_for(user).put(
                f"{BASE}/promo-field/", {"item_type": "course", "item_id": 1, "visible": True}, format="json")
            self.assertEqual(r.status_code, 403)
        self.assertTrue(PricingSettings.load().promo_field_visible)
        c = self.client_for(self.staff_pricing)
        self.assertEqual(self.put_settings(self.staff_pricing, {"promo_field_visible": "no"}).status_code, 400)
        self.assertEqual(c.put(f"{BASE}/promo-field/", {"item_type": "x", "item_id": 1, "visible": True},
                               format="json").status_code, 400)
        self.assertEqual(c.put(f"{BASE}/promo-field/", {"item_type": "course", "item_id": "a", "visible": True},
                               format="json").status_code, 400)
        self.assertEqual(c.put(f"{BASE}/promo-field/", {"item_type": "course", "item_id": 1, "visible": "yes"},
                               format="json").status_code, 400)

    def test_switch_changes_are_audited_and_surcharge_still_works(self):
        self.put_settings(self.staff_pricing, {"promo_field_visible": False, "enforce_price_points": True})
        self.assertEqual(AdminAuditLog.objects.filter(model_name="PricingSettings").count(), 2)
        r = self.put_settings(self.staff_pricing, {"usd_surcharge": "2.00"})
        self.assertEqual(r.json()["usd_surcharge"], "2.00")
        self.assertTrue(r.json()["enforce_price_points"])
        self.assertEqual(self.put_settings(self.staff_pricing, {}).status_code, 400)


@override_settings(CACHES=LOCMEM)
class PriceChangeHistoryTest(PricingFixtureMixin, TestCase):
    def setUp(self):
        cache.clear()
        self.build()

    def test_admin_price_change_writes_history_with_actor_and_reason(self):
        r = self.client_for(self.staff_pricing).patch(
            f"{BASE}/courses/{self.c250.pk}/", {"price": 275, "reason": "spring offer"}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        row = PriceChange.objects.get()
        self.assertEqual((row.item_type, row.item_id), ("course", self.c250.pk))
        self.assertEqual((row.old_price, row.new_price), (Decimal("250.00"), Decimal("275.00")))
        self.assertEqual(row.actor, self.staff_pricing)
        self.assertEqual(row.reason, "spring offer")

    def test_unchanged_price_writes_nothing_and_bulk_writes_one_per_course(self):
        c = self.client_for(self.staff_pricing)
        c.patch(f"{BASE}/courses/{self.c250.pk}/", {"price": 250}, format="json")
        self.assertEqual(PriceChange.objects.count(), 0)
        c.post(f"{BASE}/bulk/", {"course_ids": [self.c250.pk, self.c_low.pk], "price": 300}, format="json")
        self.assertEqual(PriceChange.objects.count(), 2)

    def test_failed_batch_leaves_no_history(self):
        r = self.client_for(self.staff_pricing).post(
            f"{BASE}/bulk/", {"course_ids": [self.c250.pk, 999999], "price": 300}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(PriceChange.objects.count(), 0)

    def test_history_list_is_staff_only_filterable_and_read_only(self):
        self.client_for(self.staff_pricing).patch(f"{BASE}/courses/{self.c250.pk}/", {"price": 300}, format="json")
        url = f"{BASE}/price-changes/"
        self.assertEqual(self.client_for(self.student).get(url).status_code, 403)
        res = self.client_for(self.staff_plain).get(url, {"item_type": "course", "item_id": self.c250.pk}).json()
        self.assertEqual(len(res["results"]), 1)
        self.assertEqual(res["results"][0]["new_price"], "300.00")
        self.assertEqual(res["results"][0]["actor"], self.staff_pricing.email)
        self.assertEqual(self.client_for(self.staff_plain).get(url, {"item_type": "bundle"}).json()["results"], [])
        self.assertEqual(self.client_for(self.superuser).post(url, {}, format="json").status_code, 405)

    def test_existing_order_amount_is_not_repriced(self):
        from api.payments.models import Order
        before = list(Order.objects.values_list("pk", "amount"))
        self.client_for(self.staff_pricing).patch(f"{BASE}/courses/{self.c250.pk}/", {"price": 300}, format="json")
        self.assertEqual(list(Order.objects.values_list("pk", "amount")), before)
