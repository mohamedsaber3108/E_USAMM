"""P06 task 10: staff TOTP, recovery codes, step-up. Fixtures only.

TOTP tests need django-otp and skip without it. Recovery, step-up and
flag-off tests do not import it.
"""
from datetime import timedelta
from unittest import skipUnless

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.exceptions import APIException
from rest_framework.test import APIClient, APIRequestFactory

from . import staff_mfa
from .models import StaffMFAState, StaffRecoveryCode

User = get_user_model()
OTP = staff_mfa.otp_available()


def _totp(device):
    from django_otp.oath import totp
    return "%06d" % totp(device.bin_key, step=device.step, t0=device.t0, digits=device.digits)


def _req(user):
    req = APIRequestFactory().post("/x/")
    req.user = user
    return req


class StaffMFABase(TestCase):
    def setUp(self):
        self.staff = User.objects.create_user(
            email="s@test.local", password="pw12345!", is_staff=True)
        self.client = APIClient()
        self.client.force_authenticate(self.staff)


class RecoveryCodeTests(StaffMFABase):
    def test_codes_hashed_and_single_use(self):
        codes = staff_mfa.issue_recovery_codes(self.staff)
        self.assertEqual(len(codes), 10)
        self.assertFalse(StaffRecoveryCode.objects.filter(code_hash=codes[0]).exists())
        self.assertTrue(staff_mfa.verify_recovery_code(self.staff, codes[0]))
        self.assertFalse(staff_mfa.verify_recovery_code(self.staff, codes[0]))
        self.assertTrue(staff_mfa.verify_recovery_code(self.staff, codes[1]))

    def test_wrong_code_rejected(self):
        staff_mfa.issue_recovery_codes(self.staff)
        self.assertFalse(staff_mfa.verify_recovery_code(self.staff, "aaaa-bbbb-cccc"))

    def test_other_users_code_rejected(self):
        other = User.objects.create_user(email="o@test.local", password="pw12345!", is_staff=True)
        codes = staff_mfa.issue_recovery_codes(other)
        self.assertFalse(staff_mfa.verify_recovery_code(self.staff, codes[0]))


@override_settings(ADMIN_MFA_REQUIRED=True)
class StepUpTests(StaffMFABase):
    def test_no_verification_blocked(self):
        with self.assertRaises(APIException) as cm:
            staff_mfa.require_recent_mfa(_req(self.staff))
        self.assertEqual(cm.exception.status_code, 403)

    def test_recent_ok_and_expires_after_five_minutes(self):
        staff_mfa.mark_verified(self.staff)
        self.assertTrue(staff_mfa.require_recent_mfa(_req(self.staff)))
        StaffMFAState.objects.filter(user=self.staff).update(
            last_verified_at=timezone.now() - timedelta(minutes=4, seconds=50))
        self.assertTrue(staff_mfa.require_recent_mfa(_req(self.staff)))
        StaffMFAState.objects.filter(user=self.staff).update(
            last_verified_at=timezone.now() - timedelta(minutes=5, seconds=10))
        with self.assertRaises(APIException):
            staff_mfa.require_recent_mfa(_req(self.staff))

    def test_decorator(self):
        class V:
            @staff_mfa.requires_step_up()
            def post(self, request):
                return "ok"
        with self.assertRaises(APIException):
            V().post(_req(self.staff))
        staff_mfa.mark_verified(self.staff)
        self.assertEqual(V().post(_req(self.staff)), "ok")

    def test_recovery_code_counts_as_step_up(self):
        codes = staff_mfa.issue_recovery_codes(self.staff)
        staff_mfa.verify_recovery_code(self.staff, codes[0])
        self.assertTrue(staff_mfa.require_recent_mfa(_req(self.staff)))


class FlagOffTests(StaffMFABase):
    def test_default_is_off(self):
        self.assertFalse(staff_mfa.mfa_required())

    def test_step_up_is_noop_when_off(self):
        self.assertTrue(staff_mfa.require_recent_mfa(_req(self.staff)))
        self.assertFalse(StaffMFAState.objects.exists())


@skipUnless(OTP, "django-otp not installed")
class TotpFlowTests(StaffMFABase):
    def _enrol(self):
        res = self.client.post("/api/v1/auth/staff-mfa/enrol/")
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.data["otpauth_uri"].startswith("otpauth://totp/"))
        return staff_mfa.get_device(self.staff, confirmed=False)

    def test_enrol_confirm_gives_recovery_codes(self):
        device = self._enrol()
        res = self.client.post("/api/v1/auth/staff-mfa/confirm/", {"code": _totp(device)}, format="json")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.data["recovery_codes"]), 10)
        self.assertTrue(staff_mfa.has_confirmed_device(self.staff))
        again = self.client.post("/api/v1/auth/staff-mfa/enrol/")
        self.assertEqual(again.status_code, 409)

    def test_confirm_bad_code(self):
        self._enrol()
        res = self.client.post("/api/v1/auth/staff-mfa/confirm/", {"code": "000000"}, format="json")
        self.assertEqual(res.status_code, 400)
        self.assertFalse(staff_mfa.has_confirmed_device(self.staff))

    def test_verify_good_then_replay_blocked(self):
        device = self._enrol()
        self.client.post("/api/v1/auth/staff-mfa/confirm/", {"code": _totp(device)}, format="json")
        device = staff_mfa.get_device(self.staff, confirmed=True)
        code = _totp(device)
        device.last_t = -1
        device.save()
        ok = self.client.post("/api/v1/auth/staff-mfa/verify/", {"code": code}, format="json")
        self.assertEqual(ok.status_code, 200)
        replay = self.client.post("/api/v1/auth/staff-mfa/verify/", {"code": code}, format="json")
        self.assertEqual(replay.status_code, 400)

    def test_verify_bad_code(self):
        device = self._enrol()
        self.client.post("/api/v1/auth/staff-mfa/confirm/", {"code": _totp(device)}, format="json")
        res = self.client.post("/api/v1/auth/staff-mfa/verify/", {"code": "123456"}, format="json")
        self.assertEqual(res.status_code, 400)

    def test_verify_with_recovery_code_once(self):
        device = self._enrol()
        codes = self.client.post(
            "/api/v1/auth/staff-mfa/confirm/", {"code": _totp(device)}, format="json").data["recovery_codes"]
        first = self.client.post("/api/v1/auth/staff-mfa/verify/", {"recovery_code": codes[0]}, format="json")
        second = self.client.post("/api/v1/auth/staff-mfa/verify/", {"recovery_code": codes[0]}, format="json")
        self.assertEqual((first.status_code, second.status_code), (200, 400))

    def test_learner_denied(self):
        learner = User.objects.create_user(email="l@test.local", password="pw12345!")
        c = APIClient()
        c.force_authenticate(learner)
        self.assertEqual(c.post("/api/v1/auth/staff-mfa/enrol/").status_code, 403)


@skipUnless(not OTP, "only meaningful without django-otp")
class NoBackendTests(StaffMFABase):
    def test_endpoint_503_without_package(self):
        self.assertEqual(self.client.post("/api/v1/auth/staff-mfa/enrol/").status_code, 503)
