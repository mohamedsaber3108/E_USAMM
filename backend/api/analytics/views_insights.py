"""Learner insights (P03-S2-T07): mastery, study time and review days, own data only.

GET /api/v1/analytics/my-insights/
Kill switch: `learner_insights` flag. Off answers {"enabled": false} and reads nothing.

Review adherence: there is no review queue on this branch, so adherence is the
number of the last 14 days on which the learner has at least one "reviewed"
LearningEvent. It is a count of real events, not a due-versus-done ratio.
shortcut: upgrade to due-versus-done when the FSRS review queue exists.
"""

from datetime import timedelta

from django.utils import timezone
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from api.admin_ai.flags import is_enabled

TIME_DAYS = 30
REVIEW_DAYS = 14
MASTERED_P = 0.8  # same value as CONCEPT_MASTERY_THRESHOLD in services/concept_mastery.py
EVENT_CAP = 5000  # newest events read for the time total
WEAKEST = 3


def _mastery(user):
    from api.learning.models import ConceptMastery

    rows = list(ConceptMastery.objects.filter(user=user).select_related("concept"))
    mastered = [r for r in rows if r.p_mastery >= MASTERED_P]
    weakest = sorted((r for r in rows if r.p_mastery < MASTERED_P), key=lambda r: r.p_mastery)
    return {
        "concepts_tracked": len(rows),
        "concepts_mastered": len(mastered),
        "average_mastery": round(sum(r.p_mastery for r in rows) / len(rows), 2) if rows else 0,
        "misconceptions": sum(1 for r in rows if r.misconception_flag),
        "weakest": [
            {"name_en": r.concept.name_en, "name_ar": r.concept.name_ar, "p_mastery": round(r.p_mastery, 2)}
            for r in weakest[:WEAKEST]
        ],
    }


def _time_and_review(user, now):
    from api.analytics.models import LearningEvent

    since = now - timedelta(days=TIME_DAYS)
    seconds = 0
    for result in (
        LearningEvent.objects.filter(actor=user, timestamp__gte=since)
        .values_list("result", flat=True)[:EVENT_CAP]
    ):
        value = (result or {}).get("duration_sec")
        if isinstance(value, (int, float)) and not isinstance(value, bool) and value > 0:
            seconds += value
    days = {
        timezone.localtime(ts).date()
        for ts in LearningEvent.objects.filter(
            actor=user, verb="reviewed", timestamp__gte=now - timedelta(days=REVIEW_DAYS)
        ).values_list("timestamp", flat=True)
    }
    return (
        {"days": TIME_DAYS, "minutes": round(seconds / 60)},
        {"window_days": REVIEW_DAYS, "days_reviewed": len(days)},
    )


class MyInsightsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not is_enabled("learner_insights", request.user):
            return Response({"enabled": False})
        time_block, review_block = _time_and_review(request.user, timezone.now())
        return Response({
            "enabled": True,
            "mastery": _mastery(request.user),
            "time": time_block,
            "review": review_block,
        })
