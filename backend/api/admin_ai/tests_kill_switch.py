"""P06 S2 T09: kill switch toggle needs superuser and reason, is audited and notifies staff."""

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from api.admin_ai.flags import is_enabled
from api.admin_ai.models import AdminNotification, FeatureFlag
from api.core.models import AdminAuditLog

User = get_user_model()
URL = "/api/v1/admin/feature-flags/"
PASSWORD = "Str0ng-Test-Pass!42"


class KillSwitchTests(TestCase):
    def setUp(self):
        self.staff = User.objects.create_user(email="s@t.com", password=PASSWORD, is_staff=True)
        self.root = User.objects.create_user(email="r@t.com", password=PASSWORD, is_staff=True, is_superuser=True)
        self.client = APIClient()

    def _post(self, **body):
        return self.client.post(URL, body, format="json")

    def test_staff_cannot_flip(self):
        self.client.force_authenticate(self.staff)
        self.assertEqual(self._post(key="bundles", kill_switch=True, reason="x").status_code, 403)
        self.assertFalse(FeatureFlag.objects.exists())

    def test_reason_required(self):
        self.client.force_authenticate(self.root)
        self.assertEqual(self._post(key="bundles", kill_switch=True, reason=" ").status_code, 400)
        self.assertFalse(FeatureFlag.objects.filter(kill_switch=True).exists())

    def test_exactly_one_of_enabled_or_kill_switch(self):
        self.client.force_authenticate(self.root)
        self.assertEqual(self._post(key="bundles", reason="x").status_code, 400)
        self.assertEqual(self._post(key="bundles", enabled=True, kill_switch=True, reason="x").status_code, 400)
        self.assertEqual(self._post(key="bundles", kill_switch="yes", reason="x").status_code, 400)

    def test_on_turns_module_off_audits_and_notifies(self):
        self.client.force_authenticate(self.root)
        res = self._post(key="bundles", kill_switch=True, reason="Bad prices")
        self.assertEqual(res.status_code, 200)
        mod = next(m for m in res.json()["modules"] if m["key"] == "bundles")
        self.assertTrue(mod["kill_switch"])
        self.assertFalse(is_enabled("bundles"))
        log = AdminAuditLog.objects.get(model_name="FeatureFlag")
        self.assertEqual((log.changes["before_kill_switch"], log.changes["kill_switch"]), (False, True))
        note = AdminNotification.objects.get()
        self.assertEqual((note.severity, note.category), ("critical", "kill_switch"))
        self.assertIn("Bad prices", note.body)

    def test_release_restores_and_notifies_again(self):
        self.client.force_authenticate(self.root)
        self._post(key="bundles", kill_switch=True, reason="a")
        self._post(key="bundles", kill_switch=False, reason="fixed")
        self.assertTrue(is_enabled("bundles"))
        self.assertEqual(AdminNotification.objects.count(), 2)

    def test_same_value_sends_no_notification(self):
        self.client.force_authenticate(self.root)
        self._post(key="bundles", kill_switch=False, reason="noop")
        self.assertEqual(AdminNotification.objects.count(), 0)
