"""Staff API for v2 scenario presentations and advisors (admin SPA page).

List: staff (IsAdminUser). Publish: superuser only, checked on the server, same
effect as the Django admin action ScenarioPresentationAdmin.publish_selected.
Content stays read-only here: it is loaded by a command and reviewed.
"""
from django.db import transaction
from rest_framework import status as http
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from api.core.audit import record

from .models_experience import AdvisorProfile, ScenarioPresentation

MAX_IDS = 200


class ScenarioListView(APIView):
    """GET /api/v1/simulations/admin/scenarios/ : one row per scenario id."""

    permission_classes = [IsAdminUser]

    def get(self, request):
        scenarios = {}

        def entry(sid):
            return scenarios.setdefault(sid, {"scenario": sid, "presentations": [], "advisors": []})

        for p in ScenarioPresentation.objects.order_by("scenario", "locale"):
            b = p.briefing if isinstance(p.briefing, dict) else {}
            entry(p.scenario)["presentations"].append({
                "id": p.pk, "locale": p.locale, "status": p.status, "is_tutorial": p.is_tutorial,
                "title": b.get("title", ""), "role": b.get("role", ""), "context": b.get("context", ""),
                "objectives": b.get("objectives", []), "updated_at": p.updated_at.isoformat(),
            })
        for a in AdvisorProfile.objects.order_by("scenario", "key"):
            entry(a.scenario)["advisors"].append({
                "key": a.key, "name_en": a.name_en, "name_ar": a.name_ar,
                "viewpoint_en": a.viewpoint_en, "viewpoint_ar": a.viewpoint_ar,
            })
        rows = list(scenarios.values())
        for r in rows:
            r["status"] = (
                "published" if r["presentations"] and all(p["status"] == "published" for p in r["presentations"])
                else "draft"
            )
        return Response({"count": len(rows), "results": rows})


class ScenarioPublishView(APIView):
    """POST {"ids": [presentation ids]} publishes them. Superusers only."""

    permission_classes = [IsAdminUser]

    def post(self, request):
        if not request.user.is_superuser:
            return Response({"code": "superuser_required", "detail": "Only a super admin can publish."},
                            status=http.HTTP_403_FORBIDDEN)
        ids = request.data.get("ids") if isinstance(request.data, dict) else None
        if (not isinstance(ids, list) or not ids or len(ids) > MAX_IDS
                or not all(isinstance(i, int) and not isinstance(i, bool) for i in ids)):
            return Response({"code": "invalid_field", "detail": "ids"}, status=http.HTTP_400_BAD_REQUEST)
        with transaction.atomic():
            qs = ScenarioPresentation.objects.filter(pk__in=ids)
            found = list(qs.values_list("pk", flat=True))
            if not found:
                return Response({"code": "not_found", "detail": ""}, status=http.HTTP_404_NOT_FOUND)
            n = qs.update(status=ScenarioPresentation.STATUS_PUBLISHED)
            record(request.user, "publish", "ScenarioPresentation", object_id=",".join(map(str, sorted(found)))[:200],
                   object_repr=f"{n} presentations", changes={"status": "published", "ids": sorted(found)},
                   request=request)
        return Response({"published": n})
