"""P19-A5-T3: staff API for the per-cohort automation switches.

GET  /programs/admin/cohorts/<id>/automations/   the 11 automations, OFF unless a row says ON
PATCH {"key": "...", "enabled": bool, "send_mode": "draft|approve_each|approve_batch|auto|off"}

Staff only (is_staff). Anonymous 401, non-staff 403, flag PROGRAMS_COHORTS_ENABLED off 404.
Turning one ON stores nothing by itself: the run command does, and only while
PROGRAMS_AUTOMATIONS_ENABLED and the platform email switch are on.
"""
from django.db import transaction
from django.http import Http404
from rest_framework import status as http
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from api.core.audit import record
from api.notifications import outbox

from .cohort_automations import CATALOG, KEYS, effective_mode
from .flags import cohorts_enabled
from .models import Cohort, CohortAutomation


def _rows(cohort):
    have = {a.key: a for a in cohort.automations.all()}
    out = []
    for key in KEYS:
        a = have.get(key)
        requested = a.send_mode if a else "draft"
        out.append({
            "key": key, "template": CATALOG[key][0], "category": CATALOG[key][1],
            "enabled": bool(a and a.enabled), "send_mode": requested,
            "effective_mode": effective_mode(cohort, key, requested),
        })
    return out


class CohortAutomationsView(APIView):
    permission_classes = [IsAdminUser]

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        self.cohort = Cohort.objects.filter(pk=kwargs.get("cohort_id")).first()
        if self.cohort is None or not cohorts_enabled():
            raise Http404

    def get(self, request, cohort_id):
        return Response({"results": _rows(self.cohort)})

    def patch(self, request, cohort_id):
        data = request.data if isinstance(request.data, dict) else {}
        key, enabled, mode = data.get("key"), data.get("enabled"), data.get("send_mode")
        if key not in CATALOG:
            return Response({"code": "invalid_field", "detail": "key"}, status=http.HTTP_400_BAD_REQUEST)
        if enabled is not None and not isinstance(enabled, bool):
            return Response({"code": "invalid_field", "detail": "enabled"}, status=http.HTTP_400_BAD_REQUEST)
        if mode is not None and mode not in outbox.MODES:
            return Response({"code": "invalid_field", "detail": "send_mode"}, status=http.HTTP_400_BAD_REQUEST)
        with transaction.atomic():
            a, _ = CohortAutomation.objects.select_for_update().get_or_create(cohort=self.cohort, key=key)
            if enabled is not None:
                a.enabled = enabled
            if mode is not None:
                a.send_mode = mode
            a.save()
            record(request.user, "update", "CohortAutomation", object_id=a.pk, object_repr=str(a),
                   changes={"enabled": a.enabled, "send_mode": a.send_mode}, request=request)
        return Response({"results": _rows(self.cohort)})
