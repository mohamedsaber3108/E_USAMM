"""Staff TOTP (django-otp), recovery codes and step-up (P06 task 10).

With ADMIN_MFA_REQUIRED False (default) require_recent_mfa() lets every
request through. Enrolment and verify work with the flag off, so staff can
enrol before the owner turns it on (see the mfa_readiness command).

shortcut: step-up time is stored per user (StaffMFAState), not per session or
token. Move it into the token claim if per-device step-up is needed.
"""
import functools
import hashlib
import hmac
import secrets
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import APIException

from api.core.audit import record

from .models import StaffMFAState, StaffRecoveryCode

LOCK_FAILURES = 5
LOCK_WINDOW = timedelta(minutes=15)
LOCK_DURATION = timedelta(minutes=15)
DEVICE_NAME = "staff-totp"
RECOVERY_CODE_COUNT = 10
_ALPHABET = "abcdefghjkmnpqrstuvwxyz23456789"


class StepUpRequired(APIException):
    status_code = 403
    default_code = "mfa_step_up_required"
    default_detail = "Recent second-factor verification required."


class MFALocked(APIException):
    status_code = 429
    default_code = "mfa_locked"
    default_detail = "Too many failed codes. Try again later."


def mfa_required():
    return bool(getattr(settings, "ADMIN_MFA_REQUIRED", False))


def _audit(user, action, request=None, **changes):
    record(user, action, "StaffMFA", object_id=user.pk if user else "",
           object_repr=getattr(user, "email", "") or "", changes=changes,
           request=request)


def _state(user):
    state, _ = StaffMFAState.objects.get_or_create(user=user)
    return state


def check_lock(user, request=None):
    """Raise MFALocked while the user is locked.

    Must run inside transaction.atomic(): it takes a row lock on the user's
    StaffMFAState, held until the caller's transaction ends, so the lock check,
    the code check and the failure count are one serialised unit per user.
    (SQLite ignores select_for_update; parallel locking is only provable on
    PostgreSQL, see ADR-P06-008.)
    """
    state = StaffMFAState.objects.select_for_update().get(pk=_state(user).pk)
    if state.locked_until and state.locked_until > timezone.now():
        raise MFALocked()


