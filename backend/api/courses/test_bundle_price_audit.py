"""P13C T4: the two bundle price writes leave an AdminAuditLog row with before and after."""

from decimal import Decimal

from django.core.cache import cache
from django.test import TestCase, override_settings

from api.core.models import AdminAuditLog
from api.courses.models import CourseBundle

from .test_pricing_admin import LOCMEM, PricingFixtureMixin

BULK = "/api/v1/pricing/bulk-update/"


@override_settings(CACHES=LOCMEM)
class BundlePriceAuditTest(PricingFixtureMixin, TestCase):
    def setUp(self):
        cache.clear()
        self.build()
        self.b1 = CourseBundle.objects.create(
            title="B1", pricing_type="paid", price=Decimal("500.00"), currency="EGP", is_official=True, is_active=True
        )
        self.b2 = CourseBundle.objects.create(
            title="B2", pricing_type="paid", price=Decimal("600.00"), currency="EGP", is_official=True, is_active=True
        )

    def rows(self, bundle):
        return AdminAuditLog.objects.filter(model_name="CourseBundle", object_id=str(bundle.pk))

    def patch_url(self, bundle):
        return f"/api/v1/pricing/bundles/{bundle.pk}/update_pricing/"

    def test_update_pricing_writes_before_and_after(self):
        res = self.client_for(self.staff_pricing).patch(self.patch_url(self.b1), {"price": "450.00"}, format="json")
        self.assertEqual(res.status_code, 200, res.content)
        row = self.rows(self.b1).get()
        self.assertEqual(row.user, self.staff_pricing)
        self.assertEqual(row.changes["before"]["price"], "500.00")
        self.assertEqual(row.changes["after"]["price"], "450.00")
        self.assertEqual(res.json()["price"], "450.00")  # response body unchanged

    def test_update_pricing_without_change_writes_no_row(self):
        res = self.client_for(self.staff_pricing).patch(self.patch_url(self.b1), {"price": "500.00"}, format="json")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(self.rows(self.b1).count(), 0)

    def test_refused_write_leaves_no_row(self):
        res = self.client_for(self.staff_plain).patch(self.patch_url(self.b1), {"price": "1.00"}, format="json")
        self.assertEqual(res.status_code, 403)
        self.assertEqual(self.rows(self.b1).count(), 0)

    def test_bulk_writes_one_row_per_changed_bundle(self):
        self.b2.price = Decimal("450.00")
        self.b2.save()
        res = self.client_for(self.superuser).post(
            BULK, {"item_type": "bundle", "item_ids": [self.b1.pk, self.b2.pk], "price": "450.00"}, format="json"
        )
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(res.json(), {"success": True, "updated_count": 2, "item_type": "bundle"})
        row = self.rows(self.b1).get()
        self.assertEqual(row.changes["before"]["price"], "500.00")
        self.assertEqual(row.changes["after"]["price"], "450.00")
        self.assertEqual(self.rows(self.b2).count(), 0)  # already 450, no change
