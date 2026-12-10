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
TEXT_EN = "Your plan does not include this course."
TEXT_AR = "باقتك الحالية لا تشمل هذه الدورة."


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


def _lang(request):
    from .serializers import get_lang

    return get_lang({"request": request}) if request is not None else "en"


def evaluate(request, course):
    """None when the gate does not apply (flag off, staff, instructor). Else the AccessDecision."""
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
    memo[key] = result
    return result


def deny(request):
    from services import entitlements

    return CourseAccessLocked(entitlements.upsell_for(entitlements.COURSE_PACKAGE_FEATURE), _lang(request))


def require_course_access(request, course):
    """Raise CourseAccessLocked (403) when the flag is on and the user may not open the course."""
    decision = evaluate(request, course)
    if decision is not None and not decision.allowed:
        raise deny(request)
