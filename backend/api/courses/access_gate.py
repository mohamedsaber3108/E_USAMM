"""P13B T5-T7, S2-T07, T08: enrol and course reads ask services.entitlements.can_access_course.

Flag entitlements.course_access is off by default. Off: every function here does nothing,
so each view answers exactly as before. On: a learner without access gets a 403 with
EN and AR text, a stable code and an upsell hint (package codes from the registry, no prices).
Reading never counts usage: only can_access_course is called, never consume().
"""

import logging

from rest_framework.exceptions import APIException

logger = logging.getLogger(__name__)

FLAG = "entitlements.course_access"
CODE = "course_access_locked"
UPSELL_KEY = "course.package_upgrade"
TEXT_EN = "Your access to this course is not active."
TEXT_AR = "وصولك إلى هذه الدورة غير مفعّل."


class CourseAccessLocked(APIException):
    status_code = 403
    default_detail = TEXT_EN
    default_code = CODE

    def __init__(self, upsell=None, lang="en"):
        super().__init__()
        self.detail = {
            "detail": TEXT_AR if lang == "ar" else TEXT_EN,
            "detail_en": TEXT_EN,
            "detail_ar": TEXT_AR,
            "code": CODE,
            "upsell_key": UPSELL_KEY,
            "upsell": list(upsell or []),
        }


def _on(user):
    from api.admin_ai.flags import is_enabled

    try:
        return is_enabled(FLAG, user)
    except Exception:
        logger.exception("%s flag read failed; not enforcing", FLAG)
        return False


def _exempt(user, course):
    """Staff and the course's own instructor always pass."""
    return bool(getattr(user, "is_staff", False)) or (
        course.instructor_id is not None and course.instructor_id == getattr(user, "pk", None)
    )


def _is_read(request):
    return getattr(request, "method", "POST") in ("GET", "HEAD", "OPTIONS")


def owns_course(user, course):
    """True when a paid (or part-refunded) order for this course exists. A full refund does not count.
    Bundle buyers are handled in entitlements.can_access_course (owns_course_via_bundle)."""
    from api.payments.models import Order

    return Order.objects.filter(
        user=user, course=course, status__in=("paid", "partially_refunded")
    ).exists()


def _lang(request):
    from .serializers import get_lang

    return get_lang({"request": request}) if request is not None else "en"


def evaluate(request, course):
    """None when the gate does not apply (flag off, staff, instructor). Else the AccessDecision."""
    if course is None:  # e.g. a tutor session whose course is gone: not course-gated
        return None
    user = request.user
    # Per-request memo keyed by (user, course): a page that calls the gate many times asks once.
    memo = getattr(request, "_course_access_memo", None)
    if memo is None:
        memo = {}
        try:
            request._course_access_memo = memo
        except AttributeError:  # shortcut: a request object that refuses attributes just skips the memo
            pass
    key = (getattr(user, "pk", None), course.pk)
    if key in memo:
        return memo[key]
    if not _on(user) or _exempt(user, course):
        result = None
    else:
        from services import entitlements

        result = entitlements.can_access_course(user, course)
        if not result.allowed and _is_read(request) and owns_course(user, course):
            # Product decision (reversible): bought or granted stays readable after a drop.
            # Writes (submit, start, tutor, card progress) still need real access.
            result = entitlements.AccessDecision("purchased")
    memo[key] = result
    return result


def deny(request):
    from services import entitlements

    return CourseAccessLocked(entitlements.upsell_for(entitlements.COURSE_PACKAGE_FEATURE), _lang(request))


def feature_on(user, key):
    """True when the user's package includes the boolean feature key. H5P (P27-08a) asks here, so the
    courses app keeps one place that reaches the entitlement resolver."""
    from services import entitlements

    return entitlements.has(user, key)


def enforce_feature(user, key, units=1, idempotency_key=None):
    """Count units of a metered feature. Raises EntitlementDenied (402) at the cap, only when the flag
    entitlements.enforce is on. Review (J02) asks here, so only allowed modules reach the resolver."""
    from services import entitlements

    return entitlements.enforce(user, key, units=units, idempotency_key=idempotency_key)


def require_course_access(request, course):
    """Raise CourseAccessLocked (403) when the flag is on and the user may not open the course."""
    decision = evaluate(request, course)
    if decision is not None and not decision.allowed:
        raise deny(request)
