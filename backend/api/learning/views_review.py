"""J02 / P27-02: spaced review queue API, mounted at /api/v1/learning/review/.

  GET  today/        read-only: due items within the daily caps, courses interleaved. Writes nothing.
  POST seed/         idempotent, rate limited: makes ReviewItem rows from correct answers.
  POST <id>/rate/    rating 1 to 4. Server computes the next date with services/fsrs_scheduler.

Check order: sign-in (401), REVIEW_QUEUE_ENABLED off (404), then the learner's own rows only. An item of
another learner, a suspended item, or a course that review_queue_allowed denies is 404. An item that is not
due yet is 409 with its due_at (so a repeated click or a forged call cannot move the schedule, and the client
can recover). Daily caps (services/review_caps): 10 new cards and 30 reviews per learner day, over the cap is 429.
A repeat of the same Idempotency-Key returns the stored result. The entitlement review.items_per_day is
counted once per accepted rating and gives 402 at the cap (only when entitlements.enforce is on).
The reply holds titles and ids, never an answer key.

Locking: the learner's user row and then only the review row are locked (select_for_update of self, no join),
so two requests of one learner run one after the other on Postgres. SQLite ignores the lock.
"""

import logging
import re

from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Count, F, Q, Window
from django.db.models.functions import RowNumber
from django.http import Http404
from django.utils import timezone
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.settings import api_settings
from rest_framework.views import APIView

from api.core.throttles import JourneyAttemptThrottle

from api.courses.access_gate import enforce_feature

from services import fsrs_scheduler, learning_events, review_caps, review_seed
from services.p27_flags import flag_on, review_queue_allowed

from .models import ReviewItem, ReviewLog

logger = logging.getLogger(__name__)

_KEY = re.compile(r"^[A-Za-z0-9_.:-]{1,64}$")


class ReviewSeedThrottle(JourneyAttemptThrottle):
    scope = "review_seed"
    fallback_rate = "10/min"


class ReviewRateThrottle(JourneyAttemptThrottle):
    scope = "review_rate"
    fallback_rate = "60/min"


class ReviewBase(APIView):
    permission_classes = [IsAuthenticated]

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)  # auth first: anonymous gets 401, never a flag state
        if not flag_on("REVIEW_QUEUE_ENABLED"):
            raise Http404


def _fair_pick(base, cap):
    """Up to `cap` items, oldest first inside each course, courses taking turns (rank, then due date, then id)."""
    if cap <= 0:
        return []
    ranked = base.annotate(
        rn=Window(RowNumber(), partition_by=[F("course_id")], order_by=[F("due_at").asc(), F("id").asc()])
    ).filter(rn__lte=cap)
    return sorted(ranked, key=lambda i: (i.rn, i.due_at, i.id))[:cap]


class ReviewTodayView(ReviewBase):
    http_method_names = ["get", "head", "options"]

    def get(self, request):
        from api.courses.models import Card

        now = timezone.now()
        left = review_caps.remaining(request.user, now)
        due = ReviewItem.objects.filter(user=request.user, suspended=False, due_at__lte=now)
        slugs = dict(due.order_by().values_list("course_id", "course__slug").distinct())
        allowed = [cid for cid, slug in slugs.items() if review_queue_allowed(request.user, slug)]
        due = due.filter(course_id__in=allowed)
        counts = due.aggregate(total=Count("id"), new=Count("id", filter=Q(reps=0)))
        picked = _fair_pick(due.filter(reps__gt=0), left["reviews_remaining"]) + _fair_pick(
            due.filter(reps=0), left["new_remaining"]
        )
        titles = dict(
            Card.objects.filter(id__in=[i.source_id for i in picked if i.source_type == "card"])
            .values_list("id", "title")
        )
        response = Response({
            "items": [
                {
                    "id": i.id, "source_type": i.source_type, "source_id": i.source_id,
                    "title": titles.get(i.source_id) or f"Card {i.source_id}", "course": slugs[i.course_id],
                    "due_at": i.due_at, "state": i.state, "reps": i.reps,
                }
                for i in picked
            ],
            "caps": {"new": left["new_cap"], "reviews": left["review_cap"]},
            "remaining": {"new": left["new_remaining"], "reviews": left["reviews_remaining"]},
            "total_due": counts["total"], "new_due": counts["new"], "review_due": counts["total"] - counts["new"],
            "backlog": counts["total"] - len(picked),
            "next_available_at": left["next_available_at"],
        })
        response["Cache-Control"] = "no-store"
        return response


