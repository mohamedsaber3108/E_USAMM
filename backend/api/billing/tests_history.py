"""P13C T13: pricing history read and restore as a new draft."""

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from api.access.models import Grant
from api.core import audit
from api.core.models import AdminAuditLog

from .models import FeatureDefinition, Package, PackageFeature, PackagePrice

BASE = "/api/v1/pricing/admin"


class HistoryBase(TestCase):
    def make_user(self, email, code=None, staff=True):
        User = get_user_model()
        u = User.objects.create_user(email=email, password="pw-12345-x", is_staff=staff)
        if code:
            Grant.objects.create(user=u, code=code)
        return User.objects.get(pk=u.pk)

    def setUp(self):
        self.viewer = self.make_user("vw@example.com", "pricing.view")
        self.editor = self.make_user("ed@example.com", "pricing.package.edit")
        self.staff = self.make_user("st@example.com")
        self.client = APIClient()

    def login(self, user):
        self.client.force_authenticate(get_user_model().objects.get(pk=user.pk))
        return self.client


class HistoryReadTests(HistoryBase):
    def setUp(self):
        super().setUp()
        for i in range(3):
            audit.record(self.editor, "update", "Package", object_id=f"p{i}", object_repr=f"p{i}",
                         changes={"before": {"n": i}, "after": {"n": i + 1}})
        audit.record(self.editor, "update", "SomethingElse", object_id="x")
        audit.record(self.viewer, "update", "PackagePrice", object_id="p0")

    def test_lists_pricing_models_only_newest_first(self):
        data = self.login(self.viewer).get(f"{BASE}/history/").json()
        self.assertEqual(data["count"], 4)
        self.assertNotIn("SomethingElse", [r["model_name"] for r in data["results"]])
        self.assertEqual(data["results"][0]["model_name"], "PackagePrice")

    def test_rows_carry_before_and_after(self):
        data = self.login(self.viewer).get(f"{BASE}/history/?model=Package&object=p1").json()
        self.assertEqual(data["count"], 1)
        self.assertEqual(data["results"][0]["changes"]["after"], {"n": 2})
        self.assertEqual(data["results"][0]["user_id"], self.editor.pk)

    def test_filters_by_user_and_date(self):
        res = self.login(self.viewer).get(f"{BASE}/history/?user={self.viewer.pk}").json()
        self.assertEqual(res["count"], 1)
        self.assertEqual(self.client.get(f"{BASE}/history/?date_from=2999-01-01").json()["count"], 0)
        self.assertEqual(self.client.get(f"{BASE}/history/?date_to=1999-01-01").json()["count"], 0)
        self.assertEqual(self.client.get(f"{BASE}/history/?date_from=2000-01-01").json()["count"], 4)

    def test_bad_filters_answer_400(self):
        c = self.login(self.viewer)
        for q in ("model=Nope", "user=abc", "date_from=yesterday", "page=0"):
            self.assertEqual(c.get(f"{BASE}/history/?{q}").status_code, 400, q)

    def test_page_size_is_capped(self):
        data = self.login(self.viewer).get(f"{BASE}/history/?page_size=100000&page=1").json()
        self.assertEqual(data["page_size"], 100)
        data = self.client.get(f"{BASE}/history/?page_size=2&page=2").json()
        self.assertEqual((len(data["results"]), data["count"]), (2, 4))

    def test_needs_pricing_view(self):
        for user in (self.staff,):
            self.assertEqual(self.login(user).get(f"{BASE}/history/").status_code, 403)
        self.client.force_authenticate(None)
        self.assertIn(self.client.get(f"{BASE}/history/").status_code, (401, 403))


class RestoreTests(HistoryBase):
    def setUp(self):
        super().setUp()
        self.feature = FeatureDefinition.objects.create(key="a", name="A")
        self.v1 = Package.objects.create(code="pro", name="Pro")
        PackageFeature.objects.create(package=self.v1, feature=self.feature, value=True)
        PackagePrice.objects.create(package=self.v1, interval="monthly", amount_minor=1000)
        Package.objects.filter(pk=self.v1.pk).update(status="archived")
        self.v2 = Package.objects.create(code="pro", version=2, name="Pro", status="active")
        self.url = f"{BASE}/packages/pro/versions/1/restore/"

    def test_restore_makes_next_version_as_draft_and_leaves_old_one(self):
        res = self.login(self.editor).post(self.url, {}, format="json")
        self.assertEqual(res.status_code, 201, res.content)
        body = res.json()
        self.assertEqual((body["version"], body["status"]), (3, "draft"))
        self.assertEqual(len(body["features"]), 1)
        self.assertEqual(len(body["prices"]), 1)
        self.v1.refresh_from_db()
        self.assertEqual((self.v1.status, self.v1.prices.count()), ("archived", 1))
        row = AdminAuditLog.objects.get(action="restore")
        self.assertEqual(row.changes["after"]["restored_from"], 1)

    def test_unknown_version_404(self):
        self.assertEqual(self.login(self.editor).post(f"{BASE}/packages/pro/versions/9/restore/").status_code, 404)

    def test_needs_package_edit(self):
        for user in (self.viewer, self.staff):
            self.assertEqual(self.login(user).post(self.url).status_code, 403)
        self.client.force_authenticate(None)
        self.assertIn(self.client.post(self.url).status_code, (401, 403))
        self.assertEqual(Package.objects.filter(code="pro").count(), 2)
        self.assertEqual(AdminAuditLog.objects.filter(action="restore").count(), 0)
