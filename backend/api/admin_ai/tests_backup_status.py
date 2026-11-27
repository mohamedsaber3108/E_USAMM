"""T-11a backup status: staff read, superuser write, audit entry, stale and never states."""

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from api.admin_ai.models import BackupRecord
from api.core.models import AdminAuditLog

User = get_user_model()
URL = "/api/v1/admin/backup-status/"
PASSWORD = "Str0ng-Test-Pass!42"


class BackupStatusTests(TestCase):
    def setUp(self):
        self.staff = User.objects.create_user(email="staff@t.com", password=PASSWORD, is_staff=True)
        self.root = User.objects.create_user(
            email="root@t.com", password=PASSWORD, is_staff=True, is_superuser=True
        )
        self.learner = User.objects.create_user(email="l@t.com", password=PASSWORD)
        self.client = APIClient()

    def _add(self, kind, days_ago, ok=True):
        return BackupRecord.objects.create(
            kind=kind, happened_at=timezone.now() - timedelta(days=days_ago), ok=ok
        )

    def test_anonymous_and_learner_refused(self):
        self.assertIn(self.client.get(URL).status_code, (401, 403))
        self.client.force_authenticate(self.learner)
        self.assertEqual(self.client.get(URL).status_code, 403)
        self.assertEqual(self.client.post(URL, {"kind": "backup"}, format="json").status_code, 403)

    def test_never_state(self):
        self.client.force_authenticate(self.staff)
        data = self.client.get(URL).json()
        self.assertEqual(data["backup"]["state"], "never")
        self.assertEqual(data["restore_test"]["state"], "never")
        self.assertIsNone(data["restore_test"]["last"])

    def test_ok_and_stale_states(self):
        self._add("backup", 1)
        self._add("restore_test", 200)
        self.client.force_authenticate(self.staff)
        data = self.client.get(URL).json()
        self.assertEqual(data["backup"]["state"], "ok")
        self.assertEqual(data["restore_test"]["state"], "stale")
        self.assertEqual(data["restore_test"]["days_since_ok"], 200)

    def test_last_failed_state(self):
        self._add("backup", 1)
        self._add("backup", 0, ok=False)
        self.client.force_authenticate(self.staff)
        data = self.client.get(URL).json()
        self.assertEqual(data["backup"]["state"], "last_failed")
        self.assertTrue(data["backup"]["last_ok"])

    def test_staff_cannot_write(self):
        self.client.force_authenticate(self.staff)
        r = self.client.post(URL, {"kind": "backup"}, format="json")
        self.assertEqual(r.status_code, 403)
        self.assertEqual(BackupRecord.objects.count(), 0)

    def test_superuser_records_and_audit_entry(self):
        self.client.force_authenticate(self.root)
        r = self.client.post(URL, {"kind": "restore_test", "note": "scratch DB ok"}, format="json")
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.json()["restore_test"]["state"], "ok")
        rec = BackupRecord.objects.get()
        self.assertEqual(rec.recorded_by, self.root)
        log = AdminAuditLog.objects.get(model_name="BackupRecord")
        self.assertEqual(log.user, self.root)
        self.assertEqual(log.object_id, str(rec.pk))

    def test_bad_input_is_400(self):
        self.client.force_authenticate(self.root)
        future = (timezone.now() + timedelta(days=2)).isoformat()
        bad = [
            {"kind": "nope"},
            {"kind": "backup", "happened_at": "yesterday"},
            {"kind": "backup", "happened_at": future},
            {"kind": "backup", "ok": "yes"},
            {"kind": "backup", "note": "x" * 201},
            {"kind": "backup", "note": 5},
        ]
        for body in bad:
            self.assertEqual(self.client.post(URL, body, format="json").status_code, 400, body)
        self.assertEqual(BackupRecord.objects.count(), 0)

    def test_non_object_body_and_impossible_date_are_400(self):
        self.client.force_authenticate(self.root)
        self.assertEqual(self.client.post(URL, [1, 2], format="json").status_code, 400)
        r = self.client.post(URL, {"kind": "backup", "happened_at": "2026-02-30T10:00:00"}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_audit_ip_comes_from_x_real_ip(self):
        self.client.force_authenticate(self.root)
        self.client.post(URL, {"kind": "backup"}, format="json", HTTP_X_REAL_IP="203.0.113.7")
        self.assertEqual(AdminAuditLog.objects.get(model_name="BackupRecord").ip_address, "203.0.113.7")

    def test_old_ok_and_new_failure_is_stale(self):
        self._add("backup", 10)
        self._add("backup", 0, ok=False)
        self.client.force_authenticate(self.staff)
        self.assertEqual(self.client.get(URL).json()["backup"]["state"], "stale")

    def test_same_time_tie_uses_the_newest_entry(self):
        at = timezone.now() - timedelta(hours=1)
        BackupRecord.objects.create(kind="backup", happened_at=at, ok=True)
        BackupRecord.objects.create(kind="backup", happened_at=at, ok=False)
        self.client.force_authenticate(self.staff)
        self.assertEqual(self.client.get(URL).json()["backup"]["state"], "last_failed")

    def test_exactly_max_age_is_still_ok(self):
        self._add("backup", 2)
        self.client.force_authenticate(self.staff)
        self.assertEqual(self.client.get(URL).json()["backup"]["state"], "ok")
