"""P18-S2-T02: check_ai_vault fails without a key, prints counts only. T04: the TOTP column."""

import json
from io import StringIO
from unittest import mock

from cryptography.fernet import Fernet
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings

from api.admin_ai.models import AIProviderCredential

SECRET = "CANARYvaultSecret1234"


class CheckAIVaultTests(TestCase):
    def _run(self):
        out = StringIO()
        call_command("check_ai_vault", stdout=out)
        return out.getvalue()

    def test_fails_without_master_key(self):
        with mock.patch.dict("os.environ", {"AI_CREDENTIALS_MASTER_KEY": ""}):
            with self.assertRaises(CommandError) as ctx:
                self._run()
        self.assertIn("FAIL", str(ctx.exception))

    def test_fails_with_invalid_key(self):
        with mock.patch.dict("os.environ", {"AI_CREDENTIALS_MASTER_KEY": "not-a-key"}):
            with self.assertRaises(CommandError):
                self._run()

    @override_settings(AI_VAULT_ENABLED=False)
    def test_passes_with_counts_only_flag_off(self):
        with mock.patch.dict("os.environ", {"AI_CREDENTIALS_MASTER_KEY": Fernet.generate_key().decode()}):
            cred = AIProviderCredential(provider="bedrock", label="a", is_active=True)
            cred.set_secret(json.dumps({"access_key_id": SECRET, "secret_access_key": SECRET}))
            cred.save()
            out = self._run()
        self.assertIn("PASS check_ai_vault credentials=1 active=1 undecryptable=0 AI_VAULT_ENABLED=off", out)
        self.assertNotIn(SECRET, out)

    @override_settings(AI_VAULT_ENABLED=True)
    def test_reports_flag_on(self):
        with mock.patch.dict("os.environ", {"AI_CREDENTIALS_MASTER_KEY": Fernet.generate_key().decode()}):
            self.assertIn("AI_VAULT_ENABLED=on", self._run())

    def test_fails_when_a_secret_cannot_be_decrypted(self):
        with mock.patch.dict("os.environ", {"AI_CREDENTIALS_MASTER_KEY": Fernet.generate_key().decode()}):
            cred = AIProviderCredential(provider="bedrock", label="a", is_active=True)
            cred.set_secret(json.dumps({"access_key_id": SECRET, "secret_access_key": SECRET}))
            cred.save()
        with mock.patch.dict("os.environ", {"AI_CREDENTIALS_MASTER_KEY": Fernet.generate_key().decode()}):
            with self.assertRaises(CommandError) as ctx:
                self._run()
        self.assertIn("undecryptable=1", str(ctx.exception))
        self.assertNotIn(SECRET, str(ctx.exception))


class StaffTotpColumnTests(TestCase):
    def test_new_column_defaults_to_empty(self):
        from api.users.models import StaffMFAState, User

        user = User.objects.create_user(email="mfa-col@example.com", password="x-Pass-12345")
        state = StaffMFAState.objects.create(user=user)
        state.refresh_from_db()
        self.assertEqual(state.encrypted_totp_key, "")
