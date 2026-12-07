"""P06 S2 T04: staff notification inbox (service + API views)."""

from django.db import transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from api.core.decorators import client_ip
from api.core.models import AdminAuditLog

from .models import AdminNotification

_ORDER = [s for s, _ in AdminNotification.SEVERITY_CHOICES]
SEVERITIES = set(_ORDER)


def notify_admins(severity, category, title, body="", dedup_key=None):
    """Create an open inbox row, or bump the open row with the same dedup_key.

    A row that was acknowledged does not absorb repeats; a new one is opened.
    """
    if severity not in SEVERITIES:
        raise ValueError("unknown severity")
    key = (dedup_key or f"{category}:{title}")[:120]
    now = timezone.now()
    with transaction.atomic():
        row = AdminNotification.objects.select_for_update().filter(dedup_key=key, status="open").first()
        if row is not None:
            row.count += 1
            row.last_seen_at = now
            if _ORDER.index(severity) > _ORDER.index(row.severity):
                row.severity = severity
            row.save(update_fields=["count", "last_seen_at", "severity"])
            return row
        return AdminNotification.objects.create(
            severity=severity, category=category[:40], title=title[:200], body=body[:1000],
            dedup_key=key, last_seen_at=now,
        )


def _row(n):
    return {
        "id": n.id, "severity": n.severity, "category": n.category, "title": n.title,
        "body": n.body, "status": n.status, "count": n.count,
        "created_at": n.created_at.isoformat(), "last_seen_at": n.last_seen_at.isoformat(),
        "acked_at": n.acked_at.isoformat() if n.acked_at else None,
    }


class AdminInboxView(APIView):
    """GET /api/v1/admin/inbox/?status=open|acked|all  (staff)."""

    permission_classes = [IsAdminUser]

    def get(self, request):
        wanted = request.query_params.get("status", "open")
        qs = AdminNotification.objects.all()
        if wanted in ("open", "acked"):
            qs = qs.filter(status=wanted)
        open_count = AdminNotification.objects.filter(status="open").count()
        return Response({"results": [_row(n) for n in qs[:200]], "open_count": open_count})


class AdminModulesView(APIView):
    """GET /api/v1/admin/modules/  (staff). Which sidebar items to show. Read only."""

    permission_classes = [IsAdminUser]

    def get(self, request):
        from .modules import module_status

        return Response({"modules": module_status(request.user)})


class AdminInboxAckView(APIView):
    """POST /api/v1/admin/inbox/<id>/ack/  (staff). Audited."""

    permission_classes = [IsAdminUser]

    def post(self, request, pk):
        with transaction.atomic():
            row = AdminNotification.objects.select_for_update().filter(pk=pk).first()
            if row is None:
                return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
            if row.status != "acked":
                row.status = "acked"
                row.acked_by = request.user
                row.acked_at = timezone.now()
                row.save(update_fields=["status", "acked_by", "acked_at"])
                AdminAuditLog.objects.create(
                    user=request.user, action="update", model_name="AdminNotification",
                    object_id=str(row.pk), object_repr=str(row)[:200],
                    changes={"status": {"before": "open", "after": "acked"}},
                    ip_address=client_ip(request) or None,
                )
        return Response(_row(row))
