"""T-21b: monthly Education report.

Numbers only. No names, e-mails or user ids. No network calls. Nothing is sent.
"""

from datetime import datetime
from zoneinfo import ZoneInfo

from django.conf import settings
from django.db.models import Count, Sum


def month_range(year, month):
    """Return (start, end) as aware datetimes in the site time zone (settings.TIME_ZONE,
    Africa/Cairo); end is the first instant of the next month."""
    tz = ZoneInfo(settings.TIME_ZONE)
    start = datetime(year, month, 1, tzinfo=tz)
    if month == 12:
        end = datetime(year + 1, 1, 1, tzinfo=tz)
    else:
        end = datetime(year, month + 1, 1, tzinfo=tz)
    return start, end


def build_report(year, month):
    from api.courses.models import CourseEnrollment
    from api.gamification.models import UserBadge, XPTransaction
    from api.payments.models import Order, Refund

    start, end = month_range(year, month)

    enrolled = CourseEnrollment.objects.filter(enrolled_at__gte=start, enrolled_at__lt=end)
    completed = CourseEnrollment.objects.filter(completed_at__gte=start, completed_at__lt=end)
    xp = XPTransaction.objects.filter(created_at__gte=start, created_at__lt=end)
    # Paid in this month, even if refunded later (refunds are counted on their own below).
    paid = Order.objects.filter(
        status__in=("paid", "partially_refunded", "refunded"), paid_at__gte=start, paid_at__lt=end
    )
    refunds = {
        row["currency"]: row["minor"] or 0
        for row in Refund.objects.filter(status="completed", updated_at__gte=start, updated_at__lt=end)
        .values("currency").annotate(minor=Sum("amount_minor")).order_by("currency")
    }

    top_courses = list(
        enrolled.values("course_id", "course__title")
        .annotate(enrolments=Count("id"))
        .order_by("-enrolments", "course_id")[:5]
    )
    revenue = {
        row["currency"]: row["minor"] or 0
        for row in paid.values("currency").annotate(minor=Sum("amount_minor")).order_by("currency")
    }

    return {
        "period": f"{year:04d}-{month:02d}",
        "scope": "education",
        "learning": {
            "new_enrolments": enrolled.count(),
            "completions": completed.count(),
            "active_learners": xp.values("user").distinct().count(),
            "xp_awarded": xp.aggregate(t=Sum("amount"))["t"] or 0,
            "badges_earned": UserBadge.objects.filter(
                earned_at__gte=start, earned_at__lt=end
            ).count(),
        },
        "sales": {
            "paid_orders": paid.count(),
            "revenue_minor_by_currency": revenue,
            "refunds_minor_by_currency": refunds,  # completed refunds, by last update in the month
        },
        "top_courses": [
            {"course_id": r["course_id"], "title": r["course__title"], "enrolments": r["enrolments"]}
            for r in top_courses
        ],
    }
