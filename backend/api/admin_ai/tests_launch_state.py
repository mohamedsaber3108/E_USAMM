"""P18-S2-T28: launch-state API. Super admin only, names and PASS or FAIL only."""

from unittest import mock

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

User = get_user_model()
URL = "/api/v1/admin/launch-state/"
KEY_VALUE = "canary-master-key-value-do-not-leak"


def rows(resp):
    return {r["name"]: r for r in resp.json()["flags"]}


class LaunchStateTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.root = User.objects.create_superuser(email="root@t.local", password="pw12345!")
        cls.staff = User.objects.create_user(email="staff@t.local", password="pw12345!", is_staff=True)
        cls.user = User.objects.create_user(email="u@t.local", password="pw12345!")

    def get(self, who):
        c = APIClient()
        if who:
            c.force_authenticate(who)
        return c.get(URL)

    def test_only_super_admin(self):
        self.assertIn(self.get(None).status_code, (401, 403))
        self.assertEqual(self.get(self.user).status_code, 403)
        self.assertEqual(self.get(self.staff).status_code, 403)
        self.assertEqual(self.get(self.root).status_code, 200)

    @override_settings(AI_VAULT_ENABLED=False, ORIGIN_CHECK_MODE="log", PAYMENTS_ENABLED=False)
    def test_flags_off_gives_fail_rows_and_payments_off_passes(self):
        r = rows(self.get(self.root))
        self.assertFalse(r["AI_VAULT_ENABLED"]["ok"])
        self.assertEqual(r["AI_VAULT_ENABLED"]["state"], "off")
        self.assertFalse(r["ORIGIN_CHECK_MODE"]["ok"])
        self.assertEqual(r["ORIGIN_CHECK_MODE"]["state"], "log")
        self.assertTrue(r["PAYMENTS_ENABLED"]["ok"])

    @override_settings(AI_VAULT_ENABLED=True, ORIGIN_CHECK_MODE="enforce", PAYMENTS_ENABLED=True)
    def test_flags_on_gives_pass_rows_and_payments_on_fails(self):
        r = rows(self.get(self.root))
        self.assertTrue(r["AI_VAULT_ENABLED"]["ok"])
        self.assertTrue(r["ORIGIN_CHECK_MODE"]["ok"])
        self.assertFalse(r["PAYMENTS_ENABLED"]["ok"])

    def test_master_key_only_set_or_missing_never_the_value(self):
        with mock.patch.dict("os.environ", {"AI_CREDENTIALS_MASTER_KEY": KEY_VALUE}):
            resp = self.get(self.root)
        self.assertEqual(rows(resp)["AI_CREDENTIALS_MASTER_KEY"]["state"], "set")
        self.assertNotIn(KEY_VALUE, resp.content.decode())
        with mock.patch.dict("os.environ", {"AI_CREDENTIALS_MASTER_KEY": ""}):
            self.assertEqual(rows(self.get(self.root))["AI_CREDENTIALS_MASTER_KEY"]["state"], "missing")

    def test_every_listed_name_exists_in_code(self):
        from pathlib import Path

        from api.admin_ai.flags import DEFAULTS
        from api.admin_ai.launch_state import LAUNCH_FLAGS

        backend = Path(__file__).resolve().parents[2]
        base = (backend / "config" / "settings" / "base.py").read_text()
        secret_box = (backend / "services" / "secret_box.py").read_text()
        for name, kind, _target in LAUNCH_FLAGS:
            if kind == "flag":
                self.assertIn(name, DEFAULTS, name)
            elif kind == "key":
                self.assertIn(name, secret_box, name)
            else:
                self.assertRegex(base, r"(?m)^%s\s*=" % name, name)

    def test_entitlements_row_follows_db_flag(self):
        from api.admin_ai.models import FeatureFlag

        self.assertEqual(rows(self.get(self.root))["entitlements.enforce"]["state"], "off")
        FeatureFlag.objects.create(key="entitlements.enforce", enabled=True, rollout_pct=100)
        row = rows(self.get(self.root))["entitlements.enforce"]
        self.assertEqual(row["state"], "on")
        self.assertTrue(row["ok"])

    def test_missing_setting_shows_unset_not_off(self):
        from django.test.utils import override_settings as ovr

        with ovr():
            del settings.JOURNEY_V2_ENABLED
            row = rows(self.get(self.root))["JOURNEY_V2_ENABLED"]
        self.assertEqual(row["state"], "unset")
        self.assertFalse(row["ok"])

    def test_rows_carry_owner_action_and_last_change(self):
        from api.admin_ai.models import FeatureFlag

        r = rows(self.get(self.root))
        self.assertEqual(r["AI_VAULT_ENABLED"]["owner_action"], "OA-07")
        self.assertIsNone(r["JOURNEY_V2_ENABLED"]["owner_action"])
        self.assertIsNone(r["entitlements.enforce"]["last_change"])
        FeatureFlag.objects.create(key="entitlements.enforce", enabled=True, rollout_pct=100)
        self.assertIsNotNone(rows(self.get(self.root))["entitlements.enforce"]["last_change"])

    def test_counts_match_rows(self):
        data = self.get(self.root).json()
        self.assertEqual(data["total"], len(data["flags"]))
        self.assertEqual(data["passed"], sum(r["ok"] for r in data["flags"]))
