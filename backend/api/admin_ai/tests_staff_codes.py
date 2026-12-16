"""AR12a: staff error messages carry a stable "code" and keep the English text."""

import json
import os

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from rest_framework.test import APIClient

from api.admin_ai import staff_codes

User = get_user_model()
BASE = "/api/v1/admin/"


class StaffCodeHelperTests(SimpleTestCase):
    def test_exact_pattern_and_unknown(self):
        self.assertEqual(staff_codes.code_for("Not found."), "common.not_found")
        self.assertEqual(staff_codes.code_for("label is required, 80 characters or fewer."), "ai.label_required")
        self.assertEqual(staff_codes.code_for("Unknown analytics type: x"), "admin_ai.analytics_type_unknown")
        self.assertIsNone(staff_codes.code_for("something new"))
        self.assertEqual(staff_codes.code_for({"a": 1}, "d"), "d")

    def test_with_code_keeps_text_and_existing_code(self):
        self.assertEqual(
            staff_codes.with_code({"detail": "Not found."}),
            {"detail": "Not found.", "code": "common.not_found"},
        )
        self.assertEqual(staff_codes.with_code({"detail": "Not found.", "code": "x"})["code"], "x")

    def test_every_code_has_english_and_arabic_text(self):
        root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "frontend", "src", "i18n", "modules"))
        en_path = os.path.join(root, "ar12a.en.json")
        if not os.path.exists(en_path):
            self.skipTest("frontend files not present")
        with open(en_path, encoding="utf-8") as f:
            en = json.load(f)["adminErrors"]
        with open(os.path.join(root, "ar12a.ar.json"), encoding="utf-8") as f:
            ar = json.load(f)["adminErrors"]
        codes = set(staff_codes.EXACT.values()) | {c for _, c in staff_codes.PATTERNS} | {staff_codes.FALLBACK}
        self.assertEqual(sorted(c for c in codes if c not in en), [])
        self.assertEqual(sorted(c for c in codes if c not in ar), [])


class StaffCodeViewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.root = User.objects.create_superuser(email="root@t.local", password="pw12345!")

    def setUp(self):
        self.c = APIClient()
        self.c.force_authenticate(self.root)

    def test_ai_switches_scope_invalid(self):
        r = self.c.post(f"{BASE}ai-control/switches/", {"scope": "nope", "enabled": True, "reason": "test"}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.json()["code"], "ai.scope_invalid")
        self.assertEqual(r.json()["detail"], 'scope must be "global" or a known task.')

    def test_ai_credentials_create_unknown_provider(self):
        r = self.c.post(f"{BASE}ai-control/credentials/", {"provider": "zzz", "label": "x", "secret": "s"}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertIn("code", r.json())
        self.assertIn("detail", r.json())

    def test_backup_status_kind_invalid(self):
        r = self.c.post(f"{BASE}backup-status/", {"kind": "bad"}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.json(), {"detail": "kind must be backup or restore_test.", "code": "ops.backup_kind_invalid"})

    def test_modules_unknown_key(self):
        r = self.c.post(f"{BASE}feature-flags/", {"key": "no-such-module", "enabled": True, "reason": "test"}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.json()["code"], "ops.module_unknown")

    def test_user_not_found_and_self_modify(self):
        r = self.c.patch(f"{BASE}users/999999/", {}, format="json")
        self.assertEqual(r.status_code, 404)
        self.assertEqual(r.json(), {"error": "User not found", "code": "admin_ai.user_not_found"})
        r = self.c.patch(f"{BASE}users/{self.root.pk}/", {}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.json()["code"], "admin_ai.self_modify")

    def test_chat_message_required(self):
        r = self.c.post(f"{BASE}chat/", {}, format="json")
        if r.status_code == 400:
            self.assertEqual(r.json()["code"], "admin_ai.message_required")
        else:
            self.assertEqual(r.json()["code"], "admin_ai.operator_disabled")

    def test_approvals_status_filter_and_not_found(self):
        r = self.c.get(f"{BASE}approvals/?status=bad")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.json(), {"detail": "status must be pending, decided or all.", "code": "ops.status_filter_invalid"})
        r = self.c.post(f"{BASE}approvals/999999/decide/", {"approve": True}, format="json")
        self.assertEqual(r.status_code, 404)
        self.assertEqual(r.json(), {"detail": "Not found.", "code": "common.not_found"})
