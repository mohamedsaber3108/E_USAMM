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
    for key in ("HTTP_X_REAL_IP", "REMOTE_ADDR"):
        value = (request.META.get(key) or "").strip()
        if value:
            try:
                return str(ipaddress.ip_address(value))
            except ValueError:
                continue
    return None


def record(user, action, model_name, object_id="", object_repr="",
           changes=None, request=None, strict=True):
    """The one place that writes an AdminAuditLog row.

    strict=True: any error propagates (fail closed). Call it inside the same
    transaction.atomic() block as the change it records.
    strict=False: the error is logged and None is returned (best effort).
    """
    from api.core.models import AdminAuditLog

    try:
        return AdminAuditLog.objects.create(
            user=user,
            action=action,
            model_name=model_name,
            object_id=str(object_id),
            object_repr=(object_repr or "")[:200],
            changes=changes or {},
            ip_address=audit_client_ip(request),
        )
    except Exception:
        if strict:
            raise
        logger.error("Audit log write failed", exc_info=True)
        return None
