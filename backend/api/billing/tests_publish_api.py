"""P13C T10: publish and decide endpoints."""

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from api.access.models import Grant
from api.core.models import AdminAuditLog
from api.ops.models import ApprovalRequest

from .models import FeatureDefinition, Package, PackageFeature, PackagePrice

BASE = "/api/v1/pricing/admin"


class PublishApiTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.publisher = User.objects.create_user(email="pub@example.com", password="pw-12345-x", is_staff=True)
        Grant.objects.create(user=self.publisher, code="pricing.package.publish")
        self.publisher = User.objects.get(pk=self.publisher.pk)
        self.editor = User.objects.create_user(email="ed@example.com", password="pw-12345-x", is_staff=True)
        Grant.objects.create(user=self.editor, code="pricing.package.edit")
        self.editor = User.objects.get(pk=self.editor.pk)
        self.su = User.objects.create_user(email="su@example.com", password="pw-12345-x", is_staff=True, is_superuser=True)
        self.su2 = User.objects.create_user(email="su2@example.com", password="pw-12345-x", is_staff=True, is_superuser=True)
        self.staff = User.objects.create_user(email="st@example.com", password="pw-12345-x", is_staff=True)
        self.feature = FeatureDefinition.objects.create(key="seats", name="Seats", value_type="int", default_value=1)
        self.pkg = Package.objects.create(code="pro", name="Pro", status="draft")
        PackageFeature.objects.create(package=self.pkg, feature=self.feature, value=5)
        PackagePrice.objects.create(package=self.pkg, interval="month", amount_minor=10000)
        self.client = APIClient()
        self.url = f"{BASE}/packages/pro/versions/1/publish/"

    def as_user(self, user):
        self.client.force_authenticate(user)
        return self.client

    def request_publish(self, user=None):
        res = self.as_user(user or self.su).post(self.url, {"reason": "go live"}, format="json")
        self.assertEqual(res.status_code, 202, res.content)
        return res.data["approval_id"]

    def decide(self, user, pk, approve=True):
        return self.as_user(user).post(f"{BASE}/approvals/{pk}/decide/", {"approve": approve}, format="json")

    def test_publish_returns_202_with_approval_id(self):
        res = self.as_user(self.publisher).post(self.url, {"reason": "go live"}, format="json")
        self.assertEqual(res.status_code, 202)
        self.assertEqual(res.data["status"], "pending")
        self.assertEqual(ApprovalRequest.objects.get(pk=res.data["approval_id"]).kind, "pricing")
        self.assertEqual(Package.objects.get(pk=self.pkg.pk).status, "draft")

    def test_publish_needs_the_publish_code(self):
        for user in (self.editor, self.staff):
            self.assertEqual(self.as_user(user).post(self.url, {"reason": "x"}, format="json").status_code, 403)

    def test_anonymous_refused(self):
        self.client.force_authenticate(None)
        self.assertIn(self.client.post(self.url, {"reason": "x"}, format="json").status_code, (401, 403))
        self.assertIn(self.client.post(f"{BASE}/approvals/1/decide/", {"approve": True}, format="json").status_code, (401, 403))

    def test_reason_required_and_missing_version(self):
        self.assertEqual(self.as_user(self.publisher).post(self.url, {}, format="json").status_code, 400)
        res = self.as_user(self.publisher).post(f"{BASE}/packages/pro/versions/9/publish/", {"reason": "x"}, format="json")
        self.assertEqual(res.status_code, 404)

    def test_second_request_is_409(self):
        self.request_publish(self.publisher)
        res = self.as_user(self.publisher).post(self.url, {"reason": "again"}, format="json")
        self.assertEqual(res.status_code, 409)

    def test_self_decide_is_403(self):
        pk = self.request_publish(self.su)
        self.assertEqual(self.decide(self.su, pk).status_code, 403)
        self.assertEqual(Package.objects.get(pk=self.pkg.pk).status, "draft")

    def test_non_superuser_decide_is_403(self):
        pk = self.request_publish(self.publisher)
        for user in (self.staff, self.publisher, self.editor):
            self.assertEqual(self.decide(user, pk).status_code, 403)

    def test_approve_activates_and_audits(self):
        pk = self.request_publish(self.publisher)
        res = self.decide(self.su, pk)
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(res.data["status"], "executed")
        self.assertEqual(Package.objects.get(pk=self.pkg.pk).status, "active")
        self.assertEqual(AdminAuditLog.objects.get(action="publish").approval_id, str(pk))

    def test_reject_keeps_draft_and_allows_new_request(self):
        pk = self.request_publish(self.publisher)
        res = self.decide(self.su, pk, approve=False)
        self.assertEqual((res.status_code, res.data["status"]), (200, "rejected"))
        self.assertEqual(Package.objects.get(pk=self.pkg.pk).status, "draft")
        self.request_publish(self.publisher)

    def test_approved_then_draft_edited_fails_and_cancels(self):
        pk = self.request_publish(self.publisher)
        PackagePrice.objects.filter(package=self.pkg).update(amount_minor=1)
        res = self.decide(self.su, pk)
        self.assertEqual(res.status_code, 409)
        self.assertEqual(res.data["code"], "payload_changed")
        self.assertEqual(Package.objects.get(pk=self.pkg.pk).status, "draft")
        self.assertEqual(ApprovalRequest.objects.get(pk=pk).status, "cancelled")
        self.request_publish(self.publisher)

    def test_decide_twice_is_409(self):
        pk = self.request_publish(self.publisher)
        self.decide(self.su, pk, approve=False)
        self.assertEqual(self.decide(self.su2, pk).status_code, 409)

    def test_decide_other_kind_is_404_and_bad_body_400(self):
        other = ApprovalRequest.objects.create(
            kind="export", requested_by=self.publisher, reason="x",
            expires_at=timezone.now() + timedelta(days=1),
        )
        self.assertEqual(self.decide(self.su, other.pk).status_code, 404)
        pk = self.request_publish(self.publisher)
        res = self.as_user(self.su).post(f"{BASE}/approvals/{pk}/decide/", {"approve": "yes"}, format="json")
        self.assertEqual(res.status_code, 400)

    def test_version_list_shows_publish_request(self):
        pk = self.request_publish(self.publisher)
        viewer = get_user_model().objects.create_user(email="vw@example.com", password="pw-12345-x", is_staff=True)
        Grant.objects.create(user=viewer, code="pricing.view")
        res = self.as_user(get_user_model().objects.get(pk=viewer.pk)).get(f"{BASE}/packages/pro/versions/")
        self.assertEqual(res.data[0]["publish_request"], {"id": pk, "status": "pending", "requested_by": self.publisher.pk})
