"""Admin API for one user's package grants and per-feature overrides (pricing.override.grant)."""

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from api.access.models import Grant
from api.core.models import AdminAuditLog

from .models import EntitlementOverride, FeatureDefinition, Package, PackageFeature, UserPackage

BASE = "/api/v1/pricing/admin/users"
PW = "pw-12345-x"


class UserAccessBase(TestCase):
    def setUp(self):
        User = get_user_model()
        self.admin = User.objects.create_user(email="ad@t.com", password=PW, is_staff=True)
        Grant.objects.create(user=self.admin, code="pricing.override.grant")
        self.admin = User.objects.get(pk=self.admin.pk)
        self.staff = User.objects.create_user(email="st@t.com", password=PW, is_staff=True)
        self.plain = User.objects.create_user(email="pl@t.com", password=PW)
        Grant.objects.create(user=self.plain, code="pricing.override.grant")
        self.root = User.objects.create_user(email="rt@t.com", password=PW, is_staff=True, is_superuser=True)
        self.target = User.objects.create_user(email="tg@t.com", password=PW)
        self.pro = Package.objects.create(code="pro", name="Pro", status="draft", version=2)
        self.old = Package.objects.create(code="pro", name="Pro", status="archived", version=1)
        self.draft = Package.objects.create(code="soon", name="Soon", status="draft", version=1)
        self.seats = FeatureDefinition.objects.create(key="ai.seats", name="Seats", value_type="int", default_value=1)
        self.beta = FeatureDefinition.objects.create(key="beta.on", name="Beta", value_type="bool", default_value=False)
        PackageFeature.objects.create(package=self.pro, feature=self.seats, value=5)
        self.pro.status = "active"
        self.pro.save()
        self.client = APIClient()

    def login(self, user):
        self.client.force_authenticate(get_user_model().objects.get(pk=user.pk))
        return self.client

    def url(self, tail=""):
        return f"{BASE}/{self.target.pk}/{tail}"

    def audit(self, model):
        return list(AdminAuditLog.objects.filter(model_name=model).order_by("id"))


class PermissionTests(UserAccessBase):
    def calls(self):
        grant = UserPackage.objects.create(user=self.target, package=self.pro, source_id="x")
        over = EntitlementOverride.objects.create(user=self.target, feature=self.beta, value=True)
        return [
            ("get", self.url("entitlements/"), None),
            ("post", self.url("packages/"), {"package_code": "pro", "reason": "r"}),
            ("post", self.url(f"packages/{grant.pk}/cancel/"), {"reason": "r"}),
            ("post", self.url("overrides/"), {"feature_key": "beta.on", "value": True, "reason": "r"}),
            ("delete", self.url(f"overrides/{over.pk}/"), {"reason": "r"}),
        ]

    def test_staff_without_grant_and_non_staff_with_grant_are_refused_everywhere(self):
        calls = self.calls()
        for user in (self.staff, self.plain):
            for method, url, body in calls:
                res = getattr(self.login(user), method)(url, body, format="json")
                self.assertEqual(res.status_code, 403, (user.email, method, url))
        self.client.force_authenticate(None)
        for method, url, body in calls:
            self.assertIn(getattr(self.client, method)(url, body, format="json").status_code, (401, 403))
        self.assertEqual(AdminAuditLog.objects.filter(model_name__in=["UserPackage", "EntitlementOverride"]).count(), 0)
        self.assertEqual(UserPackage.objects.count(), 1)

    def test_grant_holder_and_superuser_may_read(self):
        for user in (self.admin, self.root):
            self.assertEqual(self.login(user).get(self.url("entitlements/")).status_code, 200)

    def test_unknown_user_is_404(self):
        res = self.login(self.admin).get(f"{BASE}/999999/entitlements/")
        self.assertEqual(res.status_code, 404)


class ReadTests(UserAccessBase):
    def test_shows_grants_overrides_and_resolved_values(self):
        UserPackage.objects.create(user=self.target, package=self.pro, source_id="a")
        EntitlementOverride.objects.create(user=self.target, feature=self.beta, value=True, reason="trial")
        body = self.login(self.admin).get(self.url("entitlements/")).json()
        feats = {f["key"]: f for f in body["features"]}
        self.assertEqual(feats["ai.seats"]["value"], 5)
        self.assertFalse(feats["ai.seats"]["overridden"])
        self.assertEqual(feats["beta.on"]["value"], True)
        self.assertTrue(feats["beta.on"]["overridden"])
        self.assertEqual(body["grants"][0]["package"], "pro")
        self.assertTrue(body["grants"][0]["current"])
        self.assertEqual(body["overrides"][0]["reason"], "trial")
        self.assertEqual([p["code"] for p in body["available_packages"]], ["pro"])

    def test_unlimited_is_sent_as_minus_one(self):
        EntitlementOverride.objects.create(user=self.target, feature=self.seats, value=-1)
        feats = {f["key"]: f for f in self.login(self.admin).get(self.url("entitlements/")).json()["features"]}
        self.assertEqual(feats["ai.seats"]["value"], -1)


