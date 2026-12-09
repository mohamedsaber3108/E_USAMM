"""P18-S2-T13 (routes read with effective chain, credential status) and S2-T16 (soft reset)."""

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from api.admin_ai.models import AIProviderCredential, AITaskRoute
from api.core.models import AdminAuditLog
from services.ai_service import ModelRouter, TaskType

User = get_user_model()
BASE = "/api/v1/admin/ai-control/"
TASK = TaskType.LEARNING_COACH


class RoutesReadSoftResetTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.root = User.objects.create_superuser(email="root@t.local", password="pw12345!")
        cls.staff = User.objects.create_user(email="staff@t.local", password="pw12345!", is_staff=True)

    def setUp(self):
        ModelRouter.invalidate_route_cache()
        self.addCleanup(ModelRouter.invalidate_route_cache)
        self.c = APIClient()
        self.c.force_authenticate(self.root)

    def route(self, **over):
        vals = {"task": TASK.value, "provider": "bedrock", "model_id": "route-1", "fallback": ["route-2"]}
        vals.update(over)
        return AITaskRoute.objects.create(**vals)

    def rows(self):
        return {x["task"]: x for x in self.c.get(f"{BASE}routes/").json()["results"]}

    def test_no_row_effective_chain_equals_code_default(self):
        for task in TaskType:
            row = self.rows()[task.value]
            self.assertEqual(row["effective_chain"], [c.model_id for c in ModelRouter.get_fallback_chain(task)])
            self.assertEqual(row["effective_chain"][: len(row["default_chain"])], row["default_chain"])
            self.assertIsNone(row["inactive_reason"])

    def test_override_comes_first_in_effective_chain(self):
        self.route()
        row = self.rows()[TASK.value]
        self.assertEqual(row["effective_chain"][:2], ["route-1", "route-2"])
        self.assertEqual(row["effective_chain"][2:], row["default_chain"])

    def test_non_bedrock_route_is_flagged_and_not_in_chain(self):
        self.route(provider="openai", model_id="gpt-x", fallback=[])
        row = self.rows()[TASK.value]
        self.assertEqual(row["inactive_reason"], "provider_not_used_yet")
        self.assertNotIn("gpt-x", row["effective_chain"])

    def test_soft_reset_keeps_row_uses_code_chain_and_audits(self):
        self.route()
        r = self.c.post(f"{BASE}routes/{TASK.value}/reset/", {"reason": "back to code"}, format="json")
        self.assertEqual((r.status_code, r.json()["reset"], r.json()["kept"]), (200, True, True))
        self.assertTrue(AITaskRoute.objects.filter(task=TASK.value, enabled=False).exists())
        row = self.rows()[TASK.value]
        self.assertEqual(row["effective_chain"], row["default_chain"])
        self.assertEqual(row["inactive_reason"], "disabled")
        log = AdminAuditLog.objects.get(model_name="AITaskRoute", changes__op="soft_reset")
        self.assertEqual(log.reason, "back to code")

    def test_soft_reset_bad_input_and_permissions(self):
        self.assertEqual(self.c.post(f"{BASE}routes/nope/reset/", {"reason": "x"}, format="json").status_code, 404)
        self.assertEqual(self.c.post(f"{BASE}routes/{TASK.value}/reset/", {}, format="json").status_code, 400)
        r = self.c.post(f"{BASE}routes/{TASK.value}/reset/", {"reason": "x"}, format="json")
        self.assertEqual((r.status_code, r.json()["reset"]), (200, False))  # no row: nothing to do
        staff = APIClient()
        staff.force_authenticate(self.staff)
        self.assertEqual(staff.post(f"{BASE}routes/{TASK.value}/reset/", {"reason": "x"}, format="json").status_code, 403)
        self.assertIn(APIClient().post(f"{BASE}routes/{TASK.value}/reset/", {"reason": "x"}, format="json").status_code, (401, 403))

    def test_credential_status_values(self):
        cred = AIProviderCredential.objects.create(provider="bedrock", label="a", is_active=True)
        self.assertEqual(self.c.get(f"{BASE}credentials/").json()["results"][0]["status"], "untested")
        cred.last_test_ok = True
        cred.save()
        self.assertEqual(self.c.get(f"{BASE}credentials/").json()["results"][0]["status"], "ok")
        cred.last_test_ok = False
        cred.save()
        self.assertEqual(self.c.get(f"{BASE}credentials/").json()["results"][0]["status"], "failing")
        cred.is_active = False
        cred.save()
        self.assertEqual(self.c.get(f"{BASE}credentials/").json()["results"][0]["status"], "disabled")
