"""P18 T13: AI kill switches for staff.

- GET  /api/v1/admin/ai-control/switches/   {enabled, disabled_tasks, tasks}  (ai_control.view_usage)
- POST /api/v1/admin/ai-control/switches/   {scope: "global" or a task key, enabled: bool, reason}  (ai_control.manage)

Same permission codes, step-up check and write throttle as the rest of AI Control (_Base).
Every change writes one AdminAuditLog row in the same transaction.
"""

from django.db import transaction
from rest_framework.response import Response

from api.core import audit
from api.core.models import PlatformSettings
from services import ai_switches

from .views_ai_control import _Base, _err


def _body(snap):
    from services.ai_service import TaskType

    return {**snap, "tasks": [t.value for t in TaskType]}


class AISwitchesView(_Base):
    def get(self, request):
        return Response(_body(ai_switches.snapshot()))

    def post(self, request):
        from services.ai_service import TaskType

        bad, reason = self._guard(request)
        if bad:
            return bad
        scope = request.data.get("scope")
        enabled = request.data.get("enabled")
        if not isinstance(enabled, bool):
            return _err("enabled must be true or false.")
        if scope != "global" and not (isinstance(scope, str) and scope in {t.value for t in TaskType}):
            return _err('scope must be "global" or a known task.')

        with transaction.atomic():
            ps = PlatformSettings.objects.select_for_update().get_or_create(pk=1)[0]
            before = {"enabled": ps.ai_enabled, "disabled_tasks": sorted(ps.ai_disabled_tasks or [])}
            if scope == "global":
                ps.ai_enabled = enabled
            else:
                tasks = set(ps.ai_disabled_tasks or [])
                tasks.discard(scope) if enabled else tasks.add(scope)
                ps.ai_disabled_tasks = sorted(tasks)
            ps.save(update_fields=["ai_enabled", "ai_disabled_tasks", "updated_at"])
            after = {"enabled": ps.ai_enabled, "disabled_tasks": sorted(ps.ai_disabled_tasks)}
            audit.record(
                request.user,
                "update",
                "AISwitch",
                object_id=scope,
                object_repr=f"{scope} {'on' if enabled else 'off'}",
                changes={"scope": scope, "enabled": enabled, "before": before, "after": after},
                request=request,
                reason=reason,
            )
        return Response(_body(after))