class AssignTests(UserAccessBase):
    def test_assign_uses_newest_active_version_and_writes_audit(self):
        start = timezone.now() - timedelta(days=1)
        end = timezone.now() + timedelta(days=30)
        res = self.login(self.admin).post(
            self.url("packages/"),
            {"package_code": "pro", "starts_at": start.isoformat(), "ends_at": end.isoformat(), "reason": "Support case 12"},
            format="json",
        )
        self.assertEqual(res.status_code, 201, res.content)
        grant = UserPackage.objects.get(pk=res.json()["id"])
        self.assertEqual((grant.package_id, grant.package_version, grant.source), (self.pro.pk, 2, "manual"))
        self.assertEqual(grant.user_id, self.target.pk)
        entry = self.audit("UserPackage")[0]
        self.assertEqual((entry.user_id, entry.action, entry.reason), (self.admin.pk, "create", "Support case 12"))
        self.assertEqual(entry.changes["after"]["package"], "pro")
        feats = {f["key"]: f for f in self.client.get(self.url("entitlements/")).json()["features"]}
        self.assertEqual(feats["ai.seats"]["value"], 5)

    def test_same_package_can_be_assigned_twice(self):
        for _ in range(2):
            res = self.login(self.admin).post(self.url("packages/"), {"package_code": "pro", "reason": "r"}, format="json")
            self.assertEqual(res.status_code, 201)
        self.assertEqual(UserPackage.objects.filter(user=self.target).count(), 2)

    def test_bad_input_changes_nothing(self):
        c = self.login(self.admin)
        now = timezone.now()
        bad = [
            {"package_code": "pro"},  # no reason
            {"package_code": "pro", "reason": "  "},
            {"package_code": "pro", "reason": "x" * 256},
            {"package_code": "soon", "reason": "r"},  # draft only
            {"package_code": "nope", "reason": "r"},
            {"package_code": "pro", "reason": "r", "starts_at": now.isoformat(), "ends_at": (now - timedelta(days=1)).isoformat()},
            {"package_code": "pro", "reason": "r", "ends_at": "not a date"},
        ]
        for body in bad:
            self.assertEqual(c.post(self.url("packages/"), body, format="json").status_code, 400, body)
        self.assertFalse(UserPackage.objects.exists())
        self.assertFalse(self.audit("UserPackage"))

    def test_cancel_ends_the_grant_keeps_the_row_and_audits(self):
        c = self.login(self.admin)
        gid = c.post(self.url("packages/"), {"package_code": "pro", "reason": "r"}, format="json").json()["id"]
        self.assertEqual(c.post(self.url(f"packages/{gid}/cancel/"), {}, format="json").status_code, 400)
        res = c.post(self.url(f"packages/{gid}/cancel/"), {"reason": "Mistake"}, format="json")
        self.assertEqual(res.status_code, 200)
        grant = UserPackage.objects.get(pk=gid)
        self.assertEqual(grant.status, "cancelled")
        self.assertIsNotNone(grant.ends_at)
        last = self.audit("UserPackage")[-1]
        self.assertEqual((last.action, last.reason), ("update", "Mistake"))
        self.assertEqual(last.changes["before"]["status"], "active")
        self.assertEqual(c.post(self.url(f"packages/{gid}/cancel/"), {"reason": "again"}, format="json").status_code, 409)

    def test_cannot_cancel_another_users_grant(self):
        other = get_user_model().objects.create_user(email="o@t.com", password=PW)
        grant = UserPackage.objects.create(user=other, package=self.pro, source_id="z")
        res = self.login(self.admin).post(self.url(f"packages/{grant.pk}/cancel/"), {"reason": "r"}, format="json")
        self.assertEqual(res.status_code, 404)
        grant.refresh_from_db()
        self.assertEqual(grant.status, "active")