def register_failure(user, kind, request=None):
    """Count a failed code. Locks after LOCK_FAILURES in LOCK_WINDOW."""
    now = timezone.now()
    with transaction.atomic():
        state = StaffMFAState.objects.select_for_update().get(
            pk=_state(user).pk)
        start = state.failed_window_start
        if start is None or now - start > LOCK_WINDOW:
            state.failed_count, state.failed_window_start = 0, now
        state.failed_count += 1
        _audit(user, "mfa_verify_failure", request, kind=kind,
               count=state.failed_count)
        if state.failed_count >= LOCK_FAILURES:
            state.locked_until = now + LOCK_DURATION
            state.failed_count, state.failed_window_start = 0, None
            _audit(user, "mfa_lock", request, kind=kind,
                   locked_minutes=int(LOCK_DURATION.total_seconds() // 60))
        state.save()


def _device_model():
    from django_otp.plugins.otp_totp.models import TOTPDevice
    return TOTPDevice


def get_device(user, confirmed=None):
    qs = _device_model().objects.filter(user=user, name=DEVICE_NAME)
    if confirmed is not None:
        qs = qs.filter(confirmed=confirmed)
    return qs.first()


def has_confirmed_device(user):
    return get_device(user, confirmed=True) is not None


def start_enrolment(user, request=None):
    """Create (or replace) an unconfirmed device. Returns the otpauth URI.

    shortcut: the TOTP key is stored unencrypted (ADR-P06-008 risk 1). Encrypt
    with secret_box once PR 104 is on main.
    """
    if has_confirmed_device(user):
        raise ValueError("already_enrolled")
    model = _device_model()
    with transaction.atomic():
        model.objects.filter(user=user, name=DEVICE_NAME, confirmed=False).delete()
        device = model.objects.create(user=user, name=DEVICE_NAME, confirmed=False)
        _audit(user, "mfa_enrol", request)
    return device.config_url


def _hash_code(code):
    norm = code.strip().lower().replace("-", "")
    return hmac.new(
        settings.SECRET_KEY.encode(), norm.encode(), hashlib.sha256).hexdigest()


def _new_recovery_code():
    raw = "".join(secrets.choice(_ALPHABET) for _ in range(12))
    return f"{raw[:4]}-{raw[4:8]}-{raw[8:]}"


def issue_recovery_codes(user, request=None, action="mfa_recovery_issue"):
    """Replace all codes. Returns the plain codes (shown once)."""
    codes = [_new_recovery_code() for _ in range(RECOVERY_CODE_COUNT)]
    with transaction.atomic():
        StaffRecoveryCode.objects.filter(user=user).delete()
        StaffRecoveryCode.objects.bulk_create(
            [StaffRecoveryCode(user=user, code_hash=_hash_code(c)) for c in codes])
        _audit(user, action, request, count=len(codes))
    return codes


def regenerate_recovery_codes(user, request=None):
    if not has_confirmed_device(user):
        raise ValueError("not_enrolled")
    return issue_recovery_codes(user, request, action="mfa_recovery_regenerate")


def recovery_codes_left(user):
    return StaffRecoveryCode.objects.filter(user=user, used_at__isnull=True).count()


def mark_verified(user):
    StaffMFAState.objects.update_or_create(
        user=user, defaults={
            "last_verified_at": timezone.now(),
            "failed_count": 0, "failed_window_start": None})


def confirm_enrolment(user, code, request=None):
    """Confirm the pending device with a code. Returns recovery codes or None."""
    with transaction.atomic():
        check_lock(user, request)
        device = get_device(user, confirmed=False)
        if device is None or not device.verify_token(code):
            register_failure(user, "confirm", request)
            return None
        device.confirmed = True
        device.save()
        mark_verified(user)
        _audit(user, "mfa_confirm", request)
        return issue_recovery_codes(user, request)


def verify_totp(user, code, request=None):
    with transaction.atomic():
        check_lock(user, request)
        device = get_device(user, confirmed=True)
        if device is None or not device.verify_token(code):
            register_failure(user, "totp", request)
            return False
        mark_verified(user)
        _audit(user, "mfa_verify_success", request, kind="totp")
    return True


def verify_recovery_code(user, code, request=None):
    """Single use: the used_at update only matches an unused row."""
    with transaction.atomic():
        check_lock(user, request)
        updated = StaffRecoveryCode.objects.filter(
            user=user, code_hash=_hash_code(code), used_at__isnull=True,
        ).order_by("id")[:1]
        ids = list(updated.values_list("id", flat=True))
        if not ids or not StaffRecoveryCode.objects.filter(
                id=ids[0], used_at__isnull=True).update(used_at=timezone.now()):
            register_failure(user, "recovery", request)
            return False
        mark_verified(user)
        _audit(user, "mfa_recovery_use", request,
               codes_left=recovery_codes_left(user))
    return True


def reset_mfa(user, operator, os_user=""):
    """Break-glass: remove the device, codes and state. Audited."""
    with transaction.atomic():
        _device_model().objects.filter(user=user).delete()
        n = StaffRecoveryCode.objects.filter(user=user).delete()[0]
        StaffMFAState.objects.filter(user=user).delete()
        _audit(user, "mfa_reset", None, operator=operator, os_user=os_user, codes_removed=n)


def require_recent_mfa(request, minutes=5, force=False):
    """Raise StepUpRequired unless the user passed MFA in the last `minutes`.

    No-op while ADMIN_MFA_REQUIRED is False, unless force=True.
    """
    if not force and not mfa_required():
        return True
    user = request.user
    state = StaffMFAState.objects.filter(user=user).first()
    last = state.last_verified_at if state else None
    if last is None or timezone.now() - last > timedelta(minutes=minutes):
        raise StepUpRequired()
    return True


STEP_UP_MINUTES = 10


def step_up_fresh(user, minutes=STEP_UP_MINUTES):
    """True when the user passed a second factor in the last `minutes`."""
    state = StaffMFAState.objects.filter(user=user).first()
    last = state.last_verified_at if state else None
    return last is not None and timezone.now() - last <= timedelta(minutes=minutes)


def mfa_status(user):
    return {
        "enrolled": has_confirmed_device(user),
        "verified_recently": step_up_fresh(user),
        "window_minutes": STEP_UP_MINUTES,
        "recovery_codes_left": recovery_codes_left(user),
    }


def requires_step_up(minutes=5):
    """Decorator for DRF view methods: def post(self, request, ...)."""
    def deco(fn):
        @functools.wraps(fn)
        def wrapper(self, request, *args, **kwargs):
            require_recent_mfa(request, minutes=minutes)
            return fn(self, request, *args, **kwargs)
        return wrapper
    return deco
