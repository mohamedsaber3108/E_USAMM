"""Learner insights (P03-S2-T07): mastery, study time and review days, own data only.

GET /api/v1/analytics/my-insights/
Kill switch: `learner_insights` flag. Off answers {"enabled": false} and reads nothing.

Review adherence: there is no review queue on this branch, so adherence is the
number of the last 14 days on which the learner has at least one "reviewed"
LearningEvent. It is a count of real events, not a due-versus-done ratio.
shortcut: upgrade to due-versus-done when the FSRS review queue exists.
"""

from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db.models import Count, Exists, OuterRef
from django.db.models.functions import ExtractHour, ExtractWeekDay
from django.http import Http404
from django.utils import timezone
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from api.admin_ai.flags import is_enabled
from api.core.permission_classes import HasPermission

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


# ---- Staff funnel and heatmap (P20-A1 T8, C2). Aggregates only. ----
# GET /api/v1/analytics/admin/funnel/  and  /api/v1/analytics/admin/heatmap/
# Order of checks: sign-in (401), staff with code analytics.report.view (403), then the flag
# OPS_SEGMENTS_ENABLED (default off, 404 for staff). The response holds counts and rates only:
# never an id, name or email. A number built from fewer than MIN_GROUP learners is hidden.
# Registered code used: analytics.report.view (no dedicated code in the plan; REG may add one).
# shortcut: live queries, no cache. Add the C2b cache table (analytics 0007) if the range gets slow.
MIN_GROUP = 5
MAX_RANGE_DAYS = 90
DEFAULT_RANGE_DAYS = 30
CAIRO = ZoneInfo("Africa/Cairo")


def _flag_on():
    return bool(getattr(settings, "OPS_SEGMENTS_ENABLED", False))


def _bad(detail):
    return Response({"code": "bad_range", "detail": detail}, status=400)


def _range(request, now):
    """(start, end) as aware datetimes, or a 400 Response. `from` and `to` are dates, to inclusive."""
    try:
        end_day = date.fromisoformat(request.query_params["to"]) if "to" in request.query_params \
            else timezone.localtime(now, CAIRO).date()
        start_day = date.fromisoformat(request.query_params["from"]) if "from" in request.query_params \
            else end_day - timedelta(days=DEFAULT_RANGE_DAYS - 1)
    except ValueError:
        return _bad("from and to must be dates like 2026-12-01")
    if start_day > end_day:
        return _bad("from must not be after to")
    if (end_day - start_day).days + 1 > MAX_RANGE_DAYS:
        return _bad(f"the range can be at most {MAX_RANGE_DAYS} days")
    start = datetime.combine(start_day, time.min, tzinfo=CAIRO)
    end = datetime.combine(end_day + timedelta(days=1), time.min, tzinfo=CAIRO)
    return start, end


class _StaffAggregate(APIView):
    permission_classes = [HasPermission.for_code("analytics.report.view")]

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)  # sign-in and permission first
        if not _flag_on():
            raise Http404

    def get(self, request):
        now = timezone.now()
        window = _range(request, now)
        if isinstance(window, Response):
            return window
        return Response(self.build(*window))


def _returned_after(users):
    """E0-8 baseline: of learners who joined at least N days ago, how many had a
    learning event N or more days after joining. Counts under MIN_GROUP are hidden."""
    from django.db.models import F
    from django.utils import timezone as tz

    from api.analytics.models import LearningEvent

    out = {}
    now = tz.now()
    for days in (7, 30):
        eligible = users.filter(date_joined__lte=now - timedelta(days=days))
        n = eligible.count()
        back = eligible.filter(Exists(LearningEvent.objects.filter(
            actor=OuterRef("pk"),
            timestamp__gte=OuterRef("date_joined") + timedelta(days=days),
        ))).count()
        ok = n >= MIN_GROUP and (back == 0 or back >= MIN_GROUP)
        out[f"d{days}"] = {
            "eligible": n if n >= MIN_GROUP else None,
            "count": back if ok else None,
            "rate": round(back / n, 3) if ok and n else None,
            "suppressed": not ok,
        }
    return out


