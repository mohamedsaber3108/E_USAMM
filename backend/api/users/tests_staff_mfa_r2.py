"""PR 336 round 2: sealed TOTP key, per-session step-up, re-auth to enrol."""
import importlib
import json
import os
from base64 import b32decode
from datetime import timedelta
from unittest import mock, skipUnless
from urllib.parse import parse_qs, urlparse

from django.apps import apps as django_apps
from django.test import override_settings
from django.utils import timezone
from rest_framework.exceptions import APIException
from rest_framework.test import APIClient

from services import secret_box

from . import staff_mfa
from .models import StaffMFAState, StaffStepUp
from .tests_staff_mfa import ENROL, OTP, PW, StaffMFABase, User, _actions, _req, _totp

CONFIRM = "/api/v1/auth/staff-mfa/confirm/"
VERIFY = "/api/v1/auth/staff-mfa/verify/"
REGEN = "/api/v1/auth/staff-mfa/recovery-codes/regenerate/"


def _uri_key_hex(uri):
    secret = parse_qs(urlparse(uri).query)["secret"][0]
    return b32decode(secret + "=" * (-len(secret) % 8)).hex()


@skipUnless(OTP, "django-otp not installed")
@override_settings(ADMIN_MFA_REQUIRED=True)
class SealedKeyTests(StaffMFABase):
    def _enrol_and_confirm(self):
        uri = self.client.post(ENROL, {"password": PW}, format="json").data["otpauth_uri"]
        pending = staff_mfa.get_device(self.staff, confirmed=False)
        res = self.client.post(CONFIRM, {"code": _totp(pending)}, format="json")
        self.assertEqual(res.status_code, 200)
        return uri, res

    def test_key_is_not_in_the_device_row(self):
        uri = self.client.post(ENROL, {"password": PW}, format="json").data["otpauth_uri"]
        real = _uri_key_hex(uri)
        device = staff_mfa.get_device(self.staff, confirmed=False)
        self.assertNotEqual(device.key, real)
        state = StaffMFAState.objects.get(user=self.staff)
        self.assertNotIn(real, state.encrypted_pending_key)
        self.assertEqual(secret_box.decrypt(state.encrypted_pending_key), real)

    def test_confirm_moves_key_and_never_returns_it(self):
        uri, res = self._enrol_and_confirm()
        real = _uri_key_hex(uri)
        state = StaffMFAState.objects.get(user=self.staff)
        self.assertEqual(state.encrypted_pending_key, "")
        self.assertEqual(secret_box.decrypt(state.encrypted_totp_key), real)
        self.assertNotEqual(staff_mfa.get_device(self.staff, confirmed=True).key, real)
        for response in (res, self.client.get("/api/v1/auth/staff-mfa/status/")):
            self.assertNotIn(real, json.dumps(response.data))
            self.assertNotIn("otpauth", json.dumps(response.data))
        # The sealed key still verifies.
        device = staff_mfa.get_device(self.staff, confirmed=True)
        device.last_t = -1
        device.save()
        ok = self.client.post(VERIFY, {"code": _totp(device)}, format="json")
        self.assertEqual(ok.status_code, 200)
        # Checking a code must not write the plain key back to the row.
        self.assertNotEqual(staff_mfa.get_device(self.staff, confirmed=True).key, real)

    def test_no_master_key_fails_closed_and_stores_nothing(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("AI_CREDENTIALS_MASTER_KEY")
            res = self.client.post(ENROL, {"password": PW}, format="json")
        self.assertEqual(res.status_code, 503)
        self.assertIsNone(staff_mfa.get_device(self.staff))

    def test_migration_seals_and_unseals_existing_rows(self):
        from django_otp.plugins.otp_totp.models import TOTPDevice
        migration = importlib.import_module("api.users.migrations.0016_encrypt_staff_totp_keys")
        done = TOTPDevice.objects.create(user=self.staff, name=staff_mfa.DEVICE_NAME, confirmed=True)
        other = User.objects.create_user(email="p@test.local", password=PW, is_staff=True)
        pend = TOTPDevice.objects.create(user=other, name=staff_mfa.DEVICE_NAME, confirmed=False)
        keys = {done.pk: done.key, pend.pk: pend.key}

        migration.seal_keys(django_apps, None)
        migration.seal_keys(django_apps, None)  # re-run changes nothing
        done.refresh_from_db()
        pend.refresh_from_db()
        self.assertNotEqual(done.key, keys[done.pk])
        self.assertNotEqual(pend.key, keys[pend.pk])
        self.assertEqual(
            secret_box.decrypt(StaffMFAState.objects.get(user=self.staff).encrypted_totp_key),
            keys[done.pk])
        self.assertEqual(
            secret_box.decrypt(StaffMFAState.objects.get(user=other).encrypted_pending_key),
            keys[pend.pk])
        self.assertTrue(staff_mfa.verify_totp(self.staff, _totp(done)))  # works after sealing

        migration.unseal_keys(django_apps, None)
        done.refresh_from_db()
        pend.refresh_from_db()
        self.assertEqual((done.key, pend.key), (keys[done.pk], keys[pend.pk]))
        self.assertEqual(StaffMFAState.objects.get(user=self.staff).encrypted_totp_key, "")

    def test_migration_without_devices_needs_no_master_key(self):
        migration = importlib.import_module("api.users.migrations.0016_encrypt_staff_totp_keys")
        os.environ.pop("AI_CREDENTIALS_MASTER_KEY")
        migration.seal_keys(django_apps, None)  # no device, no error

    def test_migration_with_devices_and_no_master_key_stops(self):
        from django_otp.plugins.otp_totp.models import TOTPDevice
        migration = importlib.import_module("api.users.migrations.0016_encrypt_staff_totp_keys")
        TOTPDevice.objects.create(user=self.staff, name=staff_mfa.DEVICE_NAME, confirmed=True)
        os.environ.pop("AI_CREDENTIALS_MASTER_KEY")
        with self.assertRaises(RuntimeError):
            migration.seal_keys(django_apps, None)


@override_settings(ADMIN_MFA_REQUIRED=True)
class SessionStepUpTests(StaffMFABase):
    def test_other_session_of_same_user_is_not_elevated(self):
        a, b = _req(self.staff, sid="aaa"), _req(self.staff, sid="bbb")
        staff_mfa.mark_verified(self.staff, a)
        self.assertTrue(staff_mfa.require_recent_mfa(a))
        with self.assertRaises(APIException):
            staff_mfa.require_recent_mfa(b)
        self.assertTrue(staff_mfa.step_up_fresh(self.staff, a))
        self.assertFalse(staff_mfa.step_up_fresh(self.staff, b))

    def test_each_session_keeps_its_own_time(self):
        a, b = _req(self.staff, sid="aaa"), _req(self.staff, sid="bbb")
        staff_mfa.mark_verified(self.staff, a)
        staff_mfa.mark_verified(self.staff, b)
        StaffStepUp.objects.filter(session_key="aaa").update(
            verified_at=timezone.now() - timedelta(minutes=30))
        with self.assertRaises(APIException):
            staff_mfa.require_recent_mfa(a)
        self.assertTrue(staff_mfa.require_recent_mfa(b))

    def test_over_http_recovery_code_elevates_only_its_own_session(self):
        codes = staff_mfa.issue_recovery_codes(self.staff)
        _make_device(self.staff)
        one, two = APIClient(), APIClient()
        one.force_authenticate(self.staff, token={"sid": "s1"})
        two.force_authenticate(self.staff, token={"sid": "s2"})
        self.assertEqual(two.post(REGEN).status_code, 403)
        self.assertEqual(one.post(REGEN).status_code, 403)
        self.assertEqual(
            one.post(VERIFY, {"recovery_code": codes[0]}, format="json").status_code, 200)
        self.assertTrue(one.get("/api/v1/auth/staff-mfa/status/").data["verified_recently"])
        self.assertFalse(two.get("/api/v1/auth/staff-mfa/status/").data["verified_recently"])
        self.assertEqual(two.post(REGEN).status_code, 403)
        self.assertEqual(one.post(REGEN).status_code, 200)

    def test_new_sign_in_carries_a_session_id_that_survives_refresh(self):
        from api.core.tokens import SID_CLAIM, issue_refresh_token, session_key
        r1, r2 = issue_refresh_token(self.staff), issue_refresh_token(self.staff)
        self.assertTrue(r1[SID_CLAIM])
        self.assertNotEqual(r1[SID_CLAIM], r2[SID_CLAIM])
        access = r1.access_token
        self.assertEqual(access[SID_CLAIM], r1[SID_CLAIM])
        self.assertEqual(session_key(mock.Mock(auth=access)), r1[SID_CLAIM])


def _make_device(user, confirmed=True):
    from django_otp.plugins.otp_totp.models import TOTPDevice
    return TOTPDevice.objects.create(user=user, name=staff_mfa.DEVICE_NAME, confirmed=confirmed)


@skipUnless(OTP, "django-otp not installed")
@override_settings(ADMIN_MFA_REQUIRED=True)
class EnrolReauthTests(StaffMFABase):
    def _enrolled(self):
        self.client.post(ENROL, {"password": PW}, format="json")
        device = staff_mfa.get_device(self.staff, confirmed=False)
        self.client.post(CONFIRM, {"code": _totp(device)}, format="json")
        return staff_mfa.get_device(self.staff, confirmed=True)

    def test_first_enrolment_needs_the_password(self):
        for body in ({}, {"password": ""}, {"password": "wrong-password"}):
            res = self.client.post(ENROL, body, format="json")
            self.assertEqual((res.status_code, res.data["detail"]), (403, "invalid_password"))
        self.assertIsNone(staff_mfa.get_device(self.staff))
        self.assertEqual(_actions().count("mfa_verify_failure"), 3)
        self.assertNotIn("mfa_enrol", _actions())

    def test_password_attempts_are_rate_limited(self):
        for _ in range(5):
            self.client.post(ENROL, {"password": "nope"}, format="json")
        res = self.client.post(ENROL, {"password": PW}, format="json")  # right password, locked
        self.assertEqual(res.status_code, 429)
        self.assertIn("mfa_lock", _actions())
        self.assertIsNone(staff_mfa.get_device(self.staff))

    def test_good_enrolment_is_audited(self):
        self.assertEqual(self.client.post(ENROL, {"password": PW}, format="json").status_code, 200)
        from api.core.models import AdminAuditLog
        row = AdminAuditLog.objects.get(action="mfa_enrol")
        self.assertEqual((row.changes["reauth"], row.changes["replacing"]), (True, False))

    def test_existing_device_needs_its_code_even_with_password(self):
        device = self._enrolled()
        sealed = StaffMFAState.objects.get(user=self.staff).encrypted_totp_key
        for body in ({"password": PW}, {"password": PW, "code": "000000"}):
            res = self.client.post(ENROL, body, format="json")
            self.assertEqual((res.status_code, res.data["detail"]), (403, "invalid_code"))
        self.assertIsNone(staff_mfa.get_device(self.staff, confirmed=False))
        self.assertEqual(StaffMFAState.objects.get(user=self.staff).encrypted_totp_key, sealed)
        self.assertEqual(_actions().count("mfa_verify_failure"), 2)
        # wrong password with a right code is refused too
        res = self.client.post(ENROL, {"password": "bad", "code": _totp(device)}, format="json")
        self.assertEqual(res.data["detail"], "invalid_password")

    def test_replace_device_with_password_and_code(self):
        device = self._enrolled()
        old_code = _totp(device)
        device.last_t = -1
        device.save()
        res = self.client.post(ENROL, {"password": PW, "code": old_code}, format="json")
        self.assertEqual(res.status_code, 200)
        from api.core.models import AdminAuditLog
        self.assertTrue(AdminAuditLog.objects.filter(
            action="mfa_enrol", changes__replacing=True).exists())
        # until confirmed the old device still works
        self.assertTrue(staff_mfa.has_confirmed_device(self.staff))
        pending = staff_mfa.get_device(self.staff, confirmed=False)
        res = self.client.post(CONFIRM, {"code": _totp(pending)}, format="json")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(
            type(device).objects.filter(user=self.staff, confirmed=True).count(), 1)
        self.assertEqual(self.client.post(VERIFY, {"code": old_code}, format="json").status_code, 400)
        fresh = staff_mfa.get_device(self.staff, confirmed=True)
        fresh.last_t = -1
        fresh.throttle_reset(commit=False)  # the failed old code throttled the new device
        fresh.save()
        self.assertTrue(staff_mfa.verify_totp(self.staff, _totp(fresh)))

    def test_anonymous_cannot_enrol(self):
        res = APIClient().post(ENROL, {"password": PW}, format="json")
        self.assertIn(res.status_code, (401, 403))
