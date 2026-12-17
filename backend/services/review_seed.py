"""Seed ReviewItem rows from cards a learner answered correctly (J02 / P27-02).

Idempotent: a card that already has a row is skipped, so calling it twice adds nothing. Only courses where
`review_queue_allowed(user, course)` is true are used, and only the learner's own enrollments. The first
due date is `now` for the first REVIEW_NEW_PER_DAY cards; later cards are spread over the next days.
"""

from django.utils import timezone

from services import fsrs_scheduler, review_caps
from services.p27_flags import review_queue_allowed

SEED_BATCH = 500  # shortcut: one call seeds at most this many new cards; the page calls again. Raise if courses grow.


def seed_for_user(user, course=None, now=None):
    """Create missing ReviewItem rows. Returns the number of rows tried."""
    from api.courses.models import CardProgress, CourseEnrollment
    from api.learning.models import ReviewItem

    now = now or timezone.now()
    enrollments = CourseEnrollment.objects.filter(user=user).exclude(status="dropped").select_related("course")
    if course is not None:
        enrollments = enrollments.filter(course=course)
    allowed = [e for e in enrollments if review_queue_allowed(user, e.course)]
    if not allowed:
        return 0
    course_by_enrollment = {e.id: e.course_id for e in allowed}
    done = (
        CardProgress.objects.filter(enrollment_id__in=course_by_enrollment, is_correct=True)
        .values_list("enrollment_id", "card_id")
        .order_by("id")
    )
    have = set(
        ReviewItem.objects.filter(user=user, source_type="card").values_list("source_id", flat=True)
    )
    state = fsrs_scheduler.new_state(now)
    # Spread: the first `new_cap` unreviewed cards are due now, the next `new_cap` on the learner's next day,
    # and so on. The order is the CardProgress id order, so the result is the same on every call.
    per_day = review_caps.new_cap()
    waiting = ReviewItem.objects.filter(user=user, reps=0, suspended=False).count()
    rows = []
    seen = set()
    for enrollment_id, card_id in done:
        if card_id in have or card_id in seen:
            continue
        seen.add(card_id)
        offset = (waiting + len(rows)) // per_day
        rows.append(ReviewItem(
            user=user, course_id=course_by_enrollment[enrollment_id], source_type="card", source_id=card_id,
            state=state["state"], step=state["step"],
            due_at=now if offset == 0 else review_caps.day_start_after(user, now, offset),
        ))
        if len(rows) >= SEED_BATCH:
            break
    ReviewItem.objects.bulk_create(rows, ignore_conflicts=True)  # a parallel call may have won
    return len(rows)  # shortcut: counts rows tried; ignore_conflicts hides which ones a parallel call made
