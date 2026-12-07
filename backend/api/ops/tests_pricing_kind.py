from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from api.ops import services
from api.ops.models import ApprovalPolicy, ApprovalRequest


class PricingKindTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.req_user = User.objects.create_user(email="r@example.com", password="pw-12345-x", is_staff=True, is_superuser=True)
        self.other_su = User.objects.create_user(email="s@example.com", password="pw-12345-x", is_staff=True, is_superuser=True)
        self.staff = User.objects.create_user(email="t@example.com", password="pw-12345-x", is_staff=True)

    def new(self):
        return services.request("pricing", {"x": 1}, self.req_user, "publish")

    def test_seed_is_idempotent_and_leaves_percent_null(self):
        call_command("seed_pricing_approval_policy")
        call_command("seed_pricing_approval_policy")
        self.assertEqual(ApprovalPolicy.objects.filter(kind="pricing").count(), 1)
        t = ApprovalPolicy.objects.get(kind="pricing").threshold
        self.assertEqual(t, {"percent_gt": None, "feature_removal": True, "approver": "super_admin"})

    def test_requires_approval_fails_closed_while_percent_null(self):
        call_command("seed_pricing_approval_policy")
        self.assertTrue(services.requires_approval("pricing", {"percent": 0, "feature_removal": False}))
        self.assertTrue(services.requires_approval("pricing", None))

    def test_no_policy_needs_approval(self):
        self.assertTrue(services.requires_approval("pricing", {"percent": 0, "feature_removal": False}))

    def test_threshold_when_set(self):
        call_command("seed_pricing_approval_policy")
        ApprovalPolicy.objects.filter(kind="pricing").update(
            threshold={"percent_gt": 10, "feature_removal": True}
        )
        self.assertFalse(services.requires_approval("pricing", {"percent": 10, "feature_removal": False}))
        self.assertTrue(services.requires_approval("pricing", {"percent": "10.5", "feature_removal": False}))
        self.assertTrue(services.requires_approval("pricing", {"percent": 1, "feature_removal": True}))
        self.assertTrue(services.requires_approval("pricing", {"percent": 1}))
        self.assertTrue(services.requires_approval("pricing", {"feature_removal": False}))
        self.assertTrue(services.requires_approval("pricing", {"percent": "abc", "feature_removal": False}))

    def test_requester_cannot_decide(self):
        with self.assertRaises(PermissionDenied):
            services.decide(self.new(), self.req_user, True)

    def test_non_superuser_cannot_decide(self):
        with self.assertRaises(PermissionDenied):
            services.decide(self.new(), self.staff, True)

    def test_other_superuser_can_decide(self):
        req = services.decide(self.new(), self.other_su, True)
        self.assertEqual(req.status, "approved")

    def test_expired_request_refused(self):
        req = self.new()
        ApprovalRequest.objects.filter(pk=req.pk).update(expires_at=timezone.now() - timedelta(minutes=1))
        with self.assertRaises(ValidationError):
            services.decide(req, self.other_su, True)
