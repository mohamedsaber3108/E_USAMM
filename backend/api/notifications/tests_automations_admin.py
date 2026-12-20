"""WG-3: notifications/admin/automations/. Permission first, then the flag. Stores no mail itself."""

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from api.access.models import Grant
from api.admin_ai.models import FeatureFlag
from api.core.models import AdminAuditLog
from api.notifications.models import EmailAutomation, OutboxEmail

User = get_user_model()
URL = "/api/v1/notifications/admin/automations/"
PW = "pw-not-secret-1"


def mk(n, **kw):
    return User.objects.create_user(email=f"wg3{n}@example.test", password=PW, **kw)


def flag(on):
    FeatureFlag.objects.update_or_create(key="ops_automations_enabled", defaults={"enabled": on})


class AutomationsAdminTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.coded = mk(1, is_staff=True)
        Grant.objects.create(user=cls.coded, code="ops.campaigns.manage")
        cls.plain_staff = mk(2, is_staff=True)
        cls.learner = mk(3)

    def call(self, user=None, method="get", **data):
        c = APIClient()
        if user is not None:
            c.force_authenticate(user)
        return getattr(c, method)(URL, data, format="json")

    def test_permission_first_then_flag(self):
        self.assertIn(self.call().status_code, (401, 403))
        self.assertEqual(self.call(self.learner).status_code, 403)
        self.assertEqual(self.call(self.plain_staff).status_code, 403)
        self.assertEqual(self.call(self.coded).status_code, 404)  # flag off by default
        self.assertEqual(self.call(self.coded, "patch", key="inactive_7d", enabled=True).status_code, 404)
        self.assertFalse(EmailAutomation.objects.get(key="inactive_7d").enabled)

    def test_lists_rows_with_counts_and_no_learner_data(self):
        flag(True)
        auto = EmailAutomation.objects.get(key="inactive_7d")
        OutboxEmail.objects.create(
            user=self.learner, category=auto.category, subject="s", mode="draft", status="draft",
            idempotency_key=f"auto:{auto.key}:{self.learner.pk}:1",
        )
        r = self.call(self.coded)
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertNotIn("auto", body["modes"])
        row = next(x for x in body["results"] if x["key"] == "inactive_7d")
        self.assertEqual(row["outbox"], {"draft": 1})
        self.assertFalse(row["enabled"])
        self.assertNotIn("wg33@example.test", r.content.decode())

    def test_patch_changes_switch_and_mode_and_audits(self):
        flag(True)
        r = self.call(self.coded, "patch", key="inactive_7d", enabled=True, send_mode="approve_each")
        self.assertEqual(r.status_code, 200)
        a = EmailAutomation.objects.get(key="inactive_7d")
        self.assertEqual((a.enabled, a.send_mode), (True, "approve_each"))
        self.assertTrue(AdminAuditLog.objects.filter(model_name="EmailAutomation", object_id=str(a.pk)).exists())
        self.assertEqual(OutboxEmail.objects.count(), 0)  # the page stores and sends nothing

    def test_patch_refuses_auto_and_bad_input(self):
        flag(True)
        for body in ({"key": "inactive_7d", "send_mode": "auto"}, {"key": "inactive_7d", "send_mode": "x"},
                     {"key": "inactive_7d", "enabled": "yes"}, {"key": "nope", "enabled": True}):
            self.assertEqual(self.call(self.coded, "patch", **body).status_code, 400, body)
        self.assertEqual(EmailAutomation.objects.get(key="inactive_7d").send_mode, "draft")
