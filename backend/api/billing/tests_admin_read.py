"""P13C T8: admin pricing read API."""

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from rest_framework.test import APIClient

from api.access.models import Grant

from .models import FeatureDefinition, Package, PackageFeature, PackagePrice

BASE = "/api/v1/pricing/admin"


class AdminReadBase(TestCase):
    def setUp(self):
        User = get_user_model()
        self.viewer = User.objects.create_user(email="v@example.com", password="pw-12345-x", is_staff=True)
        Grant.objects.create(user=self.viewer, code="pricing.view")
        self.viewer = User.objects.get(pk=self.viewer.pk)
        self.staff = User.objects.create_user(email="s@example.com", password="pw-12345-x", is_staff=True)
        self.editor = User.objects.create_user(email="e@example.com", password="pw-12345-x", is_staff=True)
        Grant.objects.create(user=self.editor, code="pricing.package.edit")  # edit alone does not read
        self.plain = User.objects.create_user(email="p@example.com", password="pw-12345-x")
        Grant.objects.create(user=self.plain, code="pricing.view")
        self.root = User.objects.create_superuser(email="r@example.com", password="pw-12345-x")
        self.client = APIClient()

    def as_user(self, user):
        self.client.force_authenticate(User_fresh(user))
        return self.client


def User_fresh(user):
    return get_user_model().objects.get(pk=user.pk)


class PermissionMatrixTests(AdminReadBase):
    URLS = [
        f"{BASE}/features/",
        f"{BASE}/packages/",
        f"{BASE}/packages/pro/versions/",
        f"{BASE}/packages/pro/compare/?a=1&b=1",
    ]

    def setUp(self):
        super().setUp()
        Package.objects.create(code="pro", name="Pro")

    def test_anonymous_refused(self):
        for url in self.URLS:
            self.assertIn(self.client.get(url).status_code, (401, 403), url)

    def test_staff_without_grant_gets_403(self):
        for user in (self.staff, self.editor):
            for url in self.URLS:
                self.assertEqual(self.as_user(user).get(url).status_code, 403, url)

    def test_non_staff_with_grant_gets_403(self):
        for url in self.URLS:
            self.assertEqual(self.as_user(self.plain).get(url).status_code, 403, url)

    def test_viewer_and_superuser_get_200(self):
        for user in (self.viewer, self.root):
            for url in self.URLS:
                self.assertEqual(self.as_user(user).get(url).status_code, 200, url)

    def test_writes_are_not_allowed(self):
        # features/ and packages/ accept POST since T9 (see tests_admin_write); these two stay read only.
        for url in self.URLS[2:]:
            self.assertEqual(self.as_user(self.root).post(url, {}).status_code, 405, url)


class ListTests(AdminReadBase):
    def test_features_include_inactive_and_private(self):
        FeatureDefinition.objects.create(key="a", name="A", is_public=True, name_ar="ا")
        FeatureDefinition.objects.create(key="b", name="B", is_active=False)
        data = self.as_user(self.viewer).get(f"{BASE}/features/").json()
        self.assertEqual([f["key"] for f in data], ["a", "b"])
        self.assertEqual(data[0]["name_ar"], "ا")
        self.assertFalse(data[1]["is_active"])
        self.assertEqual(data[1]["where_enforced"], [])

    def test_packages_one_row_per_code(self):
        p1 = Package.objects.create(code="pro", name="Pro", sort_order=2, status="archived")
        p2 = Package.objects.create(code="pro", version=2, name="Pro", sort_order=2, status="active")
        Package.objects.create(code="pro", version=3, name="Pro", sort_order=2)
        Package.objects.create(code="free", name="Free", kind="free", sort_order=1)
        data = self.as_user(self.viewer).get(f"{BASE}/packages/").json()
        self.assertEqual([r["code"] for r in data], ["free", "pro"])
        pro = data[1]
        self.assertEqual((pro["latest_version"], pro["latest_status"], pro["active_version"], pro["versions"]), (3, "draft", 2, 3))
        self.assertIsNone(data[0]["active_version"])
        self.assertTrue(p1.pk and p2.pk)

    def test_unknown_package_versions_404(self):
        self.assertEqual(self.as_user(self.viewer).get(f"{BASE}/packages/nope/versions/").status_code, 404)

    def test_versions_newest_first_with_features_and_prices(self):
        f = FeatureDefinition.objects.create(key="ai.msgs", name="Msgs", value_type="int")
        v1 = Package.objects.create(code="pro", name="Pro")
        PackageFeature.objects.create(package=v1, feature=f, value=10)
        PackagePrice.objects.create(package=v1, interval="monthly", amount_minor=19900, student_amount_minor=9900)
        Package.objects.create(code="pro", version=2, name="Pro")
        data = self.as_user(self.viewer).get(f"{BASE}/packages/pro/versions/").json()
        self.assertEqual([v["version"] for v in data], [2, 1])
        self.assertEqual(data[1]["features"], [{"key": "ai.msgs", "value": 10}])
        self.assertEqual(data[1]["prices"][0]["amount_minor"], 19900)
        self.assertEqual(data[1]["prices"][0]["student_amount_minor"], 9900)
        self.assertEqual(data[0]["features"], [])

    def test_versions_query_count_does_not_grow_with_rows(self):
        client = self.as_user(self.viewer)
        url = f"{BASE}/packages/pro/versions/"
        feats = [FeatureDefinition.objects.create(key=f"k{i}", name=f"K{i}") for i in range(6)]
        v1 = Package.objects.create(code="pro", name="Pro")
        PackageFeature.objects.create(package=v1, feature=feats[0], value=True)
        client.get(url)  # warm up
        with CaptureQueriesContext(connection) as small:
            client.get(url)
        at = timezone.now()
        for n in range(2, 5):
            v = Package.objects.create(code="pro", version=n, name="Pro")
            for f in feats:
                PackageFeature.objects.create(package=v, feature=f, value=True)
            PackagePrice.objects.create(package=v, interval="monthly", amount_minor=100, valid_from=at)
            PackagePrice.objects.create(package=v, interval="annual", amount_minor=1000, valid_from=at)
        with CaptureQueriesContext(connection) as large:
            client.get(url)
        self.assertEqual(len(small), len(large))
        self.assertLessEqual(len(large), 6)


