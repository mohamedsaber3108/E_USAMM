"""P19-A3-T5: price band SUGGESTION for a program. Read only.

Writes nothing and never touches a live price. The admin sets the price.
Basis: the sum of the paid course prices inside the program, and the median
EGP per hour of published paid courses (comparables). Both are whole EGP.
The approved price ladder (P13A) is shown as a hint only. Free-form prices stay valid.

shortcut: simple median rule with a fixed spread; replace with market data later.
"""
from decimal import Decimal
from statistics import median

from api.courses.models import Course
from api.payments.pricing import approved_price_points, is_free_course

SPREAD = Decimal("0.2")  # band is the mid price minus and plus 20%


def _paid(course):
    return not is_free_course(course.pricing_type, course.price)


def suggest(program):
    paid_items = [
        i.course for i in program.items.select_related("course").order_by("order")
        if i.course_id and _paid(i.course)
    ]
    items_sum = sum((Decimal(c.price) for c in paid_items), Decimal(0))
    rates = [
        Decimal(c.price) / c.duration_hours
        for c in Course.objects.filter(status="published", duration_hours__gt=0).iterator()
        if _paid(c)
    ]
    per_hour = Decimal(str(median(rates))) if rates else None
    by_hours = per_hour * program.duration_hours if per_hour and program.duration_hours else None
    basis = [x for x in (items_sum or None, by_hours) if x]
    ladder = list(approved_price_points())
    if not program.duration_hours and not items_sum:
        # duration_hours may be NULL or 0: no hours basis, and no paid items to fall back on.
        return {
            "suggestion_only": True, "currency": "EGP", "low": None, "mid": None, "high": None,
            "basis": {"items_sum": 0, "per_hour": None, "comparable_courses": len(rates)},
            "ladder": ladder, "reason": "duration_missing",
            "reason_en": "Set the program duration in hours to get a price band.",
            "reason_ar": "حدد مدة البرنامج بالساعات للحصول على نطاق سعر.",
        }
    if not basis:
        return {
            "suggestion_only": True, "currency": "EGP", "low": None, "mid": None, "high": None,
            "basis": {"items_sum": 0, "per_hour": None, "comparable_courses": len(rates)},
            "ladder": ladder, "reason": "no_price_data",
        }
    mid = sum(basis) / len(basis)
    low = max(int(mid * (1 - SPREAD)), 1)
    high = max(int(mid * (1 + SPREAD)), low)
    return {
        "suggestion_only": True, "currency": "EGP", "low": low, "mid": int(mid), "high": high,
        "basis": {
            "items_sum": int(items_sum), "per_hour": int(per_hour) if per_hour else None,
            "comparable_courses": len(rates),
        },
        "ladder": ladder, "reason": "",
    }
