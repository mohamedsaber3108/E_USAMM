"""Learner segments (P20-A1 T3): one query builder, used by the Segment model and by later
P24 user filters.

A definition is {"kind": <name>, ...params}. `build_queryset` returns a User queryset of
learners (active, not staff) built from EXISTS subqueries only: one SQL statement, no per-user
queries. Unknown kinds and bad params raise ValueError; nothing from a definition reaches SQL
except through the ORM.

"Activity" means any of: a sign-in (User.last_login), an enrolment touched
(CourseEnrollment.last_accessed_at, which is auto_now so any save counts), or a presence
beat (LearnerDailyPresence.last_seen, only filled while OPS_LIVE_TRACKING_ENABLED is on).
shortcut: no dedicated last-activity column yet; add one if these three signals prove too loose.
"""

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db.models import Count, Exists, OuterRef, Q
from django.utils import timezone

MAX_DAYS = 365
LANGUAGES = ("en", "ar")

# Segments that need data the platform does not collect yet. Listed, never faked.
NOT_AVAILABLE = {
    "email_opened_or_clicked": "no email open or click tracking exists yet",
    "stuck_on_lesson": "no per-lesson stall signal is stored yet",
    "churn_risk_score": "no risk model or score is stored yet",
    "never_paid_after_trial": "no trial state is stored yet",
}


def _int(definition, key, lo, hi, default=None):
    value = definition.get(key, default)
    if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
        raise ValueError(f"{key} must be a whole number from {lo} to {hi}")
    return value


def validate_definition(definition):
    """Return a clean copy of `definition` or raise ValueError."""
    if not isinstance(definition, dict):
        raise ValueError("definition must be an object")
    kind = definition.get("kind")
    if kind == "never_activated" or kind == "completed_no_certificate":
        return {"kind": kind}
    if kind == "inactive":
        return {"kind": kind, "days": _int(definition, "days", 1, MAX_DAYS)}
    if kind == "near_completion":
        return {"kind": kind, "min_progress": _int(definition, "min_progress", 1, 99, 80)}
    if kind == "by_course":
        return {"kind": kind, "course_id": _int(definition, "course_id", 1, 2**31 - 1)}
    if kind == "by_package":
        return {"kind": kind, "package_id": _int(definition, "package_id", 1, 2**31 - 1)}
    if kind == "tag":  # a list people are added to (the people import adds the tag)
        return {"kind": kind, "tag_id": _int(definition, "tag_id", 1, 2**31 - 1)}
    if kind == "by_language":
        lang = definition.get("language")
        if lang not in LANGUAGES:
            raise ValueError("language must be one of " + ", ".join(LANGUAGES))
        return {"kind": kind, "language": lang}
    # C2 (P20-A1 T7): the rest of the spec list.
    if kind == "payment_failed":
        return {"kind": kind, "days": _int(definition, "days", 1, MAX_DAYS, 30)}
    if kind == "abandoned_checkout":
        return {"kind": kind, "hours": _int(definition, "hours", 1, 24 * 30, 24),
                "days": _int(definition, "days", 1, MAX_DAYS, 30)}
    if kind == "low_quiz_scores":
        return {"kind": kind, "max_score": _int(definition, "max_score", 1, 100, 50),
                "days": _int(definition, "days", 1, MAX_DAYS, 30)}
    if kind == "missed_sessions":
        return {"kind": kind, "min_missed": _int(definition, "min_missed", 1, 50, 1),
                "days": _int(definition, "days", 1, MAX_DAYS, 30)}
    if kind == "by_program":
        return {"kind": kind, "program_id": _int(definition, "program_id", 1, 2**31 - 1)}
    if kind == "by_cohort":
        return {"kind": kind, "cohort_id": _int(definition, "cohort_id", 1, 2**31 - 1)}
    raise ValueError("unknown segment kind")


def _ever_active():
    from api.analytics.models import LearnerDailyPresence
    from api.courses.models import CourseEnrollment

    return (
        Q(last_login__isnull=False)
        | Exists(CourseEnrollment.objects.filter(user=OuterRef("pk")))
        | Exists(LearnerDailyPresence.objects.filter(user=OuterRef("pk")))
    )


