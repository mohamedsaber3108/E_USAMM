"""P13C T9: admin draft write API."""

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from api.access.models import Grant
from api.core.models import AdminAuditLog

from .models import FeatureDefinition, Package, PackageFeature, PackagePrice

BASE = "/api/v1/pricing/admin"


class WriteBase(TestCase):
    def setUp(self):
        User = get_user_model()
        self.editor = self.make_user("ed@example.com", "pricing.package.edit")
        self.viewer = self.make_user("vw@example.com", "pricing.view")
        self.staff = User.objects.create_user(email="st@example.com", password="pw-12345-x", is_staff=True)
        self.plain = User.objects.create_user(email="pl@example.com", password="pw-12345-x")
        Grant.objects.create(user=self.plain, code="pricing.package.edit")
        self.client = APIClient()

    def make_user(self, email, code):
        User = get_user_model()
        u = User.objects.create_user(email=email, password="pw-12345-x", is_staff=True)
        Grant.objects.create(user=u, code=code)
        return User.objects.get(pk=u.pk)

    def login(self, user):
        self.client.force_authenticate(get_user_model().objects.get(pk=user.pk))
        return self.client

    def audit(self, model_name):
        return list(AdminAuditLog.objects.filter(model_name=model_name).order_by("id"))


class PermissionTests(WriteBase):
    def test_only_package_edit_may_write(self):
        Package.objects.create(code="pro", name="Pro")
        FeatureDefinition.objects.create(key="a", name="A")
        calls = [
            ("post", f"{BASE}/features/", {"key": "n", "name": "N"}),
            ("patch", f"{BASE}/features/a/", {"name": "X"}),
            ("post", f"{BASE}/packages/", {"code": "x", "name": "X"}),
            ("post", f"{BASE}/packages/pro/clone/", {}),
            ("put", f"{BASE}/packages/pro/versions/1/features/", {"values": {"a": True}}),
            ("put", f"{BASE}/packages/pro/versions/1/prices/", {"prices": []}),
        ]
        for user in (self.viewer, self.staff, self.plain):
            for method, url, body in calls:
                res = getattr(self.login(user), method)(url, body, format="json")
                self.assertEqual(res.status_code, 403, (user.email, method, url))
        self.client.force_authenticate(None)
        for method, url, body in calls:
            self.assertIn(getattr(self.client, method)(url, body, format="json").status_code, (401, 403))
        self.assertEqual(AdminAuditLog.objects.count(), 0)

    def test_editor_alone_cannot_read(self):
        self.assertEqual(self.login(self.editor).get(f"{BASE}/features/").status_code, 403)


