"""P06-S2-T12: integrations rotation status. Flag off by default; dates and counts only, no values."""
import json
import os
from datetime import timedelta

from cryptography.fernet import Fernet
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from api.admin_ai.models import AIProviderCredential, FeatureFlag
from api.core.models import AdminAuditLog, GmailAccount
from services import secret_box

User = get_user_model()
URL = "/api/v1/admin/integrations/"
CANARY = "CANARY-secret-value-0123456789"


class RotationTests(TestCase):
    def setUp(self):
        old = os.environ.get(secret_box.ENV_NAME)
        os.environ[secret_box.ENV_NAME] = ",".join(Fernet.generate_key().decode() for _ in range(2))
        self.addCleanup(lambda: os.environ.pop(secret_box.ENV_NAME, None) if old is None
                        else os.environ.__setitem__(secret_box.ENV_NAME, old))
        self.staff = User.objects.create_user(email="s@t.local", password="pw12345!", is_staff=True)
        self.client = APIClient()
        self.client.force_authenticate(self.staff)

    def _on(self):
        FeatureFlag.objects.update_or_create(key="integrations_rotation", defaults={"enabled": True})

    def test_flag_off_response_has_no_rotation_key(self):
        self.assertNotIn("rotation", self.client.get(URL).json())

    def test_flag_on_shows_master_key_mailboxes_and_vault_without_values(self):
        self._on()
        box = GmailAccount.objects.create(name="Ops", email="ops@t.local", provider="smtp")
        box.set_secret(CANARY)
        box.save()
        AdminAuditLog.objects.create(
            user=self.staff, action="update", model_name="GmailAccount", object_id=str(box.pk),
            changes={"op": "credential_set"})
        GmailAccount.objects.create(name="Empty", email="e@t.local", provider="smtp")
        cred = AIProviderCredential(provider="openai", label="main", encrypted_secret="x", fingerprint="f")
        cred.save()
        r = self.client.get(URL)
        body = r.json()["rotation"]
        self.assertEqual(body["master_key"], {"set": True, "key_count": 2})
        by_name = {m["name"]: m for m in body["mailboxes"]}
        self.assertEqual(by_name["Ops"]["state"], "ok")
        self.assertEqual(by_name["Ops"]["age_days"], 0)
        self.assertEqual(by_name["Empty"]["state"], "not_set")
        self.assertEqual(body["ai_vault"][0]["state"], "ok")
        text = r.content.decode()
        self.assertNotIn(CANARY, text)
        self.assertNotIn(box.secret_ciphertext, text)
        self.assertNotIn(os.environ[secret_box.ENV_NAME].split(",")[0], text)

    def test_old_rotation_is_marked_stale(self):
        self._on()
        cred = AIProviderCredential.objects.create(provider="openai", label="old", encrypted_secret="x")
        AIProviderCredential.objects.filter(pk=cred.pk).update(created_at=timezone.now() - timedelta(days=400))
        row = self.client.get(URL).json()["rotation"]["ai_vault"][0]
        self.assertEqual(row["state"], "stale")
        self.assertGreaterEqual(row["age_days"], 399)

    def test_master_key_not_set(self):
        self._on()
        os.environ.pop(secret_box.ENV_NAME)
        self.assertEqual(self.client.get(URL).json()["rotation"]["master_key"], {"set": False, "key_count": 0})

    def test_still_staff_only_and_json_safe(self):
        self._on()
        self.assertIn(APIClient().get(URL).status_code, (401, 403))
        json.dumps(self.client.get(URL).json())