class CompareTests(AdminReadBase):
    def setUp(self):
        super().setUp()
        self.fa = FeatureDefinition.objects.create(key="a", name="A", value_type="int")
        self.fb = FeatureDefinition.objects.create(key="b", name="B")
        self.fc = FeatureDefinition.objects.create(key="c", name="C")
        self.at = timezone.now()
        self.v1 = Package.objects.create(code="pro", name="Pro")
        PackageFeature.objects.create(package=self.v1, feature=self.fa, value=5)
        PackageFeature.objects.create(package=self.v1, feature=self.fb, value=True)
        PackagePrice.objects.create(package=self.v1, interval="monthly", amount_minor=19900, valid_from=self.at)
        PackagePrice.objects.create(package=self.v1, interval="annual", amount_minor=199000, valid_from=self.at)
        self.v2 = Package.objects.create(code="pro", version=2, name="Pro")
        PackageFeature.objects.create(package=self.v2, feature=self.fa, value=9)
        PackageFeature.objects.create(package=self.v2, feature=self.fc, value=True)
        PackagePrice.objects.create(package=self.v2, interval="monthly", amount_minor=24900, valid_from=self.at)
        PackagePrice.objects.create(
            package=self.v2, interval="monthly", amount_minor=29900, valid_from=self.at + timedelta(days=30)
        )

    def get(self, query):
        return self.as_user(self.viewer).get(f"{BASE}/packages/pro/compare/{query}")

    def test_diff_lists_added_removed_changed(self):
        res = self.get("?a=1&b=2")
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual((body["a"], body["b"]), (1, 2))
        self.assertEqual(body["features"]["added"], [{"key": "c", "value": True}])
        self.assertEqual(body["features"]["removed"], [{"key": "b", "value": True}])
        self.assertEqual(body["features"]["changed"], [{"key": "a", "from": 5, "to": 9}])
        self.assertEqual([p["amount_minor"] for p in body["prices"]["added"]], [29900])
        self.assertEqual([p["interval"] for p in body["prices"]["removed"]], ["annual"])
        changed = body["prices"]["changed"]
        self.assertEqual(len(changed), 1)
        self.assertEqual((changed[0]["from"]["amount_minor"], changed[0]["to"]["amount_minor"]), (19900, 24900))

    def test_same_version_has_no_diff(self):
        body = self.get("?a=1&b=1").json()
        for part in ("features", "prices"):
            self.assertEqual(body[part], {"added": [], "removed": [], "changed": []})

    def test_reverse_swaps_added_and_removed(self):
        body = self.get("?a=2&b=1").json()
        self.assertEqual(body["features"]["added"], [{"key": "b", "value": True}])
        self.assertEqual(body["features"]["removed"], [{"key": "c", "value": True}])

    def test_bad_params_400(self):
        for query in ("", "?a=1", "?a=x&b=1", "?a=1&b=0", "?a=1&b=-2"):
            self.assertEqual(self.get(query).status_code, 400, query)

    def test_missing_version_or_package_404(self):
        self.assertEqual(self.get("?a=1&b=9").status_code, 404)
        res = self.as_user(self.viewer).get(f"{BASE}/packages/nope/compare/?a=1&b=2")
        self.assertEqual(res.status_code, 404)

    def test_compare_query_count_is_fixed(self):
        client = self.as_user(self.viewer)
        url = f"{BASE}/packages/pro/compare/?a=1&b=2"
        client.get(url)
        with CaptureQueriesContext(connection) as ctx:
            client.get(url)
        self.assertLessEqual(len(ctx), 6)
