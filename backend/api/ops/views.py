"""Staff API for approval requests. The rules live in services.decide (no self-decide, superuser kinds)."""

from django.core.exceptions import PermissionDenied, ValidationError
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from api.admin_ai import staff_codes
from api.ops import services
from api.ops.models import ApprovalRequest

MAX_ROWS = 200
NOTE_MAX = 500


def _name(user):
    return (user.email or user.get_username()) if user else None


def _row(req, user):
    can_decide = (
        req.status == "pending"
        and req.expires_at > timezone.now()
        and req.requested_by_id != user.pk
        and user.is_active
        and user.is_staff
        and services._may_decide(user, req.kind)
    )
    return {
        "id": req.pk,
        "kind": req.kind,
        "status": req.status,
        "reason": req.reason,
        "payload": req.payload,
        "requested_by": _name(req.requested_by),
        "decided_by": _name(req.decided_by),
        "decided_at": req.decided_at.isoformat() if req.decided_at else None,
        "decision_note": req.decision_note,
        "expires_at": req.expires_at.isoformat(),
        "created_at": req.created_at.isoformat(),
        "superuser_only": req.kind in services.SUPERUSER_KINDS,
        "can_decide": bool(can_decide),
    }


class ApprovalListView(APIView):
    """GET /api/v1/admin/approvals/?status=pending|decided|all (default pending). Newest first, 200 rows at most."""

    permission_classes = [IsAdminUser]

    def get(self, request):
        which = request.query_params.get("status", "pending")
        if which not in ("pending", "decided", "all"):
            return Response(staff_codes.with_code({"detail": "status must be pending, decided or all."}), status=status.HTTP_400_BAD_REQUEST)
        qs = ApprovalRequest.objects.select_related("requested_by", "decided_by")
        if which == "pending":
            qs = qs.filter(status="pending")
        elif which == "decided":
            qs = qs.exclude(status="pending")
        rows = [_row(r, request.user) for r in qs[:MAX_ROWS]]
        return Response({"results": rows})


class ApprovalDecideView(APIView):
    """POST /api/v1/admin/approvals/<id>/decide/ {approve: bool, note: str}."""

    permission_classes = [IsAdminUser]

    def post(self, request, pk):
        data = request.data
        if not hasattr(data, "get"):
            return Response(staff_codes.with_code({"detail": "Send a JSON object."}), status=status.HTTP_400_BAD_REQUEST)
        approve = data.get("approve")
        if not isinstance(approve, bool):
            return Response(staff_codes.with_code({"detail": "approve must be true or false."}), status=status.HTTP_400_BAD_REQUEST)
        note = data.get("note", "")
        if not isinstance(note, str) or len(note) > NOTE_MAX:
            return Response(staff_codes.with_code({"detail": f"note must be text of {NOTE_MAX} characters or fewer."}), status=status.HTTP_400_BAD_REQUEST)
        req = ApprovalRequest.objects.filter(pk=pk).first()
        if req is None:
            return Response(staff_codes.with_code({"detail": "Not found."}), status=status.HTTP_404_NOT_FOUND)
        try:
            req = services.decide(req, request.user, approve, note.strip())
        except PermissionDenied as exc:
            return Response({"detail": str(exc), "code": "ops.decide_forbidden"}, status=status.HTTP_403_FORBIDDEN)
        except ValidationError as exc:
            return Response({"detail": " ".join(exc.messages), "code": "ops.decide_invalid"}, status=status.HTTP_400_BAD_REQUEST)
        req = ApprovalRequest.objects.select_related("requested_by", "decided_by").get(pk=req.pk)
        return Response(_row(req, request.user))
