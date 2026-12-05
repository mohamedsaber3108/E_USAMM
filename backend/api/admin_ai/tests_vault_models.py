import os
from unittest import mock

from cryptography.fernet import Fernet
from django.test import TestCase

from api.admin_ai.models import AIBudget, AIProviderCredential, AITaskRoute
from services.secret_box import ENV_NAME, SecretBoxUnavailable

PLAIN = "unit-test-secret-value-1234567890"


class VaultModelTests(TestCase):
    def _env(self):
        return mock.patch.dict(os.environ, {ENV_NAME: Fernet.generate_key().decode()})

    def test_round_trip_and_not_plain_in_db(self):
        with self._env():
            c = AIProviderCredential(provider="bedrock", label="main")
            c.set_secret(PLAIN)
            c.save()
            c.refresh_from_db()
            self.assertNotIn(PLAIN, c.encrypted_secret)
            self.assertEqual(c.get_secret(), PLAIN)
            self.assertTrue(c.fingerprint.startswith("..." + PLAIN[-4:] + "#"))

    def test_rotation_bumps_version(self):
        with self._env():
            c = AIProviderCredential(provider="bedrock", label="main")
            c.set_secret(PLAIN)
            self.assertEqual(c.version, 1)
            self.assertIsNone(c.rotated_at)
            c.set_secret(PLAIN + "x")
            self.assertEqual(c.version, 2)
            self.assertIsNotNone(c.rotated_at)

    def test_str_and_repr_exclude_secret(self):
        with self._env():
            c = AIProviderCredential(provider="bedrock", label="main")
            c.set_secret(PLAIN)
            for text in (str(c), repr(c)):
                self.assertNotIn(PLAIN, text)
                self.assertNotIn(c.encrypted_secret, text)

    def test_missing_master_key_raises_and_changes_nothing(self):
        env = {k: v for k, v in os.environ.items() if k != ENV_NAME}
        with mock.patch.dict(os.environ, env, clear=True):
            c = AIProviderCredential(provider="bedrock", label="main")
            with self.assertRaises(SecretBoxUnavailable):
                c.set_secret(PLAIN)
            self.assertEqual(c.encrypted_secret, "")

    def test_route_and_budget_defaults(self):
        r = AITaskRoute.objects.create(task="coach", model_id="m1")
        self.assertEqual(r.fallback, [])
        self.assertTrue(r.enabled)
        b = AIBudget.objects.create(scope="global", period="daily")
        self.assertEqual(b.alert_pct, 80)
        self.assertIsNone(b.max_usd)
