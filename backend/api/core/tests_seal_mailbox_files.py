"""P06-S2-T10: seal_mailbox_file_secrets. Dry run by default, additive, round trip, no leaks."""
import json
import os
import tempfile
from io import StringIO
from pathlib import Path

from cryptography.fernet import Fernet
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings

from api.core.models import AdminAuditLog, GmailAccount
from services import secret_box

CANARY = "CANARY-refresh-token-0123456789"
GOOD = json.dumps({"client_id": "id", "client_secret": "cs", "refresh_token": CANARY})


class SealMailboxFileTests(TestCase):
    def setUp(self):
        old = os.environ.get(secret_box.ENV_NAME)
        os.environ[secret_box.ENV_NAME] = Fernet.generate_key().decode()
        self.addCleanup(lambda: os.environ.pop(secret_box.ENV_NAME, None) if old is None
                        else os.environ.__setitem__(secret_box.ENV_NAME, old))
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.base = Path(self.dir.name)
        ov = override_settings(BASE_DIR=self.base)
        ov.enable()
        self.addCleanup(ov.disable)

    def _box(self, name, content, provider="gmail_oauth", email="a@t.local"):
        if content is not None:
            (self.base / name).write_text(content, encoding="utf-8")
        return GmailAccount.objects.create(name=name, email=email, provider=provider, credentials_file=name)

    def _run(self, *args):
        out = StringIO()
        call_command("seal_mailbox_file_secrets", *args, stdout=out)
        return out.getvalue()

    def test_dry_run_writes_nothing(self):
        box = self._box("tok.json", GOOD)
        out = self._run()
        box.refresh_from_db()
        self.assertEqual(box.secret_ciphertext, "")
        self.assertIn("would_seal=1", out)
        self.assertIn("DRY RUN", out)
        self.assertFalse(AdminAuditLog.objects.exists())

    def test_apply_round_trip_audit_and_file_kept(self):
        box = self._box("tok.json", GOOD)
        out = self._run("--apply")
        box.refresh_from_db()
        self.assertEqual(json.loads(box.get_secret())["refresh_token"], CANARY)
        self.assertNotIn(CANARY, box.secret_ciphertext)
        self.assertTrue((self.base / "tok.json").exists())  # nothing is deleted
        row = AdminAuditLog.objects.get()
        self.assertEqual(row.changes["op"], "credential_set")
        self.assertNotIn(CANARY, json.dumps(row.changes))
        self.assertNotIn(CANARY, out)
        self.assertNotIn(CANARY, row.reason or "")

    def test_apply_twice_changes_nothing_the_second_time(self):
        self._box("tok.json", GOOD)
        self._run("--apply")
        first = GmailAccount.objects.get().secret_ciphertext
        self._run("--apply")
        self.assertEqual(GmailAccount.objects.get().secret_ciphertext, first)
        self.assertEqual(AdminAuditLog.objects.count(), 1)

    def test_unusable_files_are_skipped_not_sealed(self):
        self._box("cs.json", json.dumps({"installed": {"client_id": "x"}}), email="b@t.local")
        self._box("bad.json", "not json", email="c@t.local")
        self._box("empty.json", "  ", email="d@t.local")
        self._box("gone.json", None, email="e@t.local")
        self._box("smtp.json", GOOD, provider="smtp", email="f@t.local")
        out = self._run("--apply")
        self.assertFalse(GmailAccount.objects.exclude(secret_ciphertext="").exists())
        for reason in ("file_shape_not_usable", "file_not_json", "file_empty_or_too_long",
                       "file_missing", "provider_has_no_file_form"):
            self.assertIn(reason, out)

    def test_path_outside_backend_folder_is_refused(self):
        outside = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False)
        self.addCleanup(lambda: os.unlink(outside.name))
        outside.write(GOOD)
        outside.close()
        GmailAccount.objects.create(name="x", email="x@t.local", credentials_file=outside.name)
        GmailAccount.objects.create(name="y", email="y@t.local", credentials_file="../" + Path(outside.name).name)
        out = self._run("--apply")
        self.assertEqual(out.count("path_outside_backend"), 3)  # two mailbox lines plus the summary line
        self.assertFalse(GmailAccount.objects.exclude(secret_ciphertext="").exists())

    def test_existing_secret_is_never_overwritten(self):
        box = self._box("tok.json", GOOD)
        box.set_secret("already-there-0123456789")
        box.save()
        before = GmailAccount.objects.get().secret_ciphertext
        self._run("--apply")
        self.assertEqual(GmailAccount.objects.get().secret_ciphertext, before)

    def test_dry_run_without_key_says_so_and_never_says_would_seal(self):
        self._box("tok.json", GOOD)
        os.environ.pop(secret_box.ENV_NAME)
        out = self._run()
        self.assertIn("key_configured: no", out)
        self.assertIn("no_master_key=1", out)
        self.assertNotIn("would_seal", out)
        self.assertIn("key_configured: yes", self._with_key_run())

    def _with_key_run(self):
        os.environ[secret_box.ENV_NAME] = Fernet.generate_key().decode()
        return self._run()

    def test_round_trip_mismatch_skips_the_row_and_saves_nothing(self):
        from unittest import mock

        box = self._box("tok.json", GOOD)
        with mock.patch.object(GmailAccount, "get_secret", return_value="something else"):
            out = self._run("--apply")
        box.refresh_from_db()
        self.assertEqual(box.secret_ciphertext, "")
        self.assertIn("verify_failed=1", out)
        self.assertFalse(AdminAuditLog.objects.exists())

    def test_audit_fingerprint_has_no_file_text_tail(self):
        text = json.dumps({"client_id": "id", "client_secret": "cs", "refresh_token": "r" * 20 + "TAIL"})
        self._box("tok.json", text)
        self._run("--apply")
        fp = AdminAuditLog.objects.get().changes["fingerprint"]
        self.assertTrue(fp.startswith("#"))
        self.assertNotIn("}", fp)  # the stored fingerprint's tail is the file's last characters
        self.assertNotIn("...", fp)

    def test_recheck_after_apply_finds_nothing_left_to_seal(self):
        self._box("tok.json", GOOD)
        self._run("--apply")
        self.assertNotIn("would_seal", self._run())

    def test_apply_without_master_key_stops_and_changes_nothing(self):
        box = self._box("tok.json", GOOD)
        os.environ.pop(secret_box.ENV_NAME)
        with self.assertRaises(CommandError):
            self._run("--apply")
        box.refresh_from_db()
        self.assertEqual(box.secret_ciphertext, "")