class ReviewSeedView(ReviewBase):
    http_method_names = ["post", "options"]
    throttle_classes = [*api_settings.DEFAULT_THROTTLE_CLASSES, ReviewSeedThrottle]

    def post(self, request):
        return Response({"seeded": review_seed.seed_for_user(request.user)})


def _result(item_id, due_at, state, reps):
    return {"id": item_id, "due_at": due_at, "state": state, "reps": reps}


class ReviewRateView(ReviewBase):
    http_method_names = ["post", "options"]
    throttle_classes = [*api_settings.DEFAULT_THROTTLE_CLASSES, ReviewRateThrottle]

    def post(self, request, item_id):
        data = request.data if hasattr(request.data, "get") else {}
        rating = data.get("rating")
        if type(rating) is not int or rating not in fsrs_scheduler.RATINGS:  # no bool, no 3.0, no "3"
            return Response({"detail": "rating must be 1, 2, 3 or 4.", "code": "bad_rating"}, status=400)
        key = request.headers.get("Idempotency-Key") or data.get("idempotency_key") or ""
        if key and (not isinstance(key, str) or not _KEY.match(key)):
            return Response({"detail": "Idempotency-Key is not valid.", "code": "bad_key"}, status=400)
        now = timezone.now()
        with transaction.atomic():
            # One learner at a time (keeps the daily caps exact), then only the review row (no join: Postgres
            # refuses FOR UPDATE on the nullable side of a join and would also lock the course row).
            get_user_model().objects.select_for_update(of=("self",)).filter(pk=request.user.pk).first()
            item = (
                ReviewItem.objects.select_for_update(of=("self",))
                .filter(pk=item_id, user=request.user, suspended=False).first()
            )
            if item is None or not review_queue_allowed(request.user, item.course):
                raise Http404
            if key:
                done = ReviewLog.objects.filter(user=request.user, item=item, idempotency_key=key).first()
                if done:  # a retry of an accepted call: same answer, nothing written
                    return Response(_result(item.id, done.due_after, done.state_after, done.reps_after))
            if item.due_at > now:
                return Response({
                    "detail": "This item is not due yet.", "code": "not_due",
                    **_result(item.id, item.due_at, item.state, item.reps),
                }, status=409)
            was_new = item.reps == 0
            left = review_caps.remaining(request.user, now)
            if left["new_remaining" if was_new else "reviews_remaining"] <= 0:
                return self._over_cap(left, was_new, now)
            before = {
                "state": item.state, "step": item.step, "stability": item.stability,
                "difficulty": item.difficulty, "due": item.due_at, "last_review": item.last_review_at,
            }
            after = fsrs_scheduler.review(before, rating, now)
            lapsed = rating == 1 and item.state == 2  # a Review card answered Again
            log = ReviewLog.objects.create(
                item=item, user=request.user, rating=rating, state_before=item.state, due_before=item.due_at,
                due_after=after["due"], stability_after=after["stability"], difficulty_after=after["difficulty"],
                reviewed_at=now, was_new=was_new, state_after=after["state"], reps_after=item.reps + 1,
                idempotency_key=key,
            )
            # Raises EntitlementDenied (402) at the cap; the atomic block then undoes the log.
            enforce_feature(
                request.user, "review.items_per_day", units=1, idempotency_key=f"review-rate:{log.pk}"
            )
            item.state, item.step = after["state"], after["step"]
            item.stability, item.difficulty = after["stability"], after["difficulty"]
            item.due_at, item.last_review_at = after["due"], after["last_review"]
            item.reps += 1
            item.lapses += 1 if lapsed else 0
            item.save()
        self._emit(request.user, item, rating)
        return Response(_result(item.id, item.due_at, item.state, item.reps))

    @staticmethod
    def _over_cap(left, was_new, now):
        wait = max(int((left["next_available_at"] - now).total_seconds()), 1)
        response = Response({
            "detail": "Daily limit reached for new cards." if was_new else "Daily limit reached for reviews.",
            "code": "daily_new_cap" if was_new else "daily_review_cap",
            "remaining": {"new": left["new_remaining"], "reviews": left["reviews_remaining"]},
            "caps": {"new": left["new_cap"], "reviews": left["review_cap"]},
            "next_available_at": left["next_available_at"],
        }, status=429)
        response["Retry-After"] = str(wait)
        return response

    @staticmethod
    def _emit(user, item, rating):
        # Event only. Nothing reads verb "reviewed" for XP or streaks (checked in j02-fix1.md); a badge fires
        # only if staff add an AchievementRule for it. An Again is recorded as rating 1 in `result`.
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
