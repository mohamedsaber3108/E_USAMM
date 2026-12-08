"""Finance audit trail (P07 T1): one core.AdminAuditLog row per staff finance action.

Uses the existing insert-only table. Switch to the P06 record() helper later.
"""

from rest_framework import status
from rest_framework.response import Response

MAX_REASON_LEN = 500


def staff_reason(request, *keys):
    """Return the staff reason (first non-empty of `keys`, trimmed), or ''."""
    for key in keys:
        value = request.data.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()[:MAX_REASON_LEN]
    return ""


def reason_required_response():
    return Response(
        {"detail": "A reason is required for this action.", "code": "reason_required"},
        status=status.HTTP_400_BAD_REQUEST,
    )


def record_finance_action(request, action, model_name, obj, reason="", changes=None):
    """Write one audit row. Never raises: an audit failure must not hide the action result."""
    import logging

    from api.core.models import AdminAuditLog

    try:
        meta = getattr(request, "META", {}) or {}
        AdminAuditLog.objects.create(
            user=request.user if getattr(request.user, "is_authenticated", False) else None,
            action=action[:50],
            model_name=model_name,
            object_id=str(getattr(obj, "pk", "") or ""),
            object_repr=(str(getattr(obj, "reference", "") or obj) if obj is not None else "")[:200],
            changes=changes or {},
            ip_address=meta.get("REMOTE_ADDR") or None,
            reason=reason or None,
        )
    except Exception:  # pragma: no cover - defensive
        logging.getLogger(__name__).error("finance audit write failed", exc_info=True)
