"""P27-15: admin API for A/B experiments, mounted under /api/v1/analytics/admin/experiments/.

Permission first: the catalogue code experiments.manage (role-only, so anonymous gets 401/403 and
a learner or plain staff gets 403). Then the flag: EXPERIMENTS_ENABLED off gives 404.
Start, stop and winner each write an AdminAuditLog row. No endpoint promotes a variant.
Learners have no endpoint here; they never see the arms.
"""

from django.http import Http404
from rest_framework.response import Response
from rest_framework.views import APIView

from api.core.permission_classes import HasPermission
from services import experiments

from .models import Experiment


def _row(e):
    return {"id": e.id, "key": e.key, "kind": e.kind, "variants": e.variants, "status": e.status,
            "winner": e.winner, "created_at": e.created_at, "started_at": e.started_at,
            "stopped_at": e.stopped_at}


def _bad(exc):
    en = getattr(exc, "en", str(exc))
    ar = getattr(exc, "ar", en)
    return Response({"code": "invalid", "detail": en, "detail_ar": ar},
                    status=409 if getattr(exc, "conflict", False) else 400)


def _body(request):
    """The JSON body as a dict, or None when it is a list, a string or a number."""
    return request.data if isinstance(request.data, dict) else None


_NOT_OBJECT = {"code": "invalid", "detail": "the body must be a JSON object",
               "detail_ar": "يجب أن يكون المحتوى كائن JSON"}


class _Gated(APIView):
    permission_classes = [HasPermission.for_code("experiments.manage")]

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)  # permission check first
        if not experiments.enabled():
            raise Http404

    @staticmethod
    def _get(pk):
        try:
            return Experiment.objects.get(pk=pk)
        except Experiment.DoesNotExist:
            raise Http404


class ExperimentListView(_Gated):
    def get(self, request):
        return Response({"results": [_row(e) for e in Experiment.objects.order_by("-created_at")[:200]]})

    def post(self, request):
        body = _body(request)
        if body is None:
            return Response(_NOT_OBJECT, status=400)
        try:
            exp = experiments.create(
                body.get("key"), body.get("kind"), body.get("variants"), request.user, request)
        except ValueError as e:
            return _bad(e)
        return Response(_row(exp), status=201)


class ExperimentDetailView(_Gated):
    def get(self, request, pk):
        exp = self._get(pk)
        return Response({"experiment": _row(exp), "results": experiments.results(exp)})


class _Action(_Gated):
    def post(self, request, pk):
        exp = self._get(pk)
        try:
            exp = self.act(exp, request)
        except ValueError as e:
            return _bad(e)
        return Response(_row(exp))


class ExperimentStartView(_Action):
    def act(self, exp, request):
        return experiments.start(exp, request.user, request)


class ExperimentStopView(_Action):
    def act(self, exp, request):
        return experiments.stop(exp, request.user, request)


class ExperimentWinnerView(_Action):
    def act(self, exp, request):
        body = _body(request)
        if body is None:
            raise experiments.ExperimentError(_NOT_OBJECT["detail"], _NOT_OBJECT["detail_ar"])
        reason = str(body.get("reason") or "").strip()[:300]
        return experiments.pick_winner(exp, body.get("variant"), request.user, request, reason=reason)
