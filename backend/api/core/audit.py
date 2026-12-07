"""Shared helpers for AdminAuditLog rows."""

import ipaddress
import logging

logger = logging.getLogger(__name__)


def audit_client_ip(request):
    """Client address for an audit row.

    nginx overwrites X-Real-IP, so a client cannot choose it. We never read
    X-Forwarded-For: its first part is whatever the client sent. A value that
    is not a valid address is ignored, because the column only accepts
    addresses and a strict audit write would fail on it.
    """
    if request is None:
        return None
    from api.core.decorators import client_ip  # same trusted-proxy rule as rate limits

    value = (client_ip(request) or "").strip()
    try:
        ip = str(ipaddress.ip_address(value))
    except ValueError:
        return None
    return None if ip == "0.0.0.0" else ip


def strip_nul(value):
    """Remove NUL from every string, recursively through dicts and lists.

    Postgres cannot store NUL in text or jsonb, so a strict audit write with
    one would fail. Dict keys are cleaned too. Other types are returned as is.
    """
    if isinstance(value, str):
        return value.replace("\x00", "")
    if isinstance(value, dict):
        return {strip_nul(k): strip_nul(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [strip_nul(v) for v in value]
    return value


def _has_nul(value):
    if isinstance(value, str):
        return "\x00" in value
    if isinstance(value, dict):
        return any(_has_nul(k) or _has_nul(v) for k, v in value.items())
    if isinstance(value, (list, tuple)):
        return any(_has_nul(v) for v in value)
    return False


def record(user, action, model_name, object_id="", object_repr="",
           changes=None, request=None, strict=True, *,
           reason=None, correlation_id=None, user_agent=None, approval_id=None):
    """The one place that writes an AdminAuditLog row.

    strict=True: any error propagates (fail closed). Call it inside the same
    transaction.atomic() block as the change it records.
    strict=False: the error is logged and None is returned (best effort).

    NUL is stripped once, here, from every string argument. When anything was
    stripped, changes gets nul_stripped: true.
    """
    from api.core.models import AdminAuditLog

    try:
        stripped = any(_has_nul(v) for v in (
            user_agent, object_id, model_name, action, reason, correlation_id,
            approval_id, object_repr, changes))
        action = strip_nul(action)
        model_name = strip_nul(model_name)
        object_id = strip_nul(object_id) if isinstance(object_id, str) else object_id
        object_repr = strip_nul(object_repr)
        reason = strip_nul(reason)
        correlation_id = strip_nul(correlation_id)
        user_agent = strip_nul(user_agent)
        approval_id = strip_nul(approval_id)
        changes = strip_nul(changes or {})
        if stripped and isinstance(changes, dict):
            changes["nul_stripped"] = True
        return AdminAuditLog.objects.create(
            user=user,
            action=action,
            model_name=model_name,
            object_id=str(object_id),
            object_repr=(object_repr or "")[:200],
            changes=changes,
            ip_address=audit_client_ip(request),
            reason=reason[:500] if reason else reason,
            correlation_id=correlation_id[:64] if correlation_id else correlation_id,
            user_agent=user_agent[:300] if user_agent else None,
            approval_id=approval_id[:64] if approval_id else approval_id,
        )
    except Exception:
        if strict:
            raise
        logger.error("Audit log write failed", exc_info=True)
        return None
