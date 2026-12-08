"""P06 task 10: staff TOTP, recovery codes, step-up. Fixtures only.

TOTP tests need django-otp and skip without it. Recovery, step-up and
flag-off tests do not import it.
"""
import os
from datetime import timedelta
from unittest import mock, skipUnless

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.exceptions import APIException
from rest_framework.test import APIClient, APIRequestFactory

from . import staff_mfa
from .models import StaffMFAState, StaffRecoveryCode, StaffStepUp

User = get_user_model()
try:
    import django_otp  # noqa: F401
    OTP = True
except ImportError:  # local venv without django-otp: TOTP tests skip
    OTP = False


def _totp(device, pending=None):
    """Current code for a device. Its real key is sealed in StaffMFAState, not on the row."""
    from binascii import unhexlify

    from django_otp.oath import totp

    from services import secret_box
    state = StaffMFAState.objects.get(user=device.user)
    sealed = state.encrypted_totp_key if device.confirmed else state.encrypted_pending_key
    key = unhexlify(secret_box.decrypt(sealed))
    return "%06d" % totp(key, step=device.step, t0=device.t0, digits=device.digits)


def _req(user, sid=None):
    req = APIRequestFactory().post("/x/")
    req.user = user
    if sid is not None:
        req.auth = {"sid": sid}
    return req


PW = "pw12345!"
ENROL = "/api/v1/auth/staff-mfa/enrol/"


class StaffMFABase(TestCase):
    def setUp(self):
        from cryptography.fernet import Fernet
        patcher = mock.patch.dict(
            os.environ, {"AI_CREDENTIALS_MASTER_KEY": Fernet.generate_key().decode()})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.staff = User.objects.create_user(
            email="s@test.local", password=PW, is_staff=True)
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
        StaffStepUp.objects.filter(user=self.staff).update(
            verified_at=timezone.now() - timedelta(minutes=4, seconds=50))
        self.assertTrue(staff_mfa.require_recent_mfa(_req(self.staff)))
        StaffStepUp.objects.filter(user=self.staff).update(
            verified_at=timezone.now() - timedelta(minutes=5, seconds=10))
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
@override_settings(ADMIN_MFA_REQUIRED=True)
class TotpFlowTests(StaffMFABase):
    def _enrol(self):
        res = self.client.post(ENROL, {"password": PW}, format="json")
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.data["otpauth_uri"].startswith("otpauth://totp/"))
        return staff_mfa.get_device(self.staff, confirmed=False)

    def test_enrol_confirm_gives_recovery_codes(self):
        device = self._enrol()
        res = self.client.post("/api/v1/auth/staff-mfa/confirm/", {"code": _totp(device)}, format="json")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.data["recovery_codes"]), 10)
        self.assertTrue(staff_mfa.has_confirmed_device(self.staff))
        # Already enrolled: password alone is not enough, the device code is needed.
        again = self.client.post(ENROL, {"password": PW}, format="json")
        self.assertEqual((again.status_code, again.data["detail"]), (403, "invalid_code"))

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


def _actions():
    from api.core.models import AdminAuditLog
    return list(AdminAuditLog.objects.values_list("action", flat=True))


