"""P13C T7: publish service."""

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase

from api.core.models import AdminAuditLog
from api.ops import services as approvals

from . import publish
from .models import FeatureDefinition, Package, PackageFeature, PackagePrice


class PublishBase(TestCase):
    def setUp(self):
        User = get_user_model()
        self.owner = User.objects.create_user(email="o@example.com", password="pw-12345-x", is_staff=True, is_superuser=True)
        self.boss = User.objects.create_user(email="b@example.com", password="pw-12345-x", is_staff=True, is_superuser=True)
        self.feature = FeatureDefinition.objects.create(key="seats", name="Seats", value_type="int", default_value=1)
        self.pkg = Package.objects.create(code="pro", name="Pro", status="draft")
        PackageFeature.objects.create(package=self.pkg, feature=self.feature, value=5)
        PackagePrice.objects.create(package=self.pkg, interval="month", amount_minor=10000)

    def approved(self):
        req = publish.request_publish(self.pkg, self.owner, "go live")
        return approvals.decide(req, self.boss, True)


class PublishTests(PublishBase):
    def test_request_makes_pending_pricing_approval_with_hash(self):
        req = publish.request_publish(self.pkg, self.owner, "go live")
        self.assertEqual((req.kind, req.status), ("pricing", "pending"))
        self.assertEqual(req.payload["package_id"], self.pkg.pk)
        self.assertEqual(req.payload["payload_hash"], publish.payload_hash(self.pkg))

    def test_hash_covers_features_and_prices(self):
        base = publish.payload_hash(self.pkg)
        PackagePrice.objects.filter(package=self.pkg).update(amount_minor=10001)
        changed_price = publish.payload_hash(Package.objects.get(pk=self.pkg.pk))
        self.assertNotEqual(base, changed_price)
        PackageFeature.objects.filter(package=self.pkg).update(value=6)
        self.assertNotEqual(changed_price, publish.payload_hash(Package.objects.get(pk=self.pkg.pk)))

    def test_second_open_request_refused(self):
        publish.request_publish(self.pkg, self.owner, "go live")
        with self.assertRaises(ValidationError):
            publish.request_publish(self.pkg, self.owner, "again")

    def test_request_refused_for_non_draft(self):
        Package.objects.filter(pk=self.pkg.pk).update(status="active")
        with self.assertRaises(ValidationError):
            publish.request_publish(Package.objects.get(pk=self.pkg.pk), self.owner, "x")

    def test_pending_cannot_execute(self):
        req = publish.request_publish(self.pkg, self.owner, "go live")
        with self.assertRaises(ValidationError):
            publish.execute_publish(req, self.boss)
        self.assertEqual(Package.objects.get(pk=self.pkg.pk).status, "draft")

    def test_execute_activates_and_audits_with_approval_id(self):
        req = self.approved()
        pkg = publish.execute_publish(req, self.boss)
        self.assertEqual(pkg.status, "active")
        req.refresh_from_db()
        self.assertEqual(req.status, "executed")
        row = AdminAuditLog.objects.get(action="publish")
        self.assertEqual(row.approval_id, str(req.pk))
        self.assertEqual(row.object_id, str(self.pkg.pk))

    def test_second_execute_refused(self):
        req = self.approved()
        publish.execute_publish(req, self.boss)
        with self.assertRaises(ValidationError):
            publish.execute_publish(req, self.boss)
        self.assertEqual(AdminAuditLog.objects.filter(action="publish").count(), 1)

    def test_draft_edited_after_request_fails_hash_check(self):
        req = self.approved()
        PackagePrice.objects.filter(package=self.pkg).update(amount_minor=1)
        with self.assertRaises(ValidationError):
            publish.execute_publish(req, self.boss)
        self.assertEqual(Package.objects.get(pk=self.pkg.pk).status, "draft")
        req.refresh_from_db()
        self.assertEqual(req.status, "approved")

    def test_failure_rolls_back_everything(self):
        req = self.approved()
        PackageFeature.objects.filter(package=self.pkg).update(value=99)
        with self.assertRaises(ValidationError):
            publish.execute_publish(req, self.boss)
        self.assertEqual(AdminAuditLog.objects.filter(action="publish").count(), 0)

    def test_rejected_cannot_execute(self):
        req = publish.request_publish(self.pkg, self.owner, "go live")
        req = approvals.decide(req, self.boss, False)
        with self.assertRaises(ValidationError):
            publish.execute_publish(req, self.boss)

    def test_other_approval_kind_refused(self):
        req = approvals.request("export", {"package_id": self.pkg.pk}, self.owner, "x")
        with self.assertRaises(ValidationError):
            publish.execute_publish(req, self.boss)
