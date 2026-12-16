"""J02 / P27-02: spaced review queue API, mounted at /api/v1/learning/review/.

  GET  today/        read-only: due items, at most REVIEW_ITEMS_PER_DAY, courses interleaved. Writes nothing.
  POST seed/         idempotent, rate limited: makes ReviewItem rows from correct answers.
  POST <id>/rate/    rating 1 to 4. Server computes the next date with services/fsrs_scheduler.

Check order: sign-in (401), REVIEW_QUEUE_ENABLED off (404), then the learner's own rows only. An item of
another learner, a suspended item, or a course that review_queue_allowed denies is 404. An item that is not
due yet is 409 (so a repeated click or a forged call cannot move the schedule). The entitlement
review.items_per_day is counted once per accepted rating and gives 402 at the cap (only when
entitlements.enforce is on). The reply holds titles and ids, never an answer key.
"""

import logging
from collections import defaultdict
from itertools import zip_longest

from django.conf import settings
from django.db import transaction
from django.http import Http404
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.settings import api_settings
from rest_framework.views import APIView

from api.core.throttles import JourneyAttemptThrottle

from services import entitlements, fsrs_scheduler, learning_events, review_seed
from services.p27_flags import flag_on, review_queue_allowed

from .models import ReviewItem, ReviewLog

logger = logging.getLogger(__name__)

CANDIDATES = 200  # shortcut: the interleave looks at the 200 most overdue items; raise if a learner has more due.


class ReviewSeedThrottle(JourneyAttemptThrottle):
    scope = "review_seed"
    fallback_rate = "10/min"


class ReviewBase(APIView):
    permission_classes = [IsAuthenticated]

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)  # auth first: anonymous gets 401, never a flag state
        if not flag_on("REVIEW_QUEUE_ENABLED"):
            raise Http404


def _daily_limit():
    value = getattr(settings, "REVIEW_ITEMS_PER_DAY", 10)
    return value if isinstance(value, int) and not isinstance(value, bool) and value > 0 else 10


def _interleave(items, limit):
    by_course = defaultdict(list)
    for item in items:  # items arrive most overdue first
        by_course[item.course_id].append(item)
    out = []
    for round_ in zip_longest(*by_course.values()):
        out.extend(i for i in round_ if i is not None)
    return out[:limit]


class ReviewTodayView(ReviewBase):
    http_method_names = ["get", "head", "options"]

    def get(self, request):
        from api.courses.models import Card

        now = timezone.now()
        due = list(
            ReviewItem.objects.filter(user=request.user, suspended=False, due_at__lte=now)
            .select_related("course").order_by("due_at", "id")[:CANDIDATES]
        )
        allowed = {}
        due = [i for i in due if allowed.setdefault(i.course_id, review_queue_allowed(request.user, i.course))]
        picked = _interleave(due, _daily_limit())
        titles = dict(
            Card.objects.filter(id__in=[i.source_id for i in picked if i.source_type == "card"])
            .values_list("id", "title")
        )
        response = Response({
            "limit": _daily_limit(),
            "items": [
                {
                    "id": i.id, "source_type": i.source_type, "source_id": i.source_id,
                    "title": titles.get(i.source_id, ""), "course": i.course.slug,
                    "due_at": i.due_at, "state": i.state, "reps": i.reps,
                }
                for i in picked
            ],
        })
        response["Cache-Control"] = "no-store"
        return response


class ReviewSeedView(ReviewBase):
    http_method_names = ["post", "options"]
    throttle_classes = [*api_settings.DEFAULT_THROTTLE_CLASSES, ReviewSeedThrottle]

    def post(self, request):
        return Response({"seeded": review_seed.seed_for_user(request.user)})


class ReviewRateView(ReviewBase):
    http_method_names = ["post", "options"]

    def post(self, request, item_id):
        rating = request.data.get("rating") if hasattr(request.data, "get") else None
        if isinstance(rating, bool) or rating not in fsrs_scheduler.RATINGS:
            return Response({"detail": "rating must be 1, 2, 3 or 4.", "code": "bad_rating"}, status=400)
        now = timezone.now()
        with transaction.atomic():
            item = (
                ReviewItem.objects.select_for_update().select_related("course")
                .filter(pk=item_id, user=request.user, suspended=False).first()
            )
            if item is None or not review_queue_allowed(request.user, item.course):
                raise Http404
            if item.due_at > now:
                return Response({"detail": "This item is not due yet.", "code": "not_due"}, status=409)
            before = {
                "state": item.state, "step": item.step, "stability": item.stability,
                "difficulty": item.difficulty, "due": item.due_at, "last_review": item.last_review_at,
            }
            after = fsrs_scheduler.review(before, rating, now)
            log = ReviewLog.objects.create(
                item=item, user=request.user, rating=rating, state_before=item.state, due_before=item.due_at,
                due_after=after["due"], stability_after=after["stability"], difficulty_after=after["difficulty"],
                reviewed_at=now,
            )
            # Raises EntitlementDenied (402) at the cap; the atomic block then undoes the log.
            entitlements.enforce(
                request.user, "review.items_per_day", units=1, idempotency_key=f"review-rate:{log.pk}"
            )
            lapsed = rating == 1 and item.state == 2  # a Review card answered Again
            item.state, item.step = after["state"], after["step"]
            item.stability, item.difficulty = after["stability"], after["difficulty"]
            item.due_at, item.last_review_at = after["due"], after["last_review"]
            item.reps += 1
            item.lapses += 1 if lapsed else 0
            item.save()
        self._emit(request.user, item, rating)
        return Response({"id": item.id, "due_at": item.due_at, "state": item.state, "reps": item.reps})

    @staticmethod
    def _emit(user, item, rating):
        try:
            ctx = {"course": item.course_id}
            if item.source_type == "card":
                ctx["card"] = item.source_id
            learning_events.emit_many(user, [{
                "verb": "reviewed", "object_type": item.source_type, "object_id": item.source_id,
                "context": ctx, "result": {"rating": rating},
            }])
        except Exception:  # noqa: BLE001
            logger.warning("review event failed for item %s", item.id)