@override_settings(ADMIN_MFA_REQUIRED=True)
class RecoveryLockTests(StaffMFABase):
    """Brute-force lock on recovery codes. No django-otp needed."""

    def _fail(self, n):
        return [staff_mfa.verify_recovery_code(self.staff, "aaaa-bbbb-cccc") for _ in range(n)]

    def test_five_failures_lock_and_audit(self):
        codes = staff_mfa.issue_recovery_codes(self.staff)
        self._fail(5)
        state = StaffMFAState.objects.get(user=self.staff)
        self.assertGreater(state.locked_until, timezone.now())
        self.assertEqual(_actions().count("mfa_lock"), 1)
        self.assertEqual(_actions().count("mfa_verify_failure"), 5)
        with self.assertRaises(staff_mfa.MFALocked):
            staff_mfa.verify_recovery_code(self.staff, codes[0])

    def test_four_failures_do_not_lock(self):
        codes = staff_mfa.issue_recovery_codes(self.staff)
        self._fail(4)
        self.assertTrue(staff_mfa.verify_recovery_code(self.staff, codes[0]))
        self.assertEqual(StaffMFAState.objects.get(user=self.staff).failed_count, 0)

    def test_lock_expires(self):
        codes = staff_mfa.issue_recovery_codes(self.staff)
        self._fail(5)
        StaffMFAState.objects.filter(user=self.staff).update(
            locked_until=timezone.now() - timedelta(seconds=1))
        self.assertTrue(staff_mfa.verify_recovery_code(self.staff, codes[0]))

    def test_old_failures_leave_the_window(self):
        staff_mfa.issue_recovery_codes(self.staff)
        self._fail(4)
        StaffMFAState.objects.filter(user=self.staff).update(
            failed_window_start=timezone.now() - timedelta(minutes=16))
        self._fail(1)
        self.assertFalse(StaffMFAState.objects.get(user=self.staff).locked_until)

    def test_locked_user_gets_429_over_http(self):
        staff_mfa.issue_recovery_codes(self.staff)
        for _ in range(5):
            self.client.post("/api/v1/auth/staff-mfa/verify/", {"recovery_code": "x-y"}, format="json")
        res = self.client.post("/api/v1/auth/staff-mfa/verify/", {"recovery_code": "x-y"}, format="json")
        self.assertEqual(res.status_code, 429)

    def test_lock_is_per_user(self):
        other = User.objects.create_user(email="o2@test.local", password="pw12345!", is_staff=True)
        codes = staff_mfa.issue_recovery_codes(other)
        self._fail(5)
        self.assertTrue(staff_mfa.verify_recovery_code(other, codes[0]))

    def test_recovery_use_audited_and_low_warning(self):
        codes = staff_mfa.issue_recovery_codes(self.staff)
        for c in codes[:7]:
            self.client.post("/api/v1/auth/staff-mfa/verify/", {"recovery_code": c}, format="json")
        res = self.client.post(
            "/api/v1/auth/staff-mfa/verify/", {"recovery_code": codes[7]}, format="json")
        self.assertEqual(res.data["recovery_codes_left"], 2)
        self.assertTrue(res.data["low_recovery_codes"])
        self.assertEqual(_actions().count("mfa_recovery_use"), 8)


@override_settings(ADMIN_MFA_REQUIRED=True)
class RegenerateTests(StaffMFABase):
    def test_step_up_needed_even_with_flag_off(self):
        # force=True: no step-up recorded -> 403 (needs a device first)
        res = self.client.post("/api/v1/auth/staff-mfa/recovery-codes/regenerate/")
        self.assertEqual(res.status_code, 403)

    def test_learner_denied(self):
        learner = User.objects.create_user(email="l2@test.local", password="pw12345!")
        c = APIClient()
        c.force_authenticate(learner)
        self.assertEqual(
            c.post("/api/v1/auth/staff-mfa/recovery-codes/regenerate/").status_code, 403)


@skipUnless(OTP, "django-otp not installed")
@override_settings(ADMIN_MFA_REQUIRED=True)
class OtpAuditResetTests(StaffMFABase):
    def _enrolled(self):
        self.client.post(ENROL, {"password": PW}, format="json")
        device = staff_mfa.get_device(self.staff, confirmed=False)
        return self.client.post(
            "/api/v1/auth/staff-mfa/confirm/", {"code": _totp(device)},
            format="json").data["recovery_codes"]

    def test_totp_failures_lock(self):
        self._enrolled()
        for _ in range(5):
            self.client.post("/api/v1/auth/staff-mfa/verify/", {"code": "000000"}, format="json")
        res = self.client.post("/api/v1/auth/staff-mfa/verify/", {"code": "000000"}, format="json")
        self.assertEqual(res.status_code, 429)
        self.assertEqual(_actions().count("mfa_lock"), 1)

    def test_flow_writes_audit_rows(self):
        codes = self._enrolled()
        self.client.post("/api/v1/auth/staff-mfa/verify/", {"code": "000000"}, format="json")
        self.client.post("/api/v1/auth/staff-mfa/verify/", {"recovery_code": codes[0]}, format="json")
        got = set(_actions())
        for a in ("mfa_enrol", "mfa_confirm", "mfa_verify_failure", "mfa_recovery_use"):
            self.assertIn(a, got)

    def test_regenerate_with_step_up(self):
        old = self._enrolled()  # confirm marks verified just now
        res = self.client.post("/api/v1/auth/staff-mfa/recovery-codes/regenerate/")
        self.assertEqual(res.status_code, 200)
        self.assertFalse(staff_mfa.verify_recovery_code(self.staff, old[0]))
        self.assertIn("mfa_recovery_regenerate", _actions())
        StaffStepUp.objects.filter(user=self.staff).update(
            verified_at=timezone.now() - timedelta(minutes=6))
        self.assertEqual(
            self.client.post("/api/v1/auth/staff-mfa/recovery-codes/regenerate/").status_code, 403)

    def test_reset_command(self):
        from django.core.management import call_command
        from django.core.management.base import CommandError
        self._enrolled()
        with self.assertRaises(CommandError):
            call_command("reset_staff_mfa", email=self.staff.email, operator=" ")
        call_command("reset_staff_mfa", email=self.staff.email, operator="alice")
        self.assertFalse(staff_mfa.has_confirmed_device(self.staff))
        self.assertFalse(StaffRecoveryCode.objects.filter(user=self.staff).exists())
        from api.core.models import AdminAuditLog
        row = AdminAuditLog.objects.get(action="mfa_reset")
        self.assertEqual(row.changes["operator"], "alice")
        import getpass
        self.assertEqual(row.changes["os_user"], getpass.getuser())