class FeatureWriteTests(WriteBase):
    def test_create_feature_and_audit(self):
        res = self.login(self.editor).post(
            f"{BASE}/features/",
            {"key": "ai.msgs", "name": "Msgs", "name_ar": "رسائل", "value_type": "int", "default_value": 5, "is_public": True},
            format="json",
        )
        self.assertEqual(res.status_code, 201, res.content)
        f = FeatureDefinition.objects.get(key="ai.msgs")
        self.assertEqual((f.name_ar, f.default_value, f.is_public, f.where_enforced), ("رسائل", 5, True, []))
        rows = self.audit("FeatureDefinition")
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0].action, rows[0].user_id, rows[0].changes["before"]), ("create", self.editor.pk, None))
        self.assertEqual(rows[0].changes["after"]["key"], "ai.msgs")

    def test_create_validation(self):
        FeatureDefinition.objects.create(key="dup", name="D")
        c = self.login(self.editor)
        for body in (
            {"key": "dup", "name": "D"},
            {"key": "Bad Key", "name": "B"},
            {"key": "ok", "name": "B", "value_type": "int", "default_value": True},
            {"key": "ok", "name": "B", "value_type": "enum", "default_value": ""},
            {"key": "ok", "name": "B", "value_type": "nope"},
        ):
            self.assertEqual(c.post(f"{BASE}/features/", body, format="json").status_code, 400, body)
        self.assertEqual(self.audit("FeatureDefinition"), [])

    def test_edit_feature_before_and_after(self):
        FeatureDefinition.objects.create(key="a", name="A")
        res = self.login(self.editor).patch(f"{BASE}/features/a/", {"name": "New", "is_public": True}, format="json")
        self.assertEqual(res.status_code, 200, res.content)
        row = self.audit("FeatureDefinition")[0]
        self.assertEqual((row.changes["before"]["name"], row.changes["after"]["name"]), ("A", "New"))
        self.assertEqual((row.changes["before"]["is_public"], row.changes["after"]["is_public"]), (False, True))

    def test_key_rename_allowed_while_unused_refused_after_use(self):
        FeatureDefinition.objects.create(key="a", name="A")
        c = self.login(self.editor)
        self.assertEqual(c.patch(f"{BASE}/features/a/", {"key": "b"}, format="json").status_code, 200)
        PackageFeature.objects.create(
            package=Package.objects.create(code="p", name="P"), feature=FeatureDefinition.objects.get(key="b"), value=True
        )
        res = c.patch(f"{BASE}/features/b/", {"key": "c"}, format="json")
        self.assertEqual(res.status_code, 400)
        self.assertTrue(FeatureDefinition.objects.filter(key="b").exists())
        self.assertEqual(len(self.audit("FeatureDefinition")), 1)  # only the first rename

    def test_value_type_cannot_change_once_used(self):
        f = FeatureDefinition.objects.create(key="a", name="A")
        PackageFeature.objects.create(package=Package.objects.create(code="p", name="P"), feature=f, value=True)
        res = self.login(self.editor).patch(f"{BASE}/features/a/", {"value_type": "int"}, format="json")
        self.assertEqual(res.status_code, 400)

    def test_unknown_feature_404(self):
        self.assertEqual(self.login(self.editor).patch(f"{BASE}/features/zz/", {"name": "x"}, format="json").status_code, 404)


class PackageWriteTests(WriteBase):
    def test_create_package_is_draft_v1(self):
        res = self.login(self.editor).post(
            f"{BASE}/packages/", {"code": "pro", "name": "Pro", "name_ar": "برو", "kind": "plan", "badge": "Best"}, format="json"
        )
        self.assertEqual(res.status_code, 201, res.content)
        p = Package.objects.get(code="pro")
        self.assertEqual((p.version, p.status, p.name_ar, p.badge), (1, "draft", "برو", "Best"))
        self.assertEqual(len(self.audit("Package")), 1)

    def test_create_duplicate_code_and_bad_input_400(self):
        Package.objects.create(code="pro", name="Pro")
        c = self.login(self.editor)
        for body in ({"code": "pro", "name": "X"}, {"code": "bad code", "name": "X"}, {"code": "n", "name": "X", "kind": "zzz"}, {"code": "n"}):
            self.assertEqual(c.post(f"{BASE}/packages/", body, format="json").status_code, 400, body)
        self.assertEqual(Package.objects.count(), 1)

    def test_clone_copies_features_and_prices_and_leaves_source(self):
        f = FeatureDefinition.objects.create(key="a", name="A", value_type="int")
        v1 = Package.objects.create(code="pro", name="Pro", status="active", badge="Best")
        Package.objects.filter(pk=v1.pk).update(status="draft")
        PackageFeature.objects.create(package=v1, feature=f, value=3)
        PackagePrice.objects.create(package=v1, interval="monthly", amount_minor=19900, student_amount_minor=9900)
        Package.objects.filter(pk=v1.pk).update(status="active")
        res = self.login(self.editor).post(f"{BASE}/packages/pro/clone/", {}, format="json")
        self.assertEqual(res.status_code, 201, res.content)
        body = res.json()
        self.assertEqual((body["version"], body["status"], body["badge"]), (2, "draft", "Best"))
        self.assertEqual(body["features"], [{"key": "a", "value": 3}])
        self.assertEqual((body["prices"][0]["amount_minor"], body["prices"][0]["student_amount_minor"]), (19900, 9900))
        self.assertEqual(Package.objects.get(pk=v1.pk).status, "active")
        self.assertEqual(PackagePrice.objects.filter(package=v1).count(), 1)
        row = self.audit("Package")[0]
        self.assertEqual(row.changes["before"], {"cloned_from": 1})
        self.assertEqual(row.changes["after"]["version"], 2)

    def test_clone_from_chosen_version_and_errors(self):
        Package.objects.create(code="pro", name="One")
        Package.objects.create(code="pro", version=2, name="Two")
        c = self.login(self.editor)
        res = c.post(f"{BASE}/packages/pro/clone/", {"from_version": 1}, format="json")
        self.assertEqual((res.status_code, res.json()["version"], res.json()["name"]), (201, 3, "One"))
        self.assertEqual(c.post(f"{BASE}/packages/pro/clone/", {"from_version": 9}, format="json").status_code, 404)
        self.assertEqual(c.post(f"{BASE}/packages/pro/clone/", {"from_version": "x"}, format="json").status_code, 400)
        self.assertEqual(c.post(f"{BASE}/packages/nope/clone/", {}, format="json").status_code, 404)


