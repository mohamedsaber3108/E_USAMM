"""P28-14 Strategy Studio learner API (signed-in learners).

  GET  strategy-studio/studios/                 the four studios (fields and rubric, no prompts)
  POST strategy-studio/studios/<kind>/evaluate/ check answers, then AI feedback; saves an attempt
  GET  strategy-studio/attempts/?kind=          the caller's own last 20 attempts

Sign-in first (anonymous 401/403), then STRATEGY_STUDIO_ENABLED: off gives 404.
A learner only ever sees their own attempts.
"""

from django.conf import settings
from django.http import Http404
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from rest_framework.views import APIView

from . import evaluator, studios
from .models import StudioAttempt


class StudioThrottle(UserRateThrottle):
    """Each evaluation may be a paid model call. Per-user limit on top of the AI budgets."""

    scope = "strategy_studio"
    fallback_rate = "15/hour"

    def get_rate(self):
        return self.THROTTLE_RATES.get(self.scope) or self.fallback_rate


def _attempt_json(a: StudioAttempt) -> dict:
    return {
        "id": a.pk, "kind": a.kind, "language": a.language, "status": a.status, "score": a.score,
        "answers": a.answers, "precheck": a.precheck, "feedback": a.feedback,
        "created_at": a.created_at.isoformat(),
    }


class _Gated(APIView):
    permission_classes = [IsAuthenticated]

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)  # permission check first
        if not getattr(settings, "STRATEGY_STUDIO_ENABLED", False):
            raise Http404


class StudioListView(_Gated):
    def get(self, request):
        return Response({"results": [studios.public(s) for s in studios.STUDIOS.values()]})


class StudioEvaluateView(_Gated):
    def get_throttles(self):
        return [StudioThrottle()]

    def post(self, request, kind):
        studio = studios.get(kind)
        if studio is None:
            raise Http404
        language = "ar" if request.data.get("language") == "ar" else "en"
        answers = evaluator.normalise(studio, request.data.get("answers"))
        problems = evaluator.precheck(studio, answers)
        if problems:
            attempt = StudioAttempt.objects.create(
                user=request.user, kind=kind, language=language, answers=answers,
                precheck=problems, status="needs_work",
            )
            return Response(_attempt_json(attempt), status=200)
        status, feedback, score = evaluator.evaluate(studio, answers, language)
        attempt = StudioAttempt.objects.create(
            user=request.user, kind=kind, language=language, answers=answers,
            feedback=feedback, score=score, status=status,
        )
        return Response(_attempt_json(attempt), status=200)


class AttemptListView(_Gated):
    def get(self, request):
        qs = StudioAttempt.objects.filter(user=request.user)
        kind = request.query_params.get("kind")
        if kind:
            qs = qs.filter(kind=kind)
        return Response({"results": [_attempt_json(a) for a in qs[:20]]})
