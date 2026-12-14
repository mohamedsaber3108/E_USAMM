"""P18-S2-T06: encrypt_staff_totp_keys command. Needs django-otp, skips without it."""
import os
from io import StringIO
from unittest import mock, skipUnless

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase

from api.core.models import AdminAuditLog

from . import staff_mfa
from .management.commands.encrypt_staff_totp_keys import Command
from .models import StaffMFAState

User = get_user_model()
try:
    import django_otp  # noqa: F401
    OTP = True
except ImportError:
    OTP = False


def _code(device, hexkey):
    from binascii import unhexlify

    from django_otp.oath import totp
    return "%06d" % totp(unhexlify(hexkey), step=device.step, t0=device.t0,
                         digits=device.digits)


@skipUnless(OTP, "django-otp not installed")
class EncryptStaffTotpKeysTests(TestCase):
    def setUp(self):
        from cryptography.fernet import Fernet
        patcher = mock.patch.dict(
            os.environ, {"AI_CREDENTIALS_MASTER_KEY": Fernet.generate_key().decode()})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.user = User.objects.create_user(
            email="legacy@test.local", password="pw12345!", is_staff=True)
        self.plain = staff_mfa.default_key()
        self.model = staff_mfa._device_model()
        self.device = self.model.objects.create(
            user=self.user, name=staff_mfa.DEVICE_NAME, confirmed=True, key=self.plain)

    def _run(self, *args):
        out = StringIO()
        call_command("encrypt_staff_totp_keys", *args, stdout=out)
        return out.getvalue()

    def _key(self, pk=None):
        return self.model.objects.get(pk=pk or self.device.pk).key

    def _state(self, field="encrypted_totp_key"):
        state = StaffMFAState.objects.filter(user=self.user).first()
        return getattr(state, field) if state else ""

    def test_dry_run_writes_nothing(self):
        out = self._run()
        self.assertIn("to_encrypt=1", out)
        self.assertIn("key_configured=yes", out)
        self.assertEqual(self._key(), self.plain)
        self.assertEqual(self._state(), "")
        self.assertFalse(AdminAuditLog.objects.filter(action="mfa_key_seal").exists())

    def test_apply_encrypts_audits_and_second_apply_is_noop(self):
        self._run("--apply")
        sealed = self._state()
        self.assertTrue(sealed)
        self.assertNotEqual(self._key(), self.plain)
        self.assertEqual(AdminAuditLog.objects.filter(action="mfa_key_seal").count(), 1)
        out = self._run("--apply")
        self.assertIn("sealed=0", out)
        self.assertIn("already_sealed=1", out)
        self.assertEqual(self._state(), sealed)
        self.assertEqual(AdminAuditLog.objects.filter(action="mfa_key_seal").count(), 1)

    def test_no_fallback_plain_row_fails_until_sealed(self):
        code = _code(self.device, self.plain)
        self.assertFalse(staff_mfa.verify_totp(self.user, code))
        self._run("--apply")
        device = self.model.objects.get(pk=self.device.pk)
        device.last_t = -1
        device.save()
        self.assertTrue(staff_mfa.verify_totp(self.user, code))

    def test_pending_device_is_sealed_in_pending_field(self):
        self.device.delete()
        pending_key = staff_mfa.default_key()
        pending = self.model.objects.create(
            user=self.user, name=staff_mfa.DEVICE_NAME, confirmed=False, key=pending_key)
        self._run("--apply")
        self.assertTrue(self._state("encrypted_pending_key"))
        self.assertEqual(self._state("encrypted_totp_key"), "")
        self.assertNotEqual(self._key(pending.pk), pending_key)

    def test_second_confirmed_device_is_skipped_and_counted(self):
        other = self.model.objects.create(
            user=self.user, name=staff_mfa.DEVICE_NAME, confirmed=True,
            key=staff_mfa.default_key())
        other_key = other.key
        out = self._run("--apply")
        self.assertIn("skipped_extra_device=1", out)
        self.assertEqual(self._key(other.pk), other_key)

    def test_empty_key_is_counted(self):
        self.model.objects.filter(pk=self.device.pk).update(key="")
        out = self._run("--apply")
        self.assertIn("empty_key=1", out)
        self.assertEqual(self._state(), "")

    def test_missing_master_key_writes_nothing(self):
        with mock.patch.dict(os.environ):
            os.environ.pop("AI_CREDENTIALS_MASTER_KEY")
            self.assertIn("key_configured=no", self._run())
            with self.assertRaises(CommandError):
                self._run("--apply")
        self.assertEqual(self._key(), self.plain)
        self.assertEqual(self._state(), "")

    def test_round_trip_failure_aborts_row(self):
        with mock.patch("services.secret_box.decrypt", return_value="different"):
            with self.assertRaises(CommandError):
                self._run("--apply")
        self.assertEqual(self._key(), self.plain)
        self.assertEqual(self._state(), "")
        self.assertFalse(AdminAuditLog.objects.filter(action="mfa_key_seal").exists())

    def test_row_sealed_between_read_and_lock_is_not_overwritten(self):
        # Simulates start_enrolment/confirm sealing the row after we listed it.
        StaffMFAState.objects.update_or_create(
            user=self.user, defaults={"encrypted_totp_key": "sealed-by-other"})
        self.assertEqual(Command()._seal_row(self.device.pk, True), "already_sealed")
        self.assertEqual(self._state(), "sealed-by-other")
        self.assertEqual(self._key(), self.plain)

    def test_no_secret_in_output(self):
        for args in ((), ("--apply",), ("--apply",)):
            out = self._run(*args)
            self.assertNotIn(self.plain, out)
            self.assertNotIn(self._state() or "x-none", out)
