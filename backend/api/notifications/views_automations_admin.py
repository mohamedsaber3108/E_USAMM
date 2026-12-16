"""WG-3: staff API for the mail automation switches (tier ADMIN).

  GET   notifications/admin/automations/   every automation, its mode, and counts of stored mail
  PATCH notifications/admin/automations/   {"key", "enabled"?, "send_mode"?} for one automation

Order of checks: permission code ops.campaigns.manage (anonymous 401/403, staff without it 403),
then the module flag ops_automations_enabled (off: 404 for staff). There is no send here.
The engine (automations.run_automation) only stores mail with outbox.enqueue, so every mail
still waits for the outbox approval path. send_mode "auto" is refused on this page; a mode is
one of off, draft, approve_each, approve_batch. Counts only: no learner id, name or email.
"""

from django.db import transaction
from django.db.models import Count
from django.http import Http404
from rest_framework.response import Response
from rest_framework.views import APIView

from api.admin_ai.flags import is_enabled
from api.core.audit import record

from . import automations, outbox
from .models import EmailAutomation, OutboxEmail
from .views_campaigns import MANAGE, CodePermission

PAGE_MODES = tuple(m for m in outbox.MODES if m != "auto")


def _rows():
    counts = {}
    for key in EmailAutomation.objects.values_list("key", flat=True):
        by_status = OutboxEmail.objects.filter(idempotency_key__startswith=f"auto:{key}:").values("status").annotate(n=Count("pk"))
        counts[key] = {r["status"]: r["n"] for r in by_status}
    return [
        {
            "key": a.key, "name": a.name, "trigger": a.trigger, "template_key": a.template_key,
            "category": a.category, "enabled": a.enabled, "send_mode": a.send_mode,
            "effective_mode": outbox.resolve_mode(a.category, a.send_mode),
            "frequency_cap_days": a.frequency_cap_days,
            "trigger_known": a.trigger in automations.TRIGGERS,
            "outbox": counts[a.key],
        }
        for a in EmailAutomation.objects.order_by("key")
    ]


def _payload():
    from api.core.models import PlatformSettings

    return {
        "platform_switch_on": bool(PlatformSettings.load().email_automation_enabled),
        "modes": list(PAGE_MODES),
        "results": _rows(),
    }


class AutomationsAdminView(APIView):
    permission_classes = [CodePermission]
    code = MANAGE

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        if not is_enabled("ops_automations_enabled", request.user):
            raise Http404

    def get(self, request):
        return Response(_payload())

    def patch(self, request):
        data = request.data if isinstance(request.data, dict) else {}
        enabled, mode = data.get("enabled"), data.get("send_mode")
        bad = lambda field: Response({"code": "invalid_field", "detail": field}, status=400)  # noqa: E731
        if enabled is not None and not isinstance(enabled, bool):
            return bad("enabled")
        if mode is not None and mode not in PAGE_MODES:
            return bad("send_mode")
        with transaction.atomic():
            a = EmailAutomation.objects.select_for_update().filter(key=data.get("key")).first()
            if a is None:
                return bad("key")
            if enabled is not None:
                a.enabled = enabled
            if mode is not None:
                a.send_mode = mode
            a.save()
            record(request.user, "update", "EmailAutomation", object_id=a.pk, object_repr=str(a),
                   changes={"enabled": a.enabled, "send_mode": a.send_mode}, request=request)
        return Response(_payload())