class OverrideTests(UserAccessBase):
    def add(self, **body):
        body.setdefault("reason", "Beta tester")
        if "ends_at" not in body:
            body["ends_at"] = (timezone.now() + timedelta(days=7)).isoformat()
        return self.login(self.admin).post(self.url("overrides/"), body, format="json")

    def test_add_override_wins_over_package_and_audits(self):
        UserPackage.objects.create(user=self.target, package=self.pro, source_id="a")
        res = self.add(feature_key="ai.seats", value=50)
        self.assertEqual(res.status_code, 201, res.content)
        row = EntitlementOverride.objects.get(pk=res.json()["id"])
        self.assertEqual((row.user_id, row.value, row.reason), (self.target.pk, 50, "Beta tester"))
        entry = self.audit("EntitlementOverride")[0]
        self.assertEqual((entry.user_id, entry.action, entry.reason), (self.admin.pk, "create", "Beta tester"))
        feats = {f["key"]: f for f in self.client.get(self.url("entitlements/")).json()["features"]}
        self.assertEqual(feats["ai.seats"]["value"], 50)
        self.assertTrue(feats["ai.seats"]["overridden"])

    def test_values_are_checked_against_the_feature_type(self):
        for body in (
            {"feature_key": "ai.seats", "value": "many"},
            {"feature_key": "ai.seats", "value": -2},
            {"feature_key": "ai.seats", "value": True},
            {"feature_key": "beta.on", "value": 1},
            {"feature_key": "missing.key", "value": True},
            {"feature_key": "beta.on", "value": True, "reason": ""},
            {"feature_key": "beta.on", "value": True, "starts_at": "2026-02-01T00:00:00Z", "ends_at": "2026-01-01T00:00:00Z"},
        ):
            self.assertEqual(self.add(**body).status_code, 400, body)
        self.assertFalse(EntitlementOverride.objects.exists())
        self.assertFalse(self.audit("EntitlementOverride"))

    def test_expiry_is_required_in_future_and_capped(self):
        now = timezone.now()
        for ends in (None, (now - timedelta(days=1)).isoformat(), (now + timedelta(days=91)).isoformat()):
            body = {"feature_key": "beta.on", "value": True, "reason": "r"}
            if ends is not None:
                body["ends_at"] = ends
            res = self.login(self.admin).post(self.url("overrides/"), body, format="json")
            self.assertEqual(res.status_code, 400, ends)
            self.assertIn("ends_at", res.json())
        self.assertFalse(EntitlementOverride.objects.exists())
        edge = (now + timedelta(days=89)).isoformat()
        self.assertEqual(self.add(feature_key="beta.on", value=True, ends_at=edge).status_code, 201)

    def test_unlimited_value_is_allowed(self):
        self.assertEqual(self.add(feature_key="ai.seats", value=-1).status_code, 201)

    def test_remove_override_needs_reason_and_audits_what_it_held(self):
        oid = self.add(feature_key="beta.on", value=True).json()["id"]
        c = self.client
        self.assertEqual(c.delete(self.url(f"overrides/{oid}/"), {}, format="json").status_code, 400)
        self.assertTrue(EntitlementOverride.objects.filter(pk=oid).exists())
        self.assertEqual(c.delete(self.url(f"overrides/{oid}/"), {"reason": "Trial over"}, format="json").status_code, 204)
        self.assertFalse(EntitlementOverride.objects.filter(pk=oid).exists())
        last = self.audit("EntitlementOverride")[-1]
        self.assertEqual((last.action, last.reason), ("delete", "Trial over"))
        self.assertEqual(last.changes["before"]["feature"], "beta.on")
        self.assertIsNone(last.changes["after"])

    def test_remove_unknown_or_other_users_override_is_404(self):
        other = get_user_model().objects.create_user(email="o@t.com", password=PW)
        row = EntitlementOverride.objects.create(user=other, feature=self.beta, value=True)
        c = self.login(self.admin)
        self.assertEqual(c.delete(self.url(f"overrides/{row.pk}/"), {"reason": "r"}, format="json").status_code, 404)
        self.assertEqual(c.delete(self.url("overrides/999999/"), {"reason": "r"}, format="json").status_code, 404)
        self.assertTrue(EntitlementOverride.objects.filter(pk=row.pk).exists())

    def test_failed_audit_rolls_the_write_back(self):
        from unittest import mock

        with mock.patch("api.billing.views_admin.audit.record", side_effect=RuntimeError("audit down")):
            c = self.login(self.admin)
            c.raise_request_exception = False
            res = self.add(feature_key="beta.on", value=True)
        self.assertEqual(res.status_code, 500)
        self.assertFalse(EntitlementOverride.objects.exists())
