"""P18 ADR-P18-005: provider registry, vault validation, resolver for non-Bedrock providers. Fake secrets only."""

import json
import os
from unittest import mock

from cryptography.fernet import Fernet
from django.core.exceptions import ValidationError
from django.test import SimpleTestCase, TestCase, override_settings

from api.admin_ai.models import AIProviderCredential, AITaskRoute
from services import ai_credentials, ai_providers

GOOD = {
    "bedrock": {"access_key_id": "fake-id", "secret_access_key": "fake-secret"},
    "openai": {"api_key": "fake-key"},
    "anthropic": {"api_key": "fake-key"},
    "google_gemini": {"api_key": "fake-key"},
    "azure_openai": {"api_key": "fake-key", "endpoint": "https://example.openai.azure.com", "deployment": "d1"},
    "openai_compatible": {"api_key": "fake-key", "base_url": "https://llm.example.com/v1"},
}


class RegistryTests(SimpleTestCase):
    def test_every_provider_has_good_sample(self):
        self.assertEqual(set(GOOD), set(ai_providers.PROVIDERS))

    def test_good_dict_and_json_pass(self):
        for name, data in GOOD.items():
            self.assertEqual(ai_providers.validate_secret(name, data), [], name)
            self.assertEqual(ai_providers.validate_secret(name, json.dumps(data)), [], name)

    def test_unknown_provider(self):
        self.assertTrue(ai_providers.validate_secret("nope", {"api_key": "x"}))

    def test_bad_json_and_shape(self):
        self.assertTrue(ai_providers.validate_secret("openai", "{not json"))
        self.assertTrue(ai_providers.validate_secret("openai", "[1]"))

    def test_missing_unknown_empty_and_long(self):
        for name, data in GOOD.items():
            for key in data:
                bad = {k: v for k, v in data.items() if k != key}
                self.assertTrue(ai_providers.validate_secret(name, bad), (name, key))
                self.assertTrue(ai_providers.validate_secret(name, {**data, key: "  "}), (name, key))
            self.assertTrue(ai_providers.validate_secret(name, {**data, "extra": "x"}), name)
        self.assertTrue(ai_providers.validate_secret("openai", {"api_key": "k" * 5000}))

    def test_urls_must_be_https_without_credentials(self):
        base = GOOD["openai_compatible"]
        for url in ("http://llm.example.com", "ftp://x.com", "https://", "https://u:p@x.com", "llm.example.com"):
            self.assertTrue(ai_providers.validate_secret("openai_compatible", {**base, "base_url": url}), url)
        az = GOOD["azure_openai"]
        self.assertTrue(ai_providers.validate_secret("azure_openai", {**az, "endpoint": "http://x.com"}))

    def test_errors_do_not_echo_values(self):
        errors = ai_providers.validate_secret("openai", {"api_key": "SECRETVALUE", "SECRETKEYNAME" * 10: "SECRETVALUE"})
        self.assertNotIn("SECRETVALUE", " ".join(errors))


class UrlRuleTests(SimpleTestCase):
    def _compat(self, url):
        return ai_providers.validate_secret("openai_compatible", {"api_key": "k", "base_url": url})

    def _azure(self, url):
        return ai_providers.validate_secret("azure_openai", {"api_key": "k", "endpoint": url, "deployment": "d"})

    def test_blocked_hosts(self):
        meta = str(ai_providers._METADATA_IP)
        for host in (
            "localhost", "a.localhost", "svc.internal", "x.local", "metadata", "metadata.google.internal",
            "127.0.0.1", "10.0.0.5", "172.16.0.1", "192.168.1.1", meta, "0.0.0.0", "240.0.0.1", "224.0.0.1",
            "[::1]", "[fe80::1]", "[fc00::1]", "[ff02::1]", "[::ffff:10.0.0.1]", "LOCALHOST",
        ):
            self.assertTrue(self._compat(f"https://{host}/v1"), host)
        self.assertTrue(self._compat(f"https://{meta}:443/"))

    def test_obfuscated_and_wrapped_hosts_blocked(self):
        for host in (
            "127.1", "2130706433", "0x7f000001", "017700000001", "0x7f.1", "127.0.0.1.", "localhost.",
            "a.localhost.", "[::1]", "[::ffff:127.0.0.1]", "[64:ff9b::7f00:1]", "100.64.0.1", "100.127.255.254",
            "1.2.3", "0177.0.0.1", "[::ffff:7f00:1]",
        ):
            self.assertTrue(self._compat(f"https://{host}/v1"), host)

    def test_public_hosts_pass(self):
        self.assertEqual(self._compat("https://llm.example.com./v1"), [])
        self.assertEqual(self._compat("https://[2606:4700:4700::1111]/v1"), [])
        self.assertEqual(self._compat("https://llm.example.com/v1"), [])
        self.assertEqual(self._compat("https://llm.example.com:443/v1"), [])
        self.assertEqual(self._compat("https://8.8.8.8/v1"), [])

    def test_port_query_fragment_userinfo_whitespace(self):
        for url in (
            "https://llm.example.com:8443/v1", "https://llm.example.com:22", "https://llm.example.com/v1?a=1",
            "https://llm.example.com/v1#f", "https://u@llm.example.com", " https://llm.example.com",
            "https://llm.example.com/a b", "https://llm.example.com/\x00", "https://llm.example.com/\n",
        ):
            self.assertTrue(self._compat(url), repr(url))

    def test_azure_allow_list(self):
        self.assertEqual(self._azure("https://my-res.openai.azure.com"), [])
        for url in (
            "https://evil.example.com", "https://openai.azure.com.evil.com", "https://.openai.azure.com",
            "https://evilopenai.azure.com", "https://my-res.openai.azure.com:8443", "https://10.0.0.1",
        ):
            self.assertTrue(self._azure(url), url)

    def test_unknown_key_errors_hide_names(self):
        errors = ai_providers.validate_secret("openai", {"api_key": "k", "SECRETNAME1": "v", "SECRETNAME2": "v"})
        self.assertEqual(errors, ["unknown key (count 2)"])


