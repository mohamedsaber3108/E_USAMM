"""AI cost control B: read-only report API. Same permission as the AI Control page (ai_control.view_usage).

GET /api/v1/admin/ai-control/reports/summary/
GET /api/v1/admin/ai-control/reports/breakdown/?by=feature,package,cohort,program,user&top=20&from=&to=
GET /api/v1/admin/ai-control/reports/projection/
GET /api/v1/admin/ai-control/reports/alerts/?from=&to=
GET /api/v1/admin/ai-control/reports/breakdown.csv?by=<one>&from=&to=

Dates are YYYY-MM-DD, both ends included, UTC. Nothing is written. A bad parameter is a 400.
"""

from django.http import HttpResponse
from rest_framework.response import Response

from services import ai_cost_report as rep

from .views_ai_control import _Base, _err


class _ReadBase(_Base):
    """GET only (the base class asks ai_control.view_usage for GET)."""

    def get(self, request):
        try:
            return self.read(request)
        except ValueError as exc:
            return _err(str(exc))


class AICostSummaryView(_ReadBase):
    def read(self, request):
        return Response(rep.summary())


class AICostBreakdownView(_ReadBase):
    def read(self, request):
        start, end, d_from, d_to = rep.parse_range(request.query_params)
        top, dims = rep.parse_top(request.query_params), rep.parse_dims(request.query_params)
        egp = rep.converter()
        return Response({
            "time_zone": rep.TIME_ZONE, "from": d_from, "to": d_to, "top": top,
            "totals": rep.with_egp(rep._totals(start, end), egp),
            "note": "cohort and program rows only cover calls made inside a program scope. "
                    "package is each user's newest active package.",
            "breakdown": rep.breakdown(start, end, dims, top, egp=egp),
        })


class AICostProjectionView(_ReadBase):
    def read(self, request):
        return Response(rep.projection())


class AICostAlertsView(_ReadBase):
    def read(self, request):
        start, end, d_from, d_to = rep.parse_range(request.query_params)
        rows, cut = rep.alerts(start, end)
        return Response({
            "time_zone": rep.TIME_ZONE, "from": d_from, "to": d_to, "max_rows": rep.MAX_ALERTS,
            "truncated": cut, "results": rows,
        })


class AICostBreakdownCsvView(_ReadBase):
    def read(self, request):
        start, end, d_from, d_to = rep.parse_range(request.query_params)
        dim = rep.parse_dims(request.query_params, single=True)[0]
        text, cut = rep.csv_text(start, end, dim)
        resp = HttpResponse(text, content_type="text/csv; charset=utf-8")
        resp["Content-Disposition"] = f'attachment; filename="ai-cost-{dim}-{d_from}-{d_to}.csv"'
        resp["X-Rows-Cut"] = "true" if cut else "false"
        resp["Cache-Control"] = "no-store"
        return resp
