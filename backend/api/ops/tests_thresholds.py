from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.exceptions import PermissionDenied
from django.test import TestCase

from api.access.models import Grant
from api.ops import services
from api.ops.models import ApprovalPolicy


class SeedTests(TestCase):
    def test_seed_creates_and_is_idempotent(self):
        call_command("seed_approval_policies")
        call_command("seed_approval_policies")
        self.assertEqual(ApprovalPolicy.objects.count(), 2)
        r = ApprovalPolicy.objects.get(kind="refund")
        self.assertEqual(r.threshold, {"currency": "EGP", "amount_gt": 1000, "approver": "super_admin"})
        self.assertTrue(r.enabled)
        self.assertEqual(r.required_approvals, 1)
        e = ApprovalPolicy.objects.get(kind="export")
        self.assertEqual(e.threshold, {"contains_pii": True, "approver": "super_admin"})

    def test_seed_keeps_admin_edit_unless_force(self):
        call_command("seed_approval_policies")
        ApprovalPolicy.objects.filter(kind="refund").update(threshold={"currency": "EGP", "amount_gt": 5000})
        call_command("seed_approval_policies")
        self.assertEqual(ApprovalPolicy.objects.get(kind="refund").threshold["amount_gt"], 5000)
        call_command("seed_approval_policies", force=True)
        self.assertEqual(ApprovalPolicy.objects.get(kind="refund").threshold["amount_gt"], 1000)

    def test_seed_fills_null_threshold(self):
        ApprovalPolicy.objects.create(kind="refund", threshold=None)
        call_command("seed_approval_policies")
        self.assertEqual(ApprovalPolicy.objects.get(kind="refund").threshold["amount_gt"], 1000)


class RequiresApprovalTests(TestCase):
    def setUp(self):
        call_command("seed_approval_policies")

    def refund(self, ctx):
        return services.requires_approval("refund", ctx)

    def test_refund_amounts(self):
        self.assertFalse(self.refund({"amount": 1000, "currency": "EGP"}))
        self.assertFalse(self.refund({"amount": "999.99", "currency": "EGP"}))
        self.assertTrue(self.refund({"amount": "1000.01", "currency": "EGP"}))

    def test_float_amounts(self):
        self.assertFalse(self.refund({"amount": 1000.0, "currency": "EGP"}))
        self.assertTrue(self.refund({"amount": 1000.01, "currency": "EGP"}))

    def test_non_positive_and_non_finite_need_approval(self):
        for amount in (-5000, -0.01, 0, float("nan"), float("inf"), float("-inf")):
            self.assertTrue(self.refund({"amount": amount, "currency": "EGP"}), amount)

    def test_bad_threshold_needs_approval(self):
        for bad in ("abc", "NaN", None, [], {}):
            ApprovalPolicy.objects.filter(kind="refund").update(
                threshold={"currency": "EGP", "amount_gt": bad}
            )
            self.assertTrue(self.refund({"amount": 1, "currency": "EGP"}), bad)

    def test_seed_writes_audit_rows(self):
        from api.core.models import AdminAuditLog

        # setUp already seeded once.
        self.assertEqual(AdminAuditLog.objects.filter(action="approval_policy_seeded").count(), 2)
        call_command("seed_approval_policies")
        self.assertEqual(AdminAuditLog.objects.filter(action="approval_policy_seeded").count(), 2)
        call_command("seed_approval_policies", force=True)
        rows = AdminAuditLog.objects.filter(action="approval_policy_seeded")
        self.assertEqual(rows.count(), 4)
        self.assertEqual(rows.first().reason, "seed approval policies")

    def test_refund_fails_closed(self):
        self.assertTrue(self.refund({"currency": "EGP"}))
        self.assertTrue(self.refund({"amount": 10, "currency": "USD"}))
        self.assertTrue(self.refund({"amount": 10}))
        self.assertTrue(self.refund({"amount": "abc", "currency": "EGP"}))
        self.assertTrue(self.refund({"amount": "NaN", "currency": "EGP"}))
        self.assertTrue(services.requires_approval("refund"))

    def test_export(self):
        self.assertTrue(services.requires_approval("export", {"contains_pii": True}))
        self.assertFalse(services.requires_approval("export", {"contains_pii": False}))
        self.assertTrue(services.requires_approval("export", {}))
        self.assertTrue(services.requires_approval("export"))

    def test_missing_or_disabled_policy(self):
        ApprovalPolicy.objects.filter(kind="refund").update(enabled=False)
        self.assertTrue(self.refund({"amount": 1, "currency": "EGP"}))
        ApprovalPolicy.objects.all().delete()
        self.assertTrue(services.requires_approval("export", {"contains_pii": False}))


class SuperuserDecideTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.requester = User.objects.create_user(email="r@example.com", password="pw-12345-x", is_staff=True)
        self.staff = User.objects.create_user(email="s@example.com", password="pw-12345-x", is_staff=True)
        self.boss = User.objects.create_user(
            email="b@example.com", password="pw-12345-x", is_staff=True, is_superuser=True
        )
        for code in ("finance.refund.approve", "finance.report.export"):
            Grant.objects.create(user=self.staff, code=code)

    def test_staff_with_grant_cannot_decide(self):
        for kind in ("refund", "export"):
            req = services.request(kind, {}, self.requester, "why")
            with self.assertRaises(PermissionDenied):
                services.decide(req, self.staff, True)

    def test_inactive_superuser_cannot_decide(self):
        self.boss.is_active = False
        self.boss.save()
        for kind in ("refund", "export"):
            req = services.request(kind, {}, self.requester, "why")
            with self.assertRaises(PermissionDenied):
                services.decide(req, self.boss, True)

    def test_superuser_without_staff_flag_cannot_decide(self):
        self.boss.is_staff = False
        self.boss.save()
        req = services.request("refund", {}, self.requester, "why")
        with self.assertRaises(PermissionDenied):
            services.decide(req, self.boss, True)

    def test_superuser_requester_cannot_approve_own_refund(self):
        req = services.request("refund", {}, self.boss, "why")
        with self.assertRaises(PermissionDenied):
            services.decide(req, self.boss, True)
        req.refresh_from_db()
        self.assertEqual(req.status, "pending")

    def test_superuser_can_decide(self):
        for kind in ("refund", "export"):
            req = services.request(kind, {}, self.requester, "why")
            self.assertEqual(services.decide(req, self.boss, True).status, "approved")
