"""P18 task 9: credentials API. Own Fernet key, fake secrets, no network."""

import json
import os
from unittest import mock

from cryptography.fernet import Fernet
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from rest_framework.test import APIClient

from api.admin_ai.models import AIProviderCredential
from api.admin_ai.views_ai_control import CredentialWriteThrottle
from api.core.models import AdminAuditLog

User = get_user_model()
URL = "/api/v1/admin/ai-control/credentials/"
FAKE_KEY = "FAKE-api-key-0123456789-abcdef"
FAKE_KEY2 = "FAKE-api-key-ROTATED-9876543210"


def _no_network(*a, **k):
    raise AssertionError("network used")


class CredentialsApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.root = User.objects.create_superuser(email="root@t.local", password="pw12345!")
        cls.staff = User.objects.create_user(email="staff@t.local", password="pw12345!", is_staff=True)
        cls.learner = User.objects.create_user(email="l@t.local", password="pw12345!")

    def setUp(self):
        cache.clear()
        p = mock.patch.dict(os.environ, {"AI_CREDENTIALS_MASTER_KEY": Fernet.generate_key().decode()})
        p.start()
        self.addCleanup(p.stop)
        for target in ("socket.socket.connect", "socket.create_connection", "socket.getaddrinfo"):
            q = mock.patch(target, side_effect=_no_network)
            q.start()
            self.addCleanup(q.stop)
        self.c = APIClient()
        self.c.force_authenticate(self.root)

    def _create(self, **over):
        body = {
            "provider": "openai", "label": "main", "secret": {"api_key": FAKE_KEY}, "reason": "setup",
        }
        body.update(over)
        return self.c.post(URL, body, format="json")

    def test_non_superuser_forbidden_everywhere(self):
        cred = AIProviderCredential.objects.create(provider="openai", label="x")
        for user in (self.staff, self.learner, None):
            c = APIClient()
            if user:
                c.force_authenticate(user)
            self.assertIn(c.get(URL).status_code, (401, 403))
            for sub in ("", f"{cred.pk}/rotate/", f"{cred.pk}/deactivate/", f"{cred.pk}/test/"):
                resp = c.post(URL + sub, {"reason": "r", "secret": {"api_key": "k" * 20}}, format="json")
                self.assertIn(resp.status_code, (401, 403))
        self.assertEqual(AIProviderCredential.objects.count(), 1)
        self.assertEqual(AdminAuditLog.objects.count(), 0)

    def test_create_validates_audits_and_masks(self):
        resp = self._create()
        self.assertEqual(resp.status_code, 201, resp.content)
        body = resp.json()
        self.assertEqual(body["version"], 1)
        self.assertTrue(body["is_active"])
        self.assertTrue(body["fingerprint"].startswith("..."))
        self.assertNotIn(FAKE_KEY, resp.content.decode())
        self.assertNotIn("secret", body)
        cred = AIProviderCredential.objects.get()
        self.assertNotIn(FAKE_KEY, cred.encrypted_secret)
        self.assertEqual(json.loads(cred.get_secret()), {"api_key": FAKE_KEY})
        row = AdminAuditLog.objects.get()
        self.assertEqual(row.user_id, self.root.pk)
        self.assertEqual(row.reason, "setup")
        self.assertEqual(row.changes["op"], "create")
        self.assertEqual(row.changes["fingerprint"], cred.fingerprint)
        self.assertNotIn(FAKE_KEY, json.dumps(row.changes) + row.object_repr + (row.reason or ""))

    def test_create_rejects_bad_input_without_leaking(self):
        for over in (
            {"provider": "nope"},
            {"reason": ""},
            {"reason": None},
            {"label": ""},
            {"secret": {"api_key": FAKE_KEY, "extra": "x"}},
            {"secret": {}},
            {"secret": "not json " + FAKE_KEY},
            {"provider": "openai_compatible", "secret": {"api_key": FAKE_KEY, "base_url": "http://x.example/"}},
        ):
            resp = self._create(**over)
            self.assertEqual(resp.status_code, 400, (over, resp.content))
            self.assertNotIn(FAKE_KEY, resp.content.decode())
        self.assertEqual(AIProviderCredential.objects.count(), 0)
        self.assertEqual(AdminAuditLog.objects.count(), 0)

    def test_create_duplicate_label_conflicts(self):
        self.assertEqual(self._create().status_code, 201)
        self.assertEqual(self._create().status_code, 409)

    def test_vault_unavailable_is_503_without_detail(self):
        with mock.patch.dict(os.environ, {"AI_CREDENTIALS_MASTER_KEY": ""}):
            resp = self._create()
        self.assertEqual(resp.status_code, 503)
        self.assertNotIn("AI_CREDENTIALS_MASTER_KEY", resp.content.decode())
        self.assertEqual(AIProviderCredential.objects.count(), 0)

    def test_list_masks(self):
        self._create()
        resp = self.c.get(URL)
        self.assertEqual(resp.status_code, 200)
        text = resp.content.decode()
        self.assertNotIn(FAKE_KEY, text)
        self.assertNotIn("encrypted", text)
        item = resp.json()["results"][0]
        self.assertEqual(
            set(item),
            {"id", "provider", "label", "region", "fingerprint", "version", "is_active",
             "is_primary", "rotation_due_at", "last_tested_at", "last_test_ok", "status"},
        )

    def test_rotate_bumps_version_and_audits(self):
        pk = self._create().json()["id"]
        old = AIProviderCredential.objects.get(pk=pk).fingerprint
        resp = self.c.post(f"{URL}{pk}/rotate/", {"secret": {"api_key": FAKE_KEY2}, "reason": "leak"}, format="json")
        self.assertEqual(resp.status_code, 200, resp.content)
        self.assertEqual(resp.json()["version"], 2)
        self.assertNotEqual(resp.json()["fingerprint"], old)
        self.assertNotIn(FAKE_KEY2, resp.content.decode())
        cred = AIProviderCredential.objects.get(pk=pk)
        self.assertEqual(json.loads(cred.get_secret())["api_key"], FAKE_KEY2)
        row = AdminAuditLog.objects.filter(changes__op="rotate").get()
        self.assertEqual(row.changes["version"], 2)
        self.assertEqual(row.reason, "leak")
        self.assertNotIn(FAKE_KEY2, json.dumps(row.changes))

    def test_rotate_needs_reason_and_valid_secret(self):
        pk = self._create().json()["id"]
        r1 = self.c.post(f"{URL}{pk}/rotate/", {"secret": {"api_key": FAKE_KEY2}}, format="json")
        r2 = self.c.post(f"{URL}{pk}/rotate/", {"secret": {"wrong": FAKE_KEY2}, "reason": "x"}, format="json")
        self.assertEqual((r1.status_code, r2.status_code), (400, 400))
        self.assertNotIn(FAKE_KEY2, r2.content.decode())
        self.assertEqual(AIProviderCredential.objects.get(pk=pk).version, 1)
        self.assertEqual(self.c.post(f"{URL}9999/rotate/", {"reason": "x"}, format="json").status_code, 404)

    def test_deactivate(self):
        pk = self._create().json()["id"]
        self.assertEqual(self.c.post(f"{URL}{pk}/deactivate/", {}, format="json").status_code, 400)
        resp = self.c.post(f"{URL}{pk}/deactivate/", {"reason": "retired"}, format="json")
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(resp.json()["is_active"])
        self.assertFalse(AIProviderCredential.objects.get(pk=pk).is_active)
        self.assertEqual(AdminAuditLog.objects.filter(changes__op="deactivate").count(), 1)
        again = self.c.post(f"{URL}{pk}/deactivate/", {"reason": "retired"}, format="json")
        self.assertEqual(again.status_code, 409)

    def test_test_endpoint_validates_only_and_uses_no_network(self):
        pk = self._create().json()["id"]
        resp = self.c.post(f"{URL}{pk}/test/", {"reason": "check"}, format="json")  # sockets raise if used
        self.assertEqual(resp.status_code, 200, resp.content)
        body = resp.json()
        self.assertIsNone(body["ok"])
        self.assertIs(body["validated"], True)
        self.assertEqual(body["message"], "format valid, not connected")
        self.assertNotIn(FAKE_KEY, resp.content.decode())
        cred = AIProviderCredential.objects.get(pk=pk)
        self.assertTrue(cred.last_test_ok)
        self.assertIsNotNone(cred.last_tested_at)
        self.assertEqual(AdminAuditLog.objects.filter(changes__op="test").count(), 1)

    def test_test_endpoint_reports_undecryptable_secret(self):
        pk = self._create().json()["id"]
        with mock.patch.dict(os.environ, {"AI_CREDENTIALS_MASTER_KEY": Fernet.generate_key().decode()}):
            resp = self.c.post(f"{URL}{pk}/test/", {"reason": "check"}, format="json")
        self.assertEqual(resp.status_code, 200)
        self.assertIs(resp.json()["ok"], False)
        self.assertIs(resp.json()["validated"], False)
        self.assertFalse(AIProviderCredential.objects.get(pk=pk).last_test_ok)

    def test_writes_are_throttled_reads_are_not(self):
        with mock.patch.object(CredentialWriteThrottle, "THROTTLE_RATES", {"ai_credentials_write": "2/hour"}):
            codes = [self._create(label=f"l{i}").status_code for i in range(3)]
            self.assertEqual(codes, [201, 201, 429])
            self.assertEqual(self.c.get(URL).status_code, 200)

    # --- step-up gate (fails closed) ---

    def _write_calls(self, pk):
        return [
            ("create", lambda: self._create(label="su")),
            ("rotate", lambda: self.c.post(f"{URL}{pk}/rotate/", {"secret": {"api_key": FAKE_KEY2}, "reason": "r"}, format="json")),
            ("deactivate", lambda: self.c.post(f"{URL}{pk}/deactivate/", {"reason": "r"}, format="json")),
            ("test", lambda: self.c.post(f"{URL}{pk}/test/", {"reason": "r"}, format="json")),
        ]

    def test_step_up_required_refuses_every_write_and_changes_nothing(self):
        pk = self._create().json()["id"]
        audits = AdminAuditLog.objects.count()
        with self.settings(ADMIN_MFA_REQUIRED=True):
            for name, call in self._write_calls(pk):
                resp = call()
                self.assertEqual(resp.status_code, 403, name)
                self.assertNotIn(FAKE_KEY2, resp.content.decode())
            self.assertEqual(self.c.get(URL).status_code, 200)  # reads are not gated
        cred = AIProviderCredential.objects.get(pk=pk)
        self.assertEqual(cred.version, 1)
        self.assertTrue(cred.is_active)
        self.assertEqual(AIProviderCredential.objects.count(), 1)
        self.assertEqual(AdminAuditLog.objects.count(), audits)

    def test_step_up_off_allows_writes(self):
        pk = self._create().json()["id"]
        for flag in (False, None):  # None: setting present but empty
            with self.settings(ADMIN_MFA_REQUIRED=flag):
                self.assertEqual(self._create(label=f"o{flag}").status_code, 201)
                self.assertEqual(self.c.post(f"{URL}{pk}/test/", {"reason": "r"}, format="json").status_code, 200)

    def test_step_up_function_is_real_not_a_stub(self):
        from api.admin_ai.views_ai_control import step_up_ok
        from api.users import staff_mfa

        req = mock.Mock(user=self.root)
        with self.settings(ADMIN_MFA_REQUIRED=False):
            self.assertTrue(step_up_ok(req))
        with self.settings(ADMIN_MFA_REQUIRED=True):
            self.assertFalse(step_up_ok(req))  # never verified
            staff_mfa.mark_verified(self.root)
            self.assertTrue(step_up_ok(req))  # fresh check: stub would say False

    def test_flag_on_fresh_step_up_allows_writes_and_expiry_refuses(self):
        from datetime import timedelta

        from django.utils import timezone

        from api.users import staff_mfa
        from api.users.models import StaffStepUp

        with self.settings(ADMIN_MFA_REQUIRED=True):
            self.assertEqual(self._create().status_code, 403)
            staff_mfa.mark_verified(self.root)
            self.assertEqual(self._create().status_code, 201)
            StaffStepUp.objects.filter(user=self.root).update(
                verified_at=timezone.now() - timedelta(minutes=staff_mfa.STEP_UP_MINUTES + 1))
            self.assertEqual(self._create(label="late").status_code, 403)

    # --- test endpoint throttle ---

    def test_test_endpoint_has_own_throttle_scope(self):
        from api.admin_ai.views_ai_control import CredentialTestThrottle

        self.assertEqual(CredentialTestThrottle.scope, "ai_credentials_test")
        self.assertNotEqual(CredentialTestThrottle.scope, CredentialWriteThrottle.scope)
        from api.admin_ai.views_ai_control import CredentialTestView, CredentialRotateView

        self.assertIs(CredentialTestView.throttle_class, CredentialTestThrottle)
        self.assertIs(CredentialRotateView.throttle_class, CredentialWriteThrottle)

    def test_test_endpoint_throttled_separately_from_writes(self):
        from api.admin_ai.views_ai_control import CredentialTestThrottle

        pk = self._create().json()["id"]
        rates = {"ai_credentials_write": "100/hour", "ai_credentials_test": "2/hour"}
        with mock.patch.object(CredentialTestThrottle, "THROTTLE_RATES", rates):
            codes = [self.c.post(f"{URL}{pk}/test/", {"reason": "r"}, format="json").status_code for _ in range(3)]
            self.assertEqual(codes, [200, 200, 429])
            self.assertEqual(self._create(label="after").status_code, 201)  # write bucket untouched

    # --- audit object_repr ---

    def test_audit_object_repr_is_provider_slash_label_only(self):
        pk = self._create(label="main").json()["id"]
        self.c.post(f"{URL}{pk}/rotate/", {"secret": {"api_key": FAKE_KEY2}, "reason": "r"}, format="json")
        self.c.post(f"{URL}{pk}/test/", {"reason": "r"}, format="json")
        self.c.post(f"{URL}{pk}/deactivate/", {"reason": "r"}, format="json")
        rows = list(AdminAuditLog.objects.all())
        self.assertEqual(len(rows), 4)
        for row in rows:
            self.assertEqual(row.object_repr, "openai/main")

    # --- validate_secret: bad value inside the secret ---

    def test_validate_secret_errors_do_not_echo_bad_values(self):
        from services import ai_providers

        bad_url = "http://" + FAKE_KEY + ".example/"
        cases = [
            ("openai_compatible", {"api_key": FAKE_KEY, "base_url": bad_url}),
            ("openai_compatible", {"api_key": FAKE_KEY, "base_url": "https://u:" + FAKE_KEY + "@x.example/"}),
            ("openai_compatible", {"api_key": FAKE_KEY, "base_url": "https://x.example/?k=" + FAKE_KEY}),
            ("openai_compatible", {"api_key": FAKE_KEY, "base_url": "https://x.example:" + FAKE_KEY + "/"}),
            ("openai_compatible", {"api_key": FAKE_KEY, "base_url": "https://x.example/ " + FAKE_KEY}),
            ("azure_openai", {"api_key": FAKE_KEY, "endpoint": "https://" + FAKE_KEY + ".evil.example/", "deployment": "d"}),
            ("openai", {"api_key": 12345}),
            ("openai", {"api_key": "   "}),
            ("openai", {"api_key": FAKE_KEY, FAKE_KEY: "x"}),
            ("openai", {"api_key": "x" * 5000}),
            ("openai", "{bad json " + FAKE_KEY),
            ("openai", [FAKE_KEY]),
            ("nope-" + FAKE_KEY, {"api_key": FAKE_KEY}),
        ]
        for provider, data in cases:
            errors = ai_providers.validate_secret(provider, data)
            self.assertTrue(errors, (provider, data))
            text = " ".join(errors)
            self.assertNotIn(FAKE_KEY, text, (provider, errors))
            self.assertNotIn("x" * 50, text)

    def test_bad_value_in_secret_rejected_by_api_without_echo(self):
        resp = self._create(provider="openai_compatible",
                            secret={"api_key": FAKE_KEY, "base_url": "http://" + FAKE_KEY + ".example/"})
        self.assertEqual(resp.status_code, 400)
        self.assertNotIn(FAKE_KEY, resp.content.decode())
        self.assertEqual(AdminAuditLog.objects.count(), 0)

    def test_secrets_absent_from_logs(self):
        with self.assertLogs(level="DEBUG") as cm:
            import logging

            logging.getLogger("probe").debug("start")
            pk = self._create().json()["id"]
            self.c.post(f"{URL}{pk}/rotate/", {"secret": {"api_key": FAKE_KEY2}, "reason": "r"}, format="json")
            self.c.post(f"{URL}{pk}/test/", {"reason": "r"}, format="json")
            self._create(label="bad", secret={"api_key": FAKE_KEY, "zz": 1})
        joined = "\n".join(cm.output)
        self.assertNotIn(FAKE_KEY, joined)
        self.assertNotIn(FAKE_KEY2, joined)
