"""P06-S2-T13: staff session list and end-session (admin).

Recording (touch) is on only while the admin_session_list flag is on. Ending a
session is always honoured by the auth class (session_is_allowed), so turning
the flag off later cannot bring an ended session back.
"""
import logging
from datetime import timedelta
from types import SimpleNamespace

from django.conf import settings
from django.utils import timezone

from api.core.audit import audit_client_ip
from api.core.tokens import session_key

from .models import StaffSession

logger = logging.getLogger(__name__)

FLAG = "admin_session_list"
TOUCH_EVERY = timedelta(seconds=60)
DEFAULT_MAX_AGE = timedelta(hours=12)


def flag_on(user=None):
    from api.admin_ai.flags import is_enabled

    return is_enabled(FLAG, user)


def key_of_token(validated_token):
    """Session id of a JWT (the sid claim, else the legacy auth_time fallback)."""
    return session_key(SimpleNamespace(auth=validated_token))


def is_ended(user, validated_token):
    """True when an admin ended this staff session. One indexed read, staff only."""
    key = key_of_token(validated_token)
    if not key:
        return False
    return StaffSession.objects.filter(
        user=user, session_key=key, revoked_at__isnull=False).exists()


def is_idle(user, validated_token):
    """True when this recorded session has had no request for ADMIN_SESSION_IDLE_MINUTES.

    A session with no row yet is not idle (its first request creates the row).
    shortcut: last_seen is written at most once a minute, so the limit is accurate to about a minute.
    """
    minutes = int(getattr(settings, "ADMIN_SESSION_IDLE_MINUTES", 30) or 0)
    key = key_of_token(validated_token)
    if minutes <= 0 or not key:
        return False
    row = StaffSession.objects.filter(user=user, session_key=key).only("last_seen_at").first()
    return row is not None and timezone.now() - row.last_seen_at > timedelta(minutes=minutes)


def _alert_if_new_device(user, row, ip, agent):
    """In-app admin notification when a user's session comes from an address and browser pair not seen before.

    The first session ever recorded for a user has nothing to compare with and gives no alert.
    No email: mail is paused. The notice holds the email, address and browser text only.
    """
    others = StaffSession.objects.filter(user=user).exclude(pk=row.pk)
    if not others.exists() or others.filter(ip_address=ip, user_agent=agent).exists():
        return
    from api.admin_ai.admin_notifications import notify_admins

    notify_admins(
        "warning", "security", "Staff sign-in from a new device",
        body=f"{user.email} signed in from address {ip or 'unknown'} with browser '{agent[:120] or 'unknown'}'. "
             "If this was not them, end the session on the Staff sessions page.",
        dedup_key=f"new_device:{row.pk}")


def touch(user, validated_token, request):
    """Create or refresh this session's row. Never raises: a logging failure must not sign anyone out."""
    key = key_of_token(validated_token)
    if not key:
        return
    try:
        now = timezone.now()
        row = StaffSession.objects.filter(user=user, session_key=key).first()
        if row is None:
            ip = audit_client_ip(request)
            agent = (request.META.get("HTTP_USER_AGENT", "") or "")[:300]
            row, created = StaffSession.objects.get_or_create(
                user=user, session_key=key,
                defaults={"last_seen_at": now, "ip_address": ip, "user_agent": agent})
            if created:
                _alert_if_new_device(user, row, ip, agent)
        elif now - row.last_seen_at >= TOUCH_EVERY:
            StaffSession.objects.filter(pk=row.pk).update(last_seen_at=now)
    except Exception:  # noqa: BLE001 - see docstring; no values in the log
        logger.warning("Staff session touch failed", exc_info=False)


def active_sessions():
    """Sessions that are not ended and not past the staff session limit."""
    max_age = getattr(settings, "STAFF_SESSION_MAX_AGE", DEFAULT_MAX_AGE)
    cutoff = timezone.now() - max_age
    return (StaffSession.objects.select_related("user")
            .filter(revoked_at__isnull=True, created_at__gt=cutoff)
            .order_by("-last_seen_at"))


def present(row, current_key=""):
    return {
        "id": row.pk,
        "user_id": row.user_id,
        "email": row.user.email,
        "is_superuser": row.user.is_superuser,
        "created_at": row.created_at.isoformat(),
        "last_seen_at": row.last_seen_at.isoformat(),
        "ip_address": row.ip_address,
        "user_agent": row.user_agent,
        "current": bool(current_key) and row.session_key == current_key,
    }
