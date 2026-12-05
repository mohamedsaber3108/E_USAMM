"""Staff TOTP (django-otp), recovery codes and step-up (P06 task 10).

Nothing here is wired to existing admin actions. With ADMIN_MFA_REQUIRED
False (default) require_recent_mfa() lets every request through.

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

from .models import StaffMFAState, StaffRecoveryCode

DEVICE_NAME = "staff-totp"
RECOVERY_CODE_COUNT = 10
_ALPHABET = "abcdefghjkmnpqrstuvwxyz23456789"


class StepUpRequired(APIException):
    status_code = 403
    default_code = "mfa_step_up_required"
    default_detail = "Recent second-factor verification required."


def mfa_required():
    return bool(getattr(settings, "ADMIN_MFA_REQUIRED", False))


def otp_available():
    try:
        import django_otp  # noqa: F401
    except ImportError:
        return False
    return True


def _device_model():
    from django_otp.plugins.otp_totp.models import TOTPDevice
    return TOTPDevice


def get_device(user, confirmed=None):
    qs = _device_model().objects.filter(user=user, name=DEVICE_NAME)
    if confirmed is not None:
        qs = qs.filter(confirmed=confirmed)
    return qs.first()


def has_confirmed_device(user):
    return otp_available() and get_device(user, confirmed=True) is not None


def start_enrolment(user):
    """Create (or replace) an unconfirmed device. Returns the otpauth URI."""
    if has_confirmed_device(user):
        raise ValueError("already_enrolled")
    model = _device_model()
    model.objects.filter(user=user, name=DEVICE_NAME, confirmed=False).delete()
    device = model.objects.create(user=user, name=DEVICE_NAME, confirmed=False)
    return device.config_url


def _hash_code(code):
    norm = code.strip().lower().replace("-", "")
    return hmac.new(
        settings.SECRET_KEY.encode(), norm.encode(), hashlib.sha256).hexdigest()


def _new_recovery_code():
    raw = "".join(secrets.choice(_ALPHABET) for _ in range(12))
    return f"{raw[:4]}-{raw[4:8]}-{raw[8:]}"


def issue_recovery_codes(user):
    """Replace all codes. Returns the plain codes (shown once)."""
    codes = [_new_recovery_code() for _ in range(RECOVERY_CODE_COUNT)]
    with transaction.atomic():
        StaffRecoveryCode.objects.filter(user=user).delete()
        StaffRecoveryCode.objects.bulk_create(
            [StaffRecoveryCode(user=user, code_hash=_hash_code(c)) for c in codes])
    return codes


def mark_verified(user):
    StaffMFAState.objects.update_or_create(
        user=user, defaults={"last_verified_at": timezone.now()})


def confirm_enrolment(user, code):
    """Confirm the pending device with a code. Returns recovery codes or None."""
    device = get_device(user, confirmed=False)
    if device is None or not device.verify_token(code):
        return None
    device.confirmed = True
    device.save()
    mark_verified(user)
    return issue_recovery_codes(user)


def verify_totp(user, code):
    device = get_device(user, confirmed=True)
    if device is None or not device.verify_token(code):
        return False
    mark_verified(user)
    return True


def verify_recovery_code(user, code):
    """Single use: the used_at update only matches an unused row."""
    updated = StaffRecoveryCode.objects.filter(
        user=user, code_hash=_hash_code(code), used_at__isnull=True,
    ).order_by("id")[:1]
    ids = list(updated.values_list("id", flat=True))
    if not ids:
        return False
    if not StaffRecoveryCode.objects.filter(id=ids[0], used_at__isnull=True).update(
            used_at=timezone.now()):
        return False
    mark_verified(user)
    return True


def require_recent_mfa(request, minutes=5):
    """Raise StepUpRequired unless the user passed MFA in the last `minutes`.

    No-op while ADMIN_MFA_REQUIRED is False.
    """
    if not mfa_required():
        return True
    user = request.user
    state = StaffMFAState.objects.filter(user=user).first()
    last = state.last_verified_at if state else None
    if last is None or timezone.now() - last > timedelta(minutes=minutes):
        raise StepUpRequired()
    return True


def requires_step_up(minutes=5):
    """Decorator for DRF view methods: def post(self, request, ...)."""
    def deco(fn):
        @functools.wraps(fn)
        def wrapper(self, request, *args, **kwargs):
            require_recent_mfa(request, minutes=minutes)
            return fn(self, request, *args, **kwargs)
        return wrapper
    return deco