class AdminFunnelView(_StaffAggregate):
    """Learners who joined in the range, and how many reached each step (each step needs the one before)."""

    def build(self, start, end):
        from api.courses.models import CardAttempt, CourseEnrollment, LessonProgress
        from services.segments import _ever_active

        users = get_user_model().objects.filter(
            is_active=True, is_staff=False, date_joined__gte=start, date_joined__lt=end)
        narrow = (
            ("signup", lambda q: q),
            ("activation", lambda q: q.filter(_ever_active())),
            ("first_card", lambda q: q.filter(
                Exists(CardAttempt.objects.filter(enrollment__user=OuterRef("pk"))))),
            ("first_lesson", lambda q: q.filter(Exists(LessonProgress.objects.filter(
                enrollment__user=OuterRef("pk"), status__in=("completed", "mastered"))))),
            ("course_complete", lambda q: q.filter(
                Exists(CourseEnrollment.objects.filter(user=OuterRef("pk"), status="completed")))),
        )
        steps, q, first = [], users, None
        for name, apply in narrow:
            q = apply(q)  # each step keeps only learners who also passed the steps before
            n = q.count()
            first = n if first is None else first
            ok = n >= MIN_GROUP  # counts only shrink down the funnel, so a hidden step hides all later ones
            steps.append({
                "step": name,
                "count": n if ok else None,
                "rate_of_signup": round(n / first, 3) if ok else None,
                "suppressed": not ok,
            })
        return {
            "from": start.date().isoformat(), "to": (end - timedelta(days=1)).date().isoformat(),
            "timezone": "Africa/Cairo", "min_group": MIN_GROUP, "steps": steps,
            "returned": _returned_after(users),
        }


class AdminHeatmapView(_StaffAggregate):
    """Learning events by weekday (Monday 0) and hour in Cairo time. A cell needs MIN_GROUP learners."""

    def build(self, start, end):
        from api.analytics.models import LearningEvent

        rows = (
            LearningEvent.objects.filter(timestamp__gte=start, timestamp__lt=end, actor__is_staff=False)
            .annotate(wd=ExtractWeekDay("timestamp", tzinfo=CAIRO), hr=ExtractHour("timestamp", tzinfo=CAIRO))
            .values("wd", "hr").annotate(events=Count("id"), learners=Count("actor", distinct=True))
        )
        grid = [[0] * 24 for _ in range(7)]
        hidden = 0
        for r in rows:
            day = (r["wd"] + 5) % 7  # Django: 1 is Sunday. Here: 0 is Monday.
            if r["learners"] < MIN_GROUP:
                hidden += 1
                grid[day][r["hr"]] = None
            else:
                grid[day][r["hr"]] = r["events"]
        return {
            "from": start.date().isoformat(), "to": (end - timedelta(days=1)).date().isoformat(),
            "timezone": "Africa/Cairo", "min_group": MIN_GROUP,
            "weekdays": ["mon", "tue", "wed", "thu", "fri", "sat", "sun"],
            "grid": grid, "suppressed_cells": hidden,
        }


class AdminSegmentsView(APIView):
    """WG-2: saved segments with learner counts. Read only. Same checks as the funnel.

    No learner id, name or email is returned. A count under MIN_GROUP is hidden (null).
    shortcut: one count query per saved segment; add a cache if the list grows past a few dozen.
    """

    permission_classes = [HasPermission.for_code("analytics.report.view")]

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        if not _flag_on():
            raise Http404

    def get(self, request):
        from api.analytics.models import Segment
        from services import segments

        out = []
        for seg in Segment.objects.order_by("name"):
            try:
                n = segments.count(seg.definition)
                ok = n >= MIN_GROUP
                error = False
            except ValueError:
                n, ok, error = 0, False, True
            out.append({
                "id": seg.pk, "name": seg.name, "is_system": seg.is_system,
                "kind": seg.definition.get("kind") if isinstance(seg.definition, dict) else None,
                "count": n if ok else None, "suppressed": not ok and not error, "invalid": error,
            })
        return Response({
            "min_group": MIN_GROUP, "results": out,
            "not_available": [{"kind": k, "reason": v} for k, v in segments.NOT_AVAILABLE.items()],
        })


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
