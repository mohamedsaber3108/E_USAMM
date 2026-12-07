"""P06 S2 T04: admin inbox. Staff only, dedup, ack audited."""

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from api.admin_ai.admin_notifications import notify_admins
from api.admin_ai.models import AdminNotification
from api.core.models import AdminAuditLog

User = get_user_model()
PASSWORD = "Str0ng-Test-Pass!42"
URL = "/api/v1/admin/inbox/"


class AdminInboxTests(TestCase):
    def setUp(self):
        self.staff = User.objects.create_user(email="s@t.com", password=PASSWORD, is_staff=True)
        self.learner = User.objects.create_user(email="l@t.com", password=PASSWORD)
        self.client = APIClient()

    def test_refused_for_anonymous_and_learner(self):
        row = notify_admins("info", "x", "t")
        self.assertIn(self.client.get(URL).status_code, (401, 403))
        self.client.force_authenticate(self.learner)
        self.assertEqual(self.client.get(URL).status_code, 403)
        self.assertEqual(self.client.post(f"{URL}{row.pk}/ack/").status_code, 403)
        row.refresh_from_db()
        self.assertEqual(row.status, "open")

    def test_dedup_bumps_count_and_raises_severity(self):
        a = notify_admins("info", "flags", "Switch off", dedup_key="k1")
        b = notify_admins("critical", "flags", "Switch off", dedup_key="k1")
        self.assertEqual(a.pk, b.pk)
        self.assertEqual(AdminNotification.objects.count(), 1)
        b.refresh_from_db()
        self.assertEqual((b.count, b.severity), (2, "critical"))

    def test_acked_row_is_not_reused(self):
        a = notify_admins("info", "c", "t", dedup_key="k")
        AdminNotification.objects.filter(pk=a.pk).update(status="acked")
        b = notify_admins("info", "c", "t", dedup_key="k")
        self.assertNotEqual(a.pk, b.pk)

    def test_bad_severity_rejected(self):
        with self.assertRaises(ValueError):
            notify_admins("loud", "c", "t")

    def test_list_filters_and_ack_writes_audit(self):
        row = notify_admins("warning", "c", "One")
        self.client.force_authenticate(self.staff)
        data = self.client.get(URL).json()
        self.assertEqual(data["open_count"], 1)
        self.assertEqual(data["results"][0]["title"], "One")
        res = self.client.post(f"{URL}{row.pk}/ack/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["status"], "acked")
        self.assertEqual(self.client.get(URL).json()["results"], [])
        self.assertEqual(len(self.client.get(URL + "?status=acked").json()["results"]), 1)
        self.assertEqual(AdminAuditLog.objects.filter(model_name="AdminNotification").count(), 1)
        # second ack writes no second audit row
        self.client.post(f"{URL}{row.pk}/ack/")
        self.assertEqual(AdminAuditLog.objects.filter(model_name="AdminNotification").count(), 1)

    def test_ack_unknown_is_404(self):
        self.client.force_authenticate(self.staff)
        self.assertEqual(self.client.post(f"{URL}999999/ack/").status_code, 404)