class VaultProviderTests(TestCase):
    def setUp(self):
        patch = mock.patch.dict(os.environ, {"AI_CREDENTIALS_MASTER_KEY": Fernet.generate_key().decode()})
        patch.start()
        self.addCleanup(patch.stop)
        ai_credentials._warned.clear()

    def test_set_secret_accepts_each_provider(self):
        for name, data in GOOD.items():
            c = AIProviderCredential(provider=name, label=name)
            c.set_secret(data)
            c.save()
            self.assertEqual(json.loads(c.get_secret()), data)

    def test_set_secret_rejects_bad_and_changes_nothing(self):
        c = AIProviderCredential(provider="openai", label="x")
        with self.assertRaises(ValidationError):
            c.set_secret({"api_key": "k", "extra": "v"})
        with self.assertRaises(ValidationError):
            AIProviderCredential(provider="nope", label="x").set_secret({"api_key": "k"})
        self.assertEqual(c.encrypted_secret, "")

    def test_clean_rejects_unknown_provider(self):
        with self.assertRaises(ValidationError):
            AIProviderCredential(provider="nope", label="x").full_clean()
        AIProviderCredential(provider="openai", label="x").full_clean()

    def test_route_rejects_unknown_provider(self):
        with self.assertRaises(ValidationError):
            AITaskRoute(task="t2", provider="nope", model_id="m").full_clean()
        AITaskRoute(task="t3", provider="openai", model_id="m").full_clean()

    @override_settings(AI_VAULT_ENABLED=True)
    def test_secret_for_checks_active_version_and_deleted(self):
        c = AIProviderCredential(provider="openai", label="main", is_active=True)
        c.set_secret(GOOD["openai"])
        c.save()
        r = ai_credentials.resolve(provider="openai")
        c.set_secret({"api_key": "fake-key-2"})
        c.save()
        self.assertIsNone(ai_credentials.secret_for(r))  # version moved on
        r2 = ai_credentials.resolve(provider="openai")
        c.is_active = False
        c.save()
        self.assertIsNone(ai_credentials.secret_for(r2))
        c.delete()
        self.assertIsNone(ai_credentials.secret_for(r2))

    def test_route_has_provider_default(self):
        self.assertEqual(AITaskRoute.objects.create(task="t", model_id="m").provider, "bedrock")

    @override_settings(AI_VAULT_ENABLED=True)
    def test_resolve_openai_without_row_is_none_even_with_aws_env(self):
        env = {"AWS_ACCESS_KEY_ID": "env-id", "AWS_SECRET_ACCESS_KEY": "env-sec"}
        with mock.patch.dict(os.environ, env):
            self.assertEqual(ai_credentials.resolve(provider="openai").source, "none")

    @override_settings(AI_VAULT_ENABLED=True)
    def test_resolve_openai_with_row(self):
        c = AIProviderCredential(provider="openai", label="main", is_active=True)
        c.set_secret(GOOD["openai"])
        c.save()
        r = ai_credentials.resolve(provider="openai")
        self.assertEqual((r.source, r.credential_id, r.version), ("vault", c.pk, 1))
        self.assertEqual(ai_credentials.secret_for(r), GOOD["openai"])
        self.assertNotIn("fake-key", repr(r))
        c.is_active = False
        c.save()
        self.assertEqual(ai_credentials.resolve(provider="openai").source, "none")

    @override_settings(AI_VAULT_ENABLED=False)
    def test_resolve_other_flag_off_is_none(self):
        c = AIProviderCredential(provider="openai", label="main", is_active=True)
        c.set_secret(GOOD["openai"])
        c.save()
        self.assertEqual(ai_credentials.resolve(provider="openai").source, "none")
