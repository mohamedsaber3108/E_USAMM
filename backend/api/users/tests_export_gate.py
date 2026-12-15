"""P06-S2-T05: learner-PII export controls (permission code, step-up, rate limit, watermark, in-app notice)."""
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from api.access.models import Role, RolePermission, UserRole
from api.admin_ai.models import AdminNotification
from api.ops import services as approvals
from api.ops.models import ApprovalRequest
from api.users.throttles import AdminPiiExportThrottle

User = get_user_model()
PW = "pw-12345-x"
URL = "/api/v1/admin/users/bulk/export/"


@override_settings(USERS_BULK_ENABLED=True)
class ExportGateTests(TestCase):
    def setUp(self):
        cache.clear()
        self.staff = User.objects.create_user(email="s@t.com", password=PW, is_staff=True)
        self.boss = User.objects.create_user(email="b@t.com", password=PW, is_staff=True, is_superuser=True)
        self.ids = [User.objects.create_user(email=f"u{i}@example.test", password=None).pk for i in range(2)]
        self.client = APIClient()
        self.client.force_authenticate(self.staff)
        p = mock.patch("api.users.staff_mfa._last_verified", return_value=timezone.now())
        self.stepup = p.start()
        self.addCleanup(p.stop)

    def body(self):
        return {"user_ids": self.ids, "format": "csv", "reason": "monthly report"}

    def allow(self):
        role = Role.objects.create(code="exporter", name="E")
        RolePermission.objects.create(role=role, code="users.user.export")
        UserRole.objects.create(user=self.staff, role=role)

    def test_staff_without_the_export_code_is_refused(self):
        self.assertEqual(self.client.post(URL, self.body(), format="json").status_code, 403)
        self.assertEqual(self.client.get(URL + "1/").status_code, 403)
        self.assertEqual(self.client.get(URL + "1/link/").status_code, 403)
        self.assertFalse(ApprovalRequest.objects.filter(kind="export").exists())

    def test_flag_off_still_answers_404_to_staff(self):
        with override_settings(USERS_BULK_ENABLED=False):
            self.assertEqual(self.client.post(URL, self.body(), format="json").status_code, 404)

    def test_export_code_without_a_fresh_second_factor_is_refused(self):
        self.allow()
        self.stepup.return_value = None
        self.assertEqual(self.client.post(URL, self.body(), format="json").status_code, 403)
        self.assertFalse(ApprovalRequest.objects.filter(kind="export").exists())
        self.stepup.return_value = timezone.now()
        self.assertEqual(self.client.post(URL, self.body(), format="json").status_code, 202)

    def test_download_needs_the_second_factor_too_and_leaves_a_notice(self):
        self.allow()
        aid = self.client.post(URL, self.body(), format="json").json()["approval_id"]
        approvals.decide(ApprovalRequest.objects.get(pk=aid), self.boss, True)
        self.stepup.return_value = None
        self.assertEqual(self.client.get(f"{URL}{aid}/link/").status_code, 403)
        self.stepup.return_value = timezone.now()
        link = self.client.get(f"{URL}{aid}/link/").json()["url"]
        self.stepup.return_value = None
        self.assertEqual(self.client.get(link).status_code, 403)  # the file needs the second factor too
        self.stepup.return_value = timezone.now()
        r = self.client.get(link)
        self.assertEqual(r.status_code, 200)
        note = AdminNotification.objects.get(category="access")
        self.assertIn(f"approval {aid}", note.title)
        self.assertNotIn("@", note.title + note.body)

    def test_export_is_rate_limited_per_user(self):
        self.allow()
        with mock.patch.object(AdminPiiExportThrottle, "THROTTLE_RATES", {"admin_pii_export": "2/hour"}):
            codes = [self.client.post(URL, self.body(), format="json").status_code for _ in range(3)]
        self.assertEqual(codes, [202, 202, 429])