class ResetCommandNoDeviceTests(StaffMFABase):
    def test_operator_required(self):
        from django.core.management import call_command
        from django.core.management.base import CommandError
        with self.assertRaises(CommandError):
            call_command("reset_staff_mfa", email=self.staff.email)


class EndpointsAlwaysOnTests(StaffMFABase):
    """Staff must be able to enrol while the flag is off, or it can never be turned on."""
    URLS = ("enrol", "confirm", "verify", "recovery-codes/regenerate")

    def test_not_404_with_flag_off_or_on(self):
        for flag in (False, True):
            with override_settings(ADMIN_MFA_REQUIRED=flag):
                for u in self.URLS:
                    res = self.client.post("/api/v1/auth/staff-mfa/%s/" % u, {"code": "000000"}, format="json")
                    self.assertNotEqual(res.status_code, 404, u)

    def test_status_endpoint(self):
        res = self.client.get("/api/v1/auth/staff-mfa/status/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["enrolled"], False)
        self.assertEqual(res.data["verified_recently"], False)
        self.assertEqual(res.data["required"], False)
        staff_mfa.mark_verified(self.staff)
        self.assertTrue(self.client.get("/api/v1/auth/staff-mfa/status/").data["verified_recently"])

    def test_status_denied_to_learner_and_anonymous(self):
        learner = User.objects.create_user(email="l@test.local", password="pw12345!")
        c = APIClient()
        self.assertIn(c.get("/api/v1/auth/staff-mfa/status/").status_code, (401, 403))
        c.force_authenticate(learner)
        self.assertEqual(c.get("/api/v1/auth/staff-mfa/status/").status_code, 403)

    def test_step_up_window_is_ten_minutes(self):
        staff_mfa.mark_verified(self.staff)
        StaffStepUp.objects.filter(user=self.staff).update(
            verified_at=timezone.now() - timedelta(minutes=9))
        self.assertTrue(staff_mfa.step_up_fresh(self.staff))
        StaffStepUp.objects.filter(user=self.staff).update(
            verified_at=timezone.now() - timedelta(minutes=11))
        self.assertFalse(staff_mfa.step_up_fresh(self.staff))


class ReadinessCommandTests(StaffMFABase):
    def _run(self):
        from io import StringIO

        from django.core.management import call_command
        out = StringIO()
        call_command("mfa_readiness", stdout=out)
        return out.getvalue()

    def test_not_ready_lists_missing_and_changes_nothing(self):
        before = (StaffMFAState.objects.count(), _actions())
        text = self._run()
        self.assertIn("Enrolled: 0", text)
        self.assertIn("Not enrolled: 1", text)
        self.assertIn("NOT READY", text)
        self.assertIn("s@test.local", text)
        self.assertEqual(before, (StaffMFAState.objects.count(), _actions()))

    @skipUnless(OTP, "django-otp not installed")
    def test_ready_when_all_enrolled(self):
        from django_otp.plugins.otp_totp.models import TOTPDevice
        TOTPDevice.objects.create(user=self.staff, name=staff_mfa.DEVICE_NAME, confirmed=True)
        User.objects.create_user(email="learner@test.local", password="pw12345!")  # not staff, ignored
        text = self._run()
        self.assertIn("Enrolled: 1", text)
        self.assertIn("READY: 100% enrolled.", text)
        self.assertNotIn("NOT READY", text)


class LockBeforeVerifyTests(StaffMFABase):
    def test_sixth_attempt_refused_right_after_fifth(self):
        codes = staff_mfa.issue_recovery_codes(self.staff)
        for _ in range(5):
            self.assertFalse(staff_mfa.verify_recovery_code(self.staff, "aaaa-bbbb-cccc"))
        # a valid code straight after the 5th failure must not get through
        with self.assertRaises(staff_mfa.MFALocked):
            staff_mfa.verify_recovery_code(self.staff, codes[0])
        self.assertEqual(recovery_unused(self.staff), 10)


def recovery_unused(user):
    return StaffRecoveryCode.objects.filter(user=user, used_at__isnull=True).count()