class MatrixTests(WriteBase):
    def setUp(self):
        super().setUp()
        self.fb = FeatureDefinition.objects.create(key="b", name="B", value_type="bool")
        self.fi = FeatureDefinition.objects.create(key="i", name="I", value_type="int")
        self.fe = FeatureDefinition.objects.create(key="e", name="E", value_type="enum")
        self.pkg = Package.objects.create(code="pro", name="Pro")
        self.url = f"{BASE}/packages/pro/versions/1/features/"

    def put(self, values):
        return self.login(self.editor).put(self.url, {"values": values}, format="json")

    def test_sets_values_by_type(self):
        res = self.put({"b": True, "i": 10, "e": "fast"})
        self.assertEqual(res.status_code, 200, res.content)
        got = {f["key"]: f["value"] for f in res.json()["features"]}
        self.assertEqual(got, {"b": True, "i": 10, "e": "fast"})

    def test_unlimited_minus_one_allowed(self):
        self.assertEqual(self.put({"i": -1}).status_code, 200)

    def test_bad_values_400_and_nothing_saved(self):
        for values in ({"b": "yes"}, {"b": 1}, {"i": True}, {"i": 1.5}, {"i": -2}, {"e": ""}, {"e": 5}, {"zz": True}):
            self.assertEqual(self.put(values).status_code, 400, values)
        res = self.put({"b": True, "i": "x"})
        self.assertEqual(res.status_code, 400)
        self.assertIn("i", res.json())
        self.assertEqual(PackageFeature.objects.count(), 0)
        self.assertEqual(self.audit("PackageFeature"), [])

    def test_bad_body_400(self):
        c = self.login(self.editor)
        for body in ({}, {"values": {}}, {"values": [1]}):
            self.assertEqual(c.put(self.url, body, format="json").status_code, 400, body)

    def test_update_remove_and_audit_before_after(self):
        self.put({"i": 10, "b": True})
        res = self.put({"i": 20, "b": None})
        self.assertEqual(res.status_code, 200)
        self.assertEqual({f["key"]: f["value"] for f in res.json()["features"]}, {"i": 20})
        row = self.audit("PackageFeature")[1]
        self.assertEqual(row.changes["before"], {"i": 10, "b": True})
        self.assertEqual(row.changes["after"], {"i": 20, "b": None})

    def test_active_and_archived_answer_409_with_hint(self):
        for status in ("active", "archived"):
            Package.objects.filter(pk=self.pkg.pk).update(status=status)
            res = self.put({"b": True})
            self.assertEqual(res.status_code, 409, status)
            self.assertIn("clone", res.json()["hint"])
        self.assertEqual(PackageFeature.objects.count(), 0)
        self.assertEqual(self.audit("PackageFeature"), [])

    def test_unknown_version_404(self):
        res = self.login(self.editor).put(f"{BASE}/packages/pro/versions/7/features/", {"values": {"b": True}}, format="json")
        self.assertEqual(res.status_code, 404)


