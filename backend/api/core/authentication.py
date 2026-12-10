from datetime import timedelta

from dj_rest_auth.jwt_auth import JWTCookieAuthentication
from django.conf import settings
from django.utils import timezone
from rest_framework.exceptions import AuthenticationFailed

from .tokens import AUTH_TIME_CLAIM, session_start

DEFAULT_STAFF_SESSION_MAX_AGE = timedelta(hours=12)


def session_is_allowed(user, validated_token):
    """EDU-SEC-10: revoked sessions end at once; staff sessions end 12 h after sign-in."""
    started = session_start(validated_token)
    valid_after = getattr(user, "sessions_valid_after", None)
    # Same second counts as before: a revoke must never leave a token from that moment alive.
    if valid_after is not None and (started is None or started <= int(valid_after.timestamp())):
        return False
    if user.is_staff or user.is_superuser:
        if AUTH_TIME_CLAIM not in validated_token:
            return False  # staff token from before sign-in time was recorded: sign in again
        max_age = getattr(settings, "STAFF_SESSION_MAX_AGE", DEFAULT_STAFF_SESSION_MAX_AGE)
        if timezone.now().timestamp() - started > max_age.total_seconds():
            return False
        from api.users import staff_sessions

        if staff_sessions.is_ended(user, validated_token):  # an admin ended this session (P06-S2-T13)
            return False
        try:
            idle_check = staff_sessions.flag_on(user)
        except Exception:  # noqa: BLE001 - flag lookup failure: no idle limit, never a lock-out
            idle_check = False
        if idle_check and staff_sessions.is_idle(user, validated_token):  # idle limit (setting, flag-gated)
            return False
    return True


class SafeJWTCookieAuthentication(JWTCookieAuthentication):
    """Returns None on invalid tokens instead of raising 401, and applies the session rules."""

    def authenticate(self, request):
        try:
            result = super().authenticate(request)
        except AuthenticationFailed:
            return None
        if result is None:
            return None
        user, validated_token = result
        if not session_is_allowed(user, validated_token):
            return None
        if user.is_staff or user.is_superuser:
            from api.users import staff_sessions

            try:
                on = staff_sessions.flag_on(user)
            except Exception:  # noqa: BLE001 - flag lookup failure: do not record, do not block
                on = False
            if on:
                staff_sessions.touch(user, validated_token, request)
        return result
