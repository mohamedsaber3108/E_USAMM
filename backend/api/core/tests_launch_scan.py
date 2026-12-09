"""P18-S2-T30, T39, T40: static scan, go_live_preflight command, LAUNCH_STATE.md coverage."""

import tempfile
from io import StringIO
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase, TestCase

from api.admin_ai.launch_state import LAUNCH_FLAGS
from api.core.launch_scan import scan_text, scan_tree

# Built from parts so this file itself never holds a full match.
FAKE_MODEL = '"anthropic.' + 'claude-3-sonnet-20240229-v1:0"'
FAKE_AWS = "AK" + "IA" + "ABCDEFGHIJKLMNOP"


class StaticScanTests(SimpleTestCase):
    def rules(self, text):
        return {f[0] for f in scan_text("x.py", text)}

    def test_hardcoded_model_id_is_found(self):
        self.assertEqual(self.rules("MODEL = " + FAKE_MODEL), {"model_list"})

    def test_key_pattern_is_found(self):
        self.assertEqual(self.rules('k = "%s"' % FAKE_AWS), {"secret"})

    def test_print_of_env_value_is_found(self):
        self.assertEqual(self.rules('print("k", os.environ["SECRET_KEY"])'), {"print_env"})
        self.assertEqual(self.rules("logger.info(settings.STRIPE_API_KEY)"), {"print_env"})

    def test_clean_lines_pass(self):
        self.assertEqual(self.rules('print("hello")\nkey = os.environ.get("X")'), set())

    def test_findings_never_hold_the_matched_text(self):
        for finding in scan_text("x.py", 'k = "%s"' % FAKE_AWS):
            self.assertNotIn(FAKE_AWS, repr(finding))

    def test_planted_word_in_a_tree_is_found_and_tests_are_skipped(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "svc.py").write_text("M = " + FAKE_MODEL + "\n")
            (root / "tests_svc.py").write_text("M = " + FAKE_MODEL + "\n")
            found = scan_tree(root)
        self.assertEqual([(f[0], f[1], f[2]) for f in found], [("model_list", "svc.py", 1)])

    def test_shipped_backend_is_clean(self):
        self.assertEqual(scan_tree(Path(settings.BASE_DIR)), [])


class PreflightTests(TestCase):
    def run_cmd(self, *args):
        out = StringIO()
        try:
            call_command("go_live_preflight", *args, stdout=out)
            failed = False
        except CommandError:
            failed = True
        return out.getvalue(), failed

    def test_unknown_flag_fails(self):
        text, failed = self.run_cmd("--flag", "NOPE_FLAG")
        self.assertTrue(failed)
        self.assertIn("FAIL NOPE_FLAG", text)

    def test_one_known_flag_prints_pass_or_fail(self):
        text, _ = self.run_cmd("--flag", "PAYMENTS_ENABLED")
        self.assertRegex(text, r"(?m)^(PASS|FAIL) PAYMENTS_ENABLED now=")

    def test_full_run_lists_checks_and_marks_untestable_unknown(self):
        text, _ = self.run_cmd()
        for needle in ("migrations", "env:SECRET_KEY", "UNKNOWN ses", "UNKNOWN ai_vault_reachable", "owner_actions_open"):
            self.assertIn(needle, text)

    def test_no_secret_value_is_printed(self):
        secret = "canary-secret-value-do-not-print"
        with mock.patch.dict("os.environ", {"AI_CREDENTIALS_MASTER_KEY": secret, "SECRET_KEY": secret}):
            text, _ = self.run_cmd("--scan")
        self.assertNotIn(secret, text)
        self.assertIn("PASS env:AI_CREDENTIALS_MASTER_KEY", text)

    def test_blocked_by_owner_action_is_shown(self):
        text, _ = self.run_cmd("--flag", "AI_VAULT_ENABLED")
        if text.startswith("FAIL"):
            self.assertIn("blocked_by=OA-07", text)


class LaunchStateDocTests(SimpleTestCase):
    def test_every_launch_flag_is_listed_in_the_doc(self):
        doc = (Path(settings.BASE_DIR).parent / "docs" / "LAUNCH_STATE.md").read_text(encoding="utf-8")
        missing = [name for name, _k, _t in LAUNCH_FLAGS if f"`{name}`" not in doc]
        self.assertEqual(missing, [])
