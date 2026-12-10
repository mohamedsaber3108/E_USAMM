"""P18-S2-T06: encrypt_staff_totp_keys command. Needs django-otp, skips without it."""
import os
from io import StringIO
from unittest import mock, skipUnless

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase

from . import staff_mfa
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
        staff_mfa._device_model().objects.create(
            user=self.user, name=staff_mfa.DEVICE_NAME, confirmed=True, key=self.plain)

    def _run(self, *args):
        out = StringIO()
        call_command("encrypt_staff_totp_keys", *args, stdout=out)
        return out.getvalue()

    def _device(self):
        return staff_mfa.get_device(self.user, confirmed=True)

    def _sealed(self):
        state = StaffMFAState.objects.filter(user=self.user).first()
        return state.encrypted_totp_key if state else ""

    def test_dry_run_writes_nothing(self):
        out = self._run()
        self.assertIn("to_encrypt=1", out)
        self.assertEqual(self._device().key, self.plain)
        self.assertEqual(self._sealed(), "")

    def test_apply_encrypts_and_second_apply_is_noop(self):
        self._run("--apply")
        sealed = self._sealed()
        self.assertTrue(sealed)
        self.assertNotEqual(self._device().key, self.plain)
        out = self._run("--apply")
        self.assertIn("to_encrypt=0", out)
        self.assertIn("already_encrypted=1", out)
        self.assertEqual(self._sealed(), sealed)

    def test_verify_works_before_and_after(self):
        device = self._device()
        self.assertTrue(staff_mfa.verify_totp(self.user, _code(device, self.plain)))
        self._run("--apply")
        device = self._device()
        device.last_t = -1
        device.save()
        self.assertTrue(staff_mfa.verify_totp(self.user, _code(device, self.plain)))

    def test_no_secret_in_output(self):
        for args in ((), ("--apply",), ("--apply",)):
            out = self._run(*args)
            self.assertNotIn(self.plain, out)
            self.assertNotIn(self._sealed() or "x-none", out)