def _active_since(cutoff):
    from api.analytics.models import LearnerDailyPresence
    from api.courses.models import CourseEnrollment

    return (
        Q(last_login__gte=cutoff)
        | Exists(CourseEnrollment.objects.filter(user=OuterRef("pk"), last_accessed_at__gte=cutoff))
        | Exists(LearnerDailyPresence.objects.filter(user=OuterRef("pk"), last_seen__gte=cutoff))
    )


def build_queryset(definition, now=None):
    """Users matching `definition`, newest account first. One SQL statement."""
    from api.billing.models import UserPackage
    from api.courses.models import AssessmentAttempt, Certificate, CourseEnrollment
    from api.payments.models import Order
    from api.programs.models import ProgramEnrollment
    from api.users.models import UserTagLink

    d = validate_definition(definition)
    now = now or timezone.now()
    users = get_user_model().objects.filter(is_active=True, is_staff=False)
    kind = d["kind"]
    if kind == "never_activated":
        users = users.exclude(_ever_active())
    elif kind == "inactive":
        users = users.filter(_ever_active()).exclude(_active_since(now - timedelta(days=d["days"])))
    elif kind == "near_completion":
        users = users.filter(
            Exists(
                CourseEnrollment.objects.filter(
                    user=OuterRef("pk"),
                    status="active",
                    progress_percentage__gte=d["min_progress"],
                    progress_percentage__lt=100,
                )
            )
        )
    elif kind == "completed_no_certificate":
        certified = Certificate.objects.filter(
            user=OuterRef("user"), course=OuterRef("course"), is_revoked=False
        )
        done = CourseEnrollment.objects.filter(user=OuterRef("pk"), status="completed").exclude(
            Exists(certified)
        )
        users = users.filter(Exists(done))
    elif kind == "by_course":
        users = users.filter(
            Exists(
                CourseEnrollment.objects.filter(
                    user=OuterRef("pk"), course_id=d["course_id"], status__in=("active", "completed")
                )
            )
        )
    elif kind == "by_package":
        held = UserPackage.objects.filter(
            user=OuterRef("pk"), package_id=d["package_id"], status__in=("active", "grace")
        ).filter(Q(ends_at__isnull=True) | Q(ends_at__gt=now))
        users = users.filter(Exists(held))
    elif kind == "tag":
        users = users.filter(Exists(UserTagLink.objects.filter(user=OuterRef("pk"), tag_id=d["tag_id"])))
    elif kind == "by_language":
        users = users.filter(profile__language=d["language"])
    elif kind == "payment_failed":
        users = users.filter(Exists(Order.objects.filter(
            user=OuterRef("pk"), status="failed", created_at__gte=now - timedelta(days=d["days"]))))
    elif kind == "abandoned_checkout":
        # An unpaid order (or a cancelled one) that is old enough, with no paid order made after it.
        later_paid = Order.objects.filter(
            user=OuterRef("user"), status="paid", created_at__gte=OuterRef("created_at"))
        left = Order.objects.filter(
            user=OuterRef("pk"),
            status__in=("created", "pending", "requires_action", "processing", "cancelled"),
            created_at__lte=now - timedelta(hours=d["hours"]),
            created_at__gte=now - timedelta(days=d["days"]),
        ).exclude(Exists(later_paid))
        users = users.filter(Exists(left))
    elif kind == "low_quiz_scores":
        users = users.filter(Exists(AssessmentAttempt.objects.filter(
            user=OuterRef("pk"), status__in=("submitted", "passed", "failed"),
            score__lt=d["max_score"], submitted_at__gte=now - timedelta(days=d["days"]))))
    elif kind == "missed_sessions":
        # Only sessions where staff marked the learner absent. No mark means nothing is claimed.
        users = users.annotate(_missed=Count("session_attendance", filter=Q(
            session_attendance__status="absent",
            session_attendance__session__is_cancelled=False,
            session_attendance__session__starts_at__gte=now - timedelta(days=d["days"]),
            session_attendance__session__starts_at__lte=now,
        ))).filter(_missed__gte=d["min_missed"])
    elif kind == "by_program":
        users = users.filter(Exists(ProgramEnrollment.objects.filter(
            user=OuterRef("pk"), program_id=d["program_id"], status__in=("active", "completed"))))
    elif kind == "by_cohort":
        users = users.filter(Exists(ProgramEnrollment.objects.filter(
            user=OuterRef("pk"), cohort_id=d["cohort_id"], status__in=("active", "completed"))))
    return users.order_by("-date_joined", "-pk")


def count(definition, now=None):
    return build_queryset(definition, now).count()

