from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone

from api.access.models import Grant
from api.core.models import AdminAuditLog
from api.ops import services
from api.ops.models import ApprovalRequest


class LifecycleTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.requester = User.objects.create_user(email="r@example.com", password="pw-12345-x", is_staff=True)
        self.decider = User.objects.create_user(email="d@example.com", password="pw-12345-x", is_staff=True, is_superuser=True)
        Grant.objects.create(user=self.decider, code="finance.refund.approve")

    def req(self):
        return services.request("refund", {"amount": 5}, self.requester, "why")

    def test_mark_executed_once(self):
        r = services.decide(self.req(), self.decider, True)
        r = services.mark_executed(r, self.decider)
        self.assertEqual(r.status, "executed")
        self.assertTrue(AdminAuditLog.objects.filter(approval_id=str(r.pk), action="approval_executed").exists())
        with self.assertRaises(ValidationError):
            services.mark_executed(r, self.decider)

    def test_mark_executed_needs_approved(self):
        with self.assertRaises(ValidationError):
            services.mark_executed(self.req(), self.decider)
        r = services.decide(self.req(), self.decider, False)
        with self.assertRaises(ValidationError):
            services.mark_executed(r, self.decider)

    def test_mark_expired(self):
        old = self.req()
        fresh = self.req()
        ApprovalRequest.objects.filter(pk=old.pk).update(expires_at=timezone.now() - timedelta(minutes=1))
        self.assertEqual(services.mark_expired(), 1)
        old.refresh_from_db()
        fresh.refresh_from_db()
        self.assertEqual((old.status, fresh.status), ("expired", "pending"))
        self.assertEqual(AdminAuditLog.objects.filter(approval_id=str(old.pk), action="approval_expired").count(), 1)
        self.assertEqual(services.mark_expired(), 0)