class PriceTests(WriteBase):
    def setUp(self):
        super().setUp()
        self.pkg = Package.objects.create(code="pro", name="Pro")
        self.url = f"{BASE}/packages/pro/versions/1/prices/"

    def put(self, prices):
        return self.login(self.editor).put(self.url, {"prices": prices}, format="json")

    def test_sets_prices_in_minor_units_and_replaces(self):
        res = self.put([
            {"interval": "monthly", "amount_minor": 19900, "student_amount_minor": 9900},
            {"interval": "annual", "amount_minor": 199000},
        ])
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(sorted(p["interval"] for p in res.json()["prices"]), ["annual", "monthly"])
        res = self.put([{"interval": "monthly", "amount_minor": 21900}])
        self.assertEqual([(p["interval"], p["amount_minor"]) for p in res.json()["prices"]], [("monthly", 21900)])
        self.assertEqual(PackagePrice.objects.filter(package=self.pkg).count(), 1)
        row = self.audit("PackagePrice")[1]
        self.assertEqual(len(row.changes["before"]), 2)
        self.assertEqual(row.changes["after"][0]["amount_minor"], 21900)

    def test_scheduled_price_keeps_valid_from(self):
        when = (timezone.now() + timedelta(days=30)).replace(microsecond=0)
        res = self.put([{"interval": "monthly", "amount_minor": 100, "valid_from": when.isoformat()}])
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(PackagePrice.objects.get(package=self.pkg).valid_from, when)

    def test_bad_prices_400_and_old_prices_kept(self):
        self.put([{"interval": "monthly", "amount_minor": 500}])
        stamp = "2030-01-01T00:00:00Z"
        for prices in (
            [{"interval": "monthly", "amount_minor": 0}],  # zero on a paid package
            [{"interval": "monthly", "amount_minor": -5}],
            [{"interval": "monthly", "amount_minor": 12.5}],
            [{"interval": "monthly", "amount_minor": 100, "student_amount_minor": 200}],
            [{"interval": "weekly", "amount_minor": 100}],
            [{"interval": "monthly"}],
            [{"interval": "monthly", "amount_minor": 1, "valid_from": stamp}, {"interval": "monthly", "amount_minor": 2, "valid_from": stamp}],
        ):
            self.assertEqual(self.put(prices).status_code, 400, prices)
        self.assertEqual(list(PackagePrice.objects.filter(package=self.pkg).values_list("amount_minor", flat=True)), [500])
        self.assertEqual(len(self.audit("PackagePrice")), 1)

    def test_not_a_list_400(self):
        res = self.login(self.editor).put(self.url, {"prices": "x"}, format="json")
        self.assertEqual(res.status_code, 400)

    def test_free_package_may_have_zero(self):
        Package.objects.create(code="free", name="Free", kind="free")
        res = self.login(self.editor).put(
            f"{BASE}/packages/free/versions/1/prices/", {"prices": [{"interval": "monthly", "amount_minor": 0}]}, format="json"
        )
        self.assertEqual(res.status_code, 200, res.content)

    def test_active_version_409_and_untouched(self):
        self.put([{"interval": "monthly", "amount_minor": 500}])
        Package.objects.filter(pk=self.pkg.pk).update(status="active")
        res = self.put([{"interval": "monthly", "amount_minor": 1}])
        self.assertEqual(res.status_code, 409)
        self.assertIn("clone", res.json()["hint"])
        self.assertEqual(PackagePrice.objects.get(package=self.pkg).amount_minor, 500)
