"""Staff API for XPRule (P03 T5): list, and change xp or active. No create, no delete.

Nothing reads XPRule yet (ADR-P03-003), so an edit is recorded but does not change awarded XP.
"""

from django.db import transaction
from rest_framework import status
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from api.core.audit import record

from .models import XPRule

XP_MIN, XP_MAX = 0, 1000


def _row(rule):
    return {
        "id": rule.pk,
        "verb": rule.verb,
        "conditions": rule.conditions,
        "xp": rule.xp,
        "active": rule.active,
        "order": rule.order,
        "updated_at": rule.updated_at.isoformat(),
    }


class XPRuleListView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        return Response({"results": [_row(r) for r in XPRule.objects.all()], "min": XP_MIN, "max": XP_MAX})


class XPRuleDetailView(APIView):
    """PATCH {xp?: int 0-1000, active?: bool, reason: str}. One audit row per write."""

    permission_classes = [IsAdminUser]

    def patch(self, request, pk):
        data = request.data
        if not hasattr(data, "get"):
            return Response({"detail": "Send a JSON object."}, status=status.HTTP_400_BAD_REQUEST)
        unknown = set(data) - {"xp", "active", "reason"}
        if unknown:
            return Response({"detail": f"Cannot change: {sorted(unknown)}."}, status=status.HTTP_400_BAD_REQUEST)
        if "xp" not in data and "active" not in data:
            return Response({"detail": "Send xp or active."}, status=status.HTTP_400_BAD_REQUEST)
        xp = data.get("xp")
        if "xp" in data and (isinstance(xp, bool) or not isinstance(xp, int) or not XP_MIN <= xp <= XP_MAX):
            return Response({"detail": f"xp must be a whole number from {XP_MIN} to {XP_MAX}."}, status=status.HTTP_400_BAD_REQUEST)
        if "active" in data and not isinstance(data["active"], bool):
            return Response({"detail": "active must be true or false."}, status=status.HTTP_400_BAD_REQUEST)
        reason = data.get("reason")
        if not isinstance(reason, str) or not reason.strip() or len(reason) > 200:
            return Response({"detail": "reason is required, 200 characters or fewer."}, status=status.HTTP_400_BAD_REQUEST)

        with transaction.atomic():
            rule = XPRule.objects.select_for_update().filter(pk=pk).first()
            if rule is None:
                return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
            changes = {}
            for field in ("xp", "active"):
                if field in data and getattr(rule, field) != data[field]:
                    changes[field] = {"before": getattr(rule, field), "after": data[field]}
                    setattr(rule, field, data[field])
            if changes:
                rule.save(update_fields=[*changes, "updated_at"])
                record(
                    request.user, "update", "XPRule",
                    object_id=rule.pk, object_repr=str(rule), changes=changes,
                    request=request, reason=reason.strip(),
                )
        return Response(_row(rule))
