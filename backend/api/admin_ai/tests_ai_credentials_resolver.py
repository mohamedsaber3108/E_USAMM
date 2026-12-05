"""P18 task 8: resolver order, hot rotation, fallback and no secret in repr. boto3 is mocked."""

import json
import os
from unittest import mock

from cryptography.fernet import Fernet
from django.test import TestCase, override_settings

from api.admin_ai.models import AIProviderCredential
from services import ai_credentials
from services.ai_service import BedrockClient

KEY_NAMES = ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY")
VAULT_SECRET = json.dumps({"access_key_id": "fake-vault-id", "secret_access_key": "fake-vault-secret"})


def _env(**extra):
    base = {k: v for k, v in os.environ.items() if k not in KEY_NAMES}
    base.update(extra)
    return base


class ResolverTests(TestCase):
    def setUp(self):
        key_patch = mock.patch.dict("os.environ", {"AI_CREDENTIALS_MASTER_KEY": Fernet.generate_key().decode()})
        key_patch.start()
        self.addCleanup(key_patch.stop)
        self.cred = AIProviderCredential(provider="bedrock", label="main", is_active=True)
        self.cred.set_secret(VAULT_SECRET)
        self.cred.save()

    def _build(self, client=None):
        client = client or BedrockClient()
        with mock.patch("boto3.client") as fake, mock.patch("boto3.Session"):
            c1 = client.client
            c2 = client.client
        return client, fake, c1, c2

    @override_settings(AI_VAULT_ENABLED=False)
    def test_flag_off_ignores_vault(self):
        with mock.patch.dict("os.environ", _env(AWS_ACCESS_KEY_ID="env-id", AWS_SECRET_ACCESS_KEY="env-sec"), clear=True):
            self.assertEqual(ai_credentials.resolve().source, "env")
            _, fake, _, _ = self._build()
        self.assertEqual(fake.call_args.kwargs["aws_access_key_id"], "env-id")

    @override_settings(AI_VAULT_ENABLED=True)
    def test_flag_on_uses_vault(self):
        with mock.patch.dict("os.environ", _env(AWS_ACCESS_KEY_ID="env-id", AWS_SECRET_ACCESS_KEY="env-sec"), clear=True):
            r = ai_credentials.resolve()
            self.assertEqual((r.source, r.credential_id, r.version), ("vault", self.cred.pk, 1))
            _, fake, _, _ = self._build()
        self.assertEqual(fake.call_args.kwargs["aws_access_key_id"], "fake-vault-id")
        self.assertEqual(fake.call_args.kwargs["aws_secret_access_key"], "fake-vault-secret")

    @override_settings(AI_VAULT_ENABLED=True)
    def test_version_bump_rebuilds_client_and_same_version_reuses(self):
        with mock.patch.dict("os.environ", _env(), clear=True):
            client, fake, c1, c2 = self._build()
            self.assertIs(c1, c2)
            self.assertEqual(fake.call_count, 1)
            self.cred.set_secret(json.dumps({"access_key_id": "fake-new-id", "secret_access_key": "fake-new-secret"}))
            self.cred.save()
            self.assertEqual(self.cred.version, 2)
            _, fake2, _, _ = self._build(client)
        self.assertEqual(fake2.call_count, 1)
        self.assertEqual(fake2.call_args.kwargs["aws_access_key_id"], "fake-new-id")

    @override_settings(AI_VAULT_ENABLED=True)
    def test_decrypt_failure_falls_back_with_one_warning(self):
        AIProviderCredential.objects.filter(pk=self.cred.pk).update(encrypted_secret="not-a-token")
        with mock.patch.dict("os.environ", _env(AWS_ACCESS_KEY_ID="env-id", AWS_SECRET_ACCESS_KEY="env-sec"), clear=True):
            with self.assertLogs("services.ai_credentials", level="WARNING") as logs:
                r = ai_credentials.resolve()
        self.assertEqual(r.source, "env")
        self.assertEqual(len(logs.output), 1)
        self.assertNotIn("fake-vault", logs.output[0])

    @override_settings(AI_VAULT_ENABLED=True)
    def test_master_key_missing_falls_back_to_default_chain(self):
        from services.secret_box import SecretBoxUnavailable

        with mock.patch.dict("os.environ", _env(), clear=True), mock.patch.object(
            AIProviderCredential, "get_secret", side_effect=SecretBoxUnavailable("x")
        ), mock.patch("boto3.Session"):
            with self.assertLogs("services.ai_credentials", level="WARNING"):
                r = ai_credentials.resolve()
        self.assertEqual(r.source, "default_chain")

    @override_settings(AI_VAULT_ENABLED=True)
    def test_repr_has_no_secret(self):
        with mock.patch.dict("os.environ", _env(AWS_ACCESS_KEY_ID="env-id", AWS_SECRET_ACCESS_KEY="env-sec"), clear=True):
            r = ai_credentials.resolve()
        text = repr(r) + str(r)
        for bad in ("fake-vault", "env-sec", "env-id", VAULT_SECRET, self.cred.encrypted_secret):
            self.assertNotIn(bad, text)

    @override_settings(AI_VAULT_ENABLED=False)
    def test_none_when_nothing_resolves(self):
        with mock.patch.dict("os.environ", _env(), clear=True), mock.patch("boto3.Session") as sess:
            sess.return_value.get_credentials.return_value = None
            self.assertEqual(ai_credentials.resolve().source, "none")
