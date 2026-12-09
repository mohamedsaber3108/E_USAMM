"""P18-S2-T03: reencrypt_ai_vault. Test keys only."""

import json
from io import StringIO
from unittest import mock

from cryptography.fernet import Fernet
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase

from api.admin_ai.models import AIProviderCredential
from api.core.models import AdminAuditLog

SECRET = "CANARYreencryptSecret987"
OLD = Fernet.generate_key().decode()
NEW = Fernet.generate_key().decode()


class ReencryptTests(TestCase):
    def setUp(self):
        with mock.patch.dict("os.environ", {"AI_CREDENTIALS_MASTER_KEY": OLD}):
            cred = AIProviderCredential(provider="bedrock", label="a", is_active=True)
            cred.set_secret(json.dumps({"access_key_id": SECRET, "secret_access_key": SECRET}))
            cred.save()
        self.cred = cred
        self.before = cred.encrypted_secret

    def _run(self, *args, new=NEW):
        out = StringIO()
        env = {"AI_CREDENTIALS_MASTER_KEY": new, "TEST_OLD_KEY": OLD}
        with mock.patch.dict("os.environ", env):
            call_command("reencrypt_ai_vault", "--old-key-env=TEST_OLD_KEY", *args, stdout=out)
        return out.getvalue()

    def test_dry_run_changes_nothing(self):
        out = self._run()
        self.assertIn("DRY-RUN to_change=1", out)
        self.assertNotIn(SECRET, out)
        self.cred.refresh_from_db()
        self.assertEqual(self.cred.encrypted_secret, self.before)
        self.assertEqual(AdminAuditLog.objects.filter(model_name="AIProviderCredential").count(), 0)

    def test_confirm_reencrypts_audits_and_is_idempotent(self):
        out = self._run("--confirm")
        self.assertIn("APPLIED to_change=1", out)
        self.assertNotIn(SECRET, out)
        self.cred.refresh_from_db()
        self.assertNotEqual(self.cred.encrypted_secret, self.before)
        with mock.patch.dict("os.environ", {"AI_CREDENTIALS_MASTER_KEY": NEW}):
            self.assertIn(SECRET, self.cred.get_secret())
        log = AdminAuditLog.objects.get(model_name="AIProviderCredential")
        self.assertEqual(log.changes["op"], "reencrypt")
        self.assertNotIn(SECRET, json.dumps(log.changes))
        self.assertIn("to_change=0 already_current=1", self._run("--confirm"))

    def test_wrong_old_key_fails_and_keeps_row(self):
        with mock.patch.dict(
            "os.environ",
            {"AI_CREDENTIALS_MASTER_KEY": NEW, "TEST_OLD_KEY": Fernet.generate_key().decode()},
        ):
            with self.assertRaises(CommandError) as ctx:
                call_command("reencrypt_ai_vault", "--old-key-env=TEST_OLD_KEY", "--confirm")
        self.assertIn("failed=1", str(ctx.exception))
        self.cred.refresh_from_db()
        self.assertEqual(self.cred.encrypted_secret, self.before)

    def test_missing_old_key_env_fails(self):
        with mock.patch.dict("os.environ", {"AI_CREDENTIALS_MASTER_KEY": NEW}):
            with self.assertRaises(CommandError):
                call_command("reencrypt_ai_vault", "--old-key-env=NO_SUCH_ENV_NAME")


class AdminMaskedTests(TestCase):
    def test_admin_is_read_only_and_hides_secret(self):
        from django.contrib import admin

        ma = admin.site._registry[AIProviderCredential]
        self.assertFalse(ma.has_add_permission(None))
        self.assertFalse(ma.has_change_permission(None))
        self.assertFalse(ma.has_delete_permission(None))
        self.assertIn("encrypted_secret", ma.exclude)
        self.assertNotIn("encrypted_secret", ma.list_display)
