"""P13C T3: public packages list and price resolver. Test amounts are fixtures only."""

from datetime import timedelta

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from api.admin_ai.models import FeatureFlag

from .models import FeatureDefinition, Package, PackageFeature, PackagePrice
from .pricing_read import current_price

URL = "/api/v1/pricing/packages/"


def make_active(code="pro", version=1, **kw):
    pkg = Package.objects.create(code=code, version=version, name=kw.pop("name", "Pro"), **kw)
    return pkg


def activate(pkg):
    Package.objects.filter(pk=pkg.pk).update(status="active")
    pkg.refresh_from_db()


def switch(on):
    FeatureFlag.objects.update_or_create(
        key="pricing.packages_public", defaults={"enabled": on, "rollout_pct": 100}
    )


class CurrentPriceTests(TestCase):
    def setUp(self):
        self.now = timezone.now()
        self.pkg = make_active()
        PackagePrice.objects.create(package=self.pkg, interval="monthly", amount_minor=1000, valid_from=self.now - timedelta(days=10))
        PackagePrice.objects.create(package=self.pkg, interval="monthly", amount_minor=1200, valid_from=self.now - timedelta(days=1))
        PackagePrice.objects.create(package=self.pkg, interval="monthly", amount_minor=1500, valid_from=self.now + timedelta(days=5))
        activate(self.pkg)

    def test_latest_valid_row_wins(self):
        self.assertEqual(current_price("pro", "monthly", self.now).amount_minor, 1200)

    def test_future_row_is_ignored_until_its_date(self):
        later = self.now + timedelta(days=5)
        self.assertEqual(current_price("pro", "monthly", later).amount_minor, 1500)

    def test_boundary_equal_to_now_counts(self):
        edge = self.now + timedelta(days=5)
        self.assertEqual(current_price("pro", "monthly", edge).amount_minor, 1500)
        self.assertEqual(current_price("pro", "monthly", edge - timedelta(microseconds=1)).amount_minor, 1200)

    def test_no_row_in_force_gives_none(self):
        self.assertIsNone(current_price("pro", "monthly", self.now - timedelta(days=30)))
        self.assertIsNone(current_price("pro", "annual", self.now))

    def test_draft_and_archived_give_none(self):
        draft = make_active(code="d")
        PackagePrice.objects.create(package=draft, interval="monthly", amount_minor=500)
        self.assertIsNone(current_price("d", "monthly"))
        Package.objects.filter(pk=draft.pk).update(status="archived")
        self.assertIsNone(current_price("d", "monthly"))


class PublicPackagesApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.pub = FeatureDefinition.objects.create(key="a.public", name="Public", name_ar="عام", is_public=True)
        self.priv = FeatureDefinition.objects.create(key="b.private", name="Private", is_public=False)
        self.off = FeatureDefinition.objects.create(key="c.inactive", name="Off", is_public=True, is_active=False)
        self.pkg = make_active(name_ar="احترافي", sort_order=2)
        for f in (self.pub, self.priv, self.off):
            PackageFeature.objects.create(package=self.pkg, feature=f, value=True)
        PackagePrice.objects.create(package=self.pkg, interval="monthly", amount_minor=1000, student_amount_minor=500)
        PackagePrice.objects.create(
            package=self.pkg, interval="annual", amount_minor=9000, valid_from=timezone.now() + timedelta(days=3)
        )
        activate(self.pkg)
        draft = make_active(code="draft1", name="Draft")
        PackagePrice.objects.create(package=draft, interval="monthly", amount_minor=700)

    def test_switch_off_by_default_returns_empty(self):
        res = self.client.get(URL)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), [])

    def test_switch_explicitly_off_returns_empty(self):
        switch(False)
        self.assertEqual(self.client.get(URL).json(), [])

    def test_kill_switch_row_returns_empty(self):
        switch(True)
        FeatureFlag.objects.filter(key="pricing.packages_public").update(kill_switch=True)
        self.assertEqual(self.client.get(URL).json(), [])

    def test_switch_on_shows_active_only_public_features_and_current_prices(self):
        switch(True)
        data = self.client.get(URL).json()
        self.assertEqual([p["code"] for p in data], ["pro"])
        pkg = data[0]
        self.assertEqual([f["key"] for f in pkg["features"]], ["a.public"])
        self.assertEqual(pkg["name_ar"], "احترافي")
        self.assertEqual(list(pkg["prices"]), ["monthly"])  # annual starts in the future
        self.assertEqual(pkg["prices"]["monthly"]["amount_minor"], 1000)
        self.assertEqual(pkg["prices"]["monthly"]["student_amount_minor"], 500)

    def test_no_private_fields(self):
        switch(True)
        pkg = self.client.get(URL).json()[0]
        self.assertNotIn("legacy_plan", pkg)
        self.assertNotIn("where_enforced", pkg["features"][0])
        self.assertNotIn("default_value", pkg["features"][0])

    def test_writes_are_refused(self):
        self.assertEqual(self.client.post(URL, {}, format="json").status_code, 405)
