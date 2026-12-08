"""P20-A2-T2: mailbox model secrets. Encrypted, write-only, step-up, audited, alerted."""
import json
import logging
import re
from pathlib import Path

from cryptography.fernet import Fernet
from django.contrib.auth import get_user_model
from django.core import mail
from django.core.exceptions import ValidationError
from django.db import connection
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from api.core.models import AdminAuditLog, GmailAccount
from api.users import staff_mfa
from api.users.models import StaffStepUp
from services import secret_box

User = get_user_model()
SECRET = "CANARY-smtp-password-0123456789"
LIST_URL = "/api/v1/admin/mailboxes/"


def cred_url(pk):
    return f"/api/v1/admin/mailboxes/{pk}/credential/"


@override_settings(MAILBOX_ADMIN_API_ENABLED=True, EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class MailboxSecretTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.root = User.objects.create_superuser(email="root@t.local", password="pw12345!")
        cls.staff = User.objects.create_user(email="staff@t.local", password="pw12345!", is_staff=True)
        cls.box = GmailAccount.objects.create(name="Ops", email="ops@t.local", provider="smtp")

    def setUp(self):
        import os
        self._old = os.environ.get(secret_box.ENV_NAME)
        os.environ[secret_box.ENV_NAME] = Fernet.generate_key().decode()
        self.addCleanup(self._restore)
        self.client = APIClient()
        self.client.force_authenticate(self.root)

    def _restore(self):
        import os
        if self._old is None:
            os.environ.pop(secret_box.ENV_NAME, None)
        else:
            os.environ[secret_box.ENV_NAME] = self._old

    def _verify_mfa(self, user=None):
        # Real step-up record (per session). force_authenticate has no token,
        # so the session key is "" on both the write and the view's read.
        staff_mfa.mark_verified(user or self.root)

    def _post(self, **over):
        body = {"secret": SECRET, "reason": "new smtp password"}
        body.update(over)
        return self.client.post(cred_url(self.box.pk), body, format="json")

    # --- model ---
    def test_encrypted_at_rest(self):
        self._verify_mfa()
        self.assertEqual(self._post().status_code, 200)
        with connection.cursor() as cur:
            cur.execute("SELECT secret_ciphertext, secret_fingerprint FROM core_gmailaccount WHERE id=%s", [self.box.pk])
            ciphertext, fp = cur.fetchone()
        self.assertTrue(ciphertext)
        self.assertNotIn(SECRET, ciphertext)
        self.assertNotIn(SECRET, fp)
        self.box.refresh_from_db()
        self.assertEqual(self.box.get_secret(), SECRET)

    def test_fingerprint_stable_and_changes_with_secret(self):
        a = GmailAccount(name="a", email="a@t.local")
        b = GmailAccount(name="b", email="b@t.local")
        a.set_secret(SECRET)
        b.set_secret(SECRET)
        self.assertEqual(a.secret_fingerprint, b.secret_fingerprint)
        b.set_secret(SECRET + "x")
        self.assertNotEqual(a.secret_fingerprint, b.secret_fingerprint)

    def test_no_ciphertext_means_file_fallback(self):
        self.assertIsNone(self.box.get_secret())
        self.assertFalse(self.box.has_secret)

    def test_bad_secret_values_refused(self):
        for bad in (None, "", "   ", 123, "x" * (GmailAccount.MAX_SECRET_LEN + 1)):
            with self.assertRaises(ValidationError):
                GmailAccount().set_secret(bad)

    def test_missing_master_key_fails_closed(self):
        import os
        os.environ.pop(secret_box.ENV_NAME, None)
        self._verify_mfa()
        r = self._post()
        self.assertEqual(r.status_code, 503)
        self.box.refresh_from_db()
        self.assertEqual(self.box.secret_ciphertext, "")

    # --- API ---
    def test_secret_never_in_api_output(self):
        self._verify_mfa()
        r = self._post()
        listing = self.client.get(LIST_URL)
        for resp in (r, listing):
            text = json.dumps(resp.json())
            self.assertNotIn(SECRET, text)
            self.assertNotIn("ciphertext", text)
        item = listing.json()["results"][0]
        self.assertTrue(item["has_secret"])
        self.assertTrue(item["fingerprint"].startswith("..."))

    def test_secret_not_in_logs_audit_or_mail(self):
        self._verify_mfa()
        with self.assertLogs(level=logging.DEBUG) as logs:
            logging.getLogger("t").debug("start")
            with self.captureOnCommitCallbacks(execute=True):
                self.assertEqual(self._post().status_code, 200)
        self.assertNotIn(SECRET, "\n".join(logs.output))
        row = AdminAuditLog.objects.latest("id")
        self.assertNotIn(SECRET, json.dumps(row.changes) + row.object_repr + (row.reason or ""))
        self.assertEqual(len(mail.outbox), 1)
        self.assertNotIn(SECRET, mail.outbox[0].subject + mail.outbox[0].body)

    def test_step_up_required(self):
        r = self._post()  # no MFA state; ADMIN_MFA_REQUIRED is off but force=True applies
        self.assertEqual(r.status_code, 403)
        self.box.refresh_from_db()
        self.assertFalse(self.box.has_secret)
        self.assertEqual(AdminAuditLog.objects.count(), 0)

    def test_stale_step_up_refused(self):
        self._verify_mfa()
        StaffStepUp.objects.filter(user=self.root).update(
            verified_at=timezone.now() - timezone.timedelta(minutes=30))
        self.assertEqual(self._post().status_code, 403)

    def test_reason_required(self):
        self._verify_mfa()
        for bad in ("", "  ", None, "r" * 501):
            self.assertEqual(self._post(reason=bad).status_code, 400)
        self.box.refresh_from_db()
        self.assertFalse(self.box.has_secret)

    def test_non_superuser_refused(self):
        self._verify_mfa(self.staff)
        self.client.force_authenticate(self.staff)
        self.assertEqual(self._post().status_code, 403)
        self.assertEqual(self.client.get(LIST_URL).status_code, 403)
        self.box.refresh_from_db()
        self.assertFalse(self.box.has_secret)

    def test_anonymous_refused(self):
        self.client.force_authenticate(None)
        self.assertIn(self._post().status_code, (401, 403))

    def test_audit_row_and_alert(self):
        self._verify_mfa()
        with self.captureOnCommitCallbacks(execute=True):
            self._post()
        row = AdminAuditLog.objects.latest("id")
        self.assertEqual(row.model_name, "GmailAccount")
        self.assertEqual(row.reason, "new smtp password")
        self.assertEqual(row.changes["op"], "credential_set")
        self.assertEqual(row.changes["fingerprint"], GmailAccount.objects.get(pk=self.box.pk).secret_fingerprint)
        self.assertEqual(row.user, self.root)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("root@t.local", mail.outbox[0].body)
        with self.captureOnCommitCallbacks(execute=True):
            self._post(secret=SECRET + "2")
        self.assertEqual(AdminAuditLog.objects.latest("id").changes["op"], "credential_rotate")

    def test_audit_failure_rolls_back_secret(self):
        from unittest import mock
        self._verify_mfa()
        with mock.patch("services.mailbox_secrets.audit.record", side_effect=RuntimeError("x")):
            with self.assertRaises(RuntimeError):
                self._post()
        self.box.refresh_from_db()
        self.assertFalse(self.box.has_secret)

    @override_settings(MAILBOX_ADMIN_API_ENABLED=False)
    def test_flag_off_is_404(self):
        self._verify_mfa()
        self.assertEqual(self._post().status_code, 404)
        self.assertEqual(self.client.get(LIST_URL).status_code, 404)
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(LIST_URL).status_code, 401)

    def test_unknown_mailbox_404(self):
        self._verify_mfa()
        r = self.client.post(cred_url(99999), {"secret": SECRET, "reason": "x"}, format="json")
        self.assertEqual(r.status_code, 404)

    # --- Django admin and source ---
    def test_django_admin_form_has_no_secret_fields(self):
        from api.core.admin import GmailAccountAdmin
        from django.contrib import admin
        ma = GmailAccountAdmin(GmailAccount, admin.site)
        fields = [f for _, o in ma.get_fieldsets(None) for f in o["fields"]]
        self.assertNotIn("secret_ciphertext", fields)
        self.assertNotIn("secret_fingerprint", fields)

    def test_serializers_and_views_do_not_name_the_ciphertext(self):
        src = Path(__file__).with_name("views_mailbox.py").read_text()
        self.assertIsNone(re.search(r"secret_ciphertext|get_secret\(", src))


class MailboxMigrationAdditiveTests(TestCase):
    def test_migration_only_adds_fields(self):
        from django.db.migrations.loader import MigrationLoader
        mig = MigrationLoader(None, ignore_no_migrations=True).disk_migrations[("core", "0007_p20_mailbox_fields")]
        self.assertTrue(mig.operations)
        for op in mig.operations:
            self.assertEqual(type(op).__name__, "AddField")
            self.assertEqual(op.model_name, "gmailaccount")
            f = op.field
            self.assertTrue(f.null or f.has_default() or f.blank, op.name)

    def test_existing_row_keeps_defaults(self):
        box = GmailAccount.objects.create(name="old", email="old@t.local")
        box.refresh_from_db()
        self.assertEqual(box.provider, "gmail_oauth")
        self.assertEqual(box.secret_ciphertext, "")
        self.assertEqual(box.credentials_file, "gmail_credentials.json")
