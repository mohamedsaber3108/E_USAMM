from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.test import TestCase
from django.utils import timezone

from api.access.models import Grant
from api.core.models import AdminAuditLog
from api.ops import services
from api.ops.models import ApprovalRequest


class ApprovalTests(TestCase):
    def setUp(self):
        User = get_user_model()
        mk = lambda e, **kw: User.objects.create_user(email=e, password="pw-12345-x", **kw)
        self.requester = mk("r@example.com", is_staff=True)
        self.decider = mk("d@example.com", is_staff=True)
        self.nocode = mk("n@example.com", is_staff=True)
        Grant.objects.create(user=self.decider, code="finance.refund.approve")

    def req(self, kind="refund", payload=None):
        return services.request(kind, payload or {"amount": 5}, self.requester, "customer asked")

    def test_create_request(self):
        r = self.req()
        self.assertEqual((r.status, r.requested_by), ("pending", self.requester))
        self.assertIsNone(r.decided_by)
        with self.assertRaises(ValidationError):
            services.request("refund", {}, self.requester, "  ")

    def test_self_approval_refused(self):
        Grant.objects.create(user=self.requester, code="finance.refund.approve")
        with self.assertRaises(PermissionDenied):
            services.decide(self.req(), self.requester, True)

    def test_decider_without_code_refused(self):
        with self.assertRaises(PermissionDenied):
            services.decide(self.req(), self.nocode, True)

    def test_kind_without_code_needs_superuser(self):
        r = self.req("role_escalation")
        with self.assertRaises(PermissionDenied):
            services.decide(r, self.decider, True)
        root = get_user_model().objects.create_superuser(email="s@example.com", password="pw-12345-x")
        self.assertEqual(services.decide(r, root, True).status, "approved")

    def test_approve_writes_audit_with_approval_id(self):
        r = services.decide(self.req(), self.decider, True, "ok")
        self.assertEqual((r.status, r.decided_by), ("approved", self.decider))
        row = AdminAuditLog.objects.get(approval_id=str(r.pk))
        self.assertEqual((row.user, row.action), (self.decider, "approval_approved"))

    def test_expired_refused(self):
        r = self.req()
        ApprovalRequest.objects.filter(pk=r.pk).update(expires_at=timezone.now() - timedelta(minutes=1))
        with self.assertRaises(ValidationError):
            services.decide(r, self.decider, True)
        self.assertEqual(AdminAuditLog.objects.filter(approval_id=str(r.pk)).count(), 0)

    def test_double_decide_refused(self):
        r = self.req()
        services.decide(r, self.decider, False)
        with self.assertRaises(ValidationError):
            services.decide(r, self.decider, True)

    def test_payload_over_16kb_refused(self):
        with self.assertRaises(ValidationError):
            self.req(payload={"blob": "x" * (16 * 1024 + 1)})
