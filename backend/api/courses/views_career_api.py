"""T-15: read-only course API for Career.

Auth: header X-Career-Key must equal settings.CAREER_API_KEY (env CAREER_API_KEY).
Empty key means the API is off (503). User key for enrolments is the verified email.
"""
import hmac

from allauth.account.models import EmailAddress
from django.conf import settings
from django.contrib.auth import get_user_model
from django.db.models import Q
from rest_framework import status
from rest_framework.exceptions import APIException, Throttled
from rest_framework.permissions import BasePermission
from rest_framework.response import Response
from rest_framework.throttling import SimpleRateThrottle
from rest_framework.views import APIView

from api.core.decorators import client_ip

from .models import Course, CourseEnrollment

User = get_user_model()


class CareerApiOff(APIException):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    default_detail = "The course service is switched off right now."
    default_code = "career_api_off"


MIN_KEY_LENGTH = 32


class CareerApiThrottle(SimpleRateThrottle):
    """Shared bucket for calls with the right key (one service, not per user)."""

    scope = "career_api"

    def get_rate(self):
        return getattr(settings, "CAREER_API_RATE", "120/min")

    def get_cache_key(self, request, view):
        return "throttle_career_api"


class CareerBadKeyThrottle(SimpleRateThrottle):
    """Per-IP bucket for wrong keys, so guessing cannot lock Career out."""

    scope = "career_api_bad_key"

    def get_rate(self):
        return getattr(settings, "CAREER_API_BAD_KEY_RATE", "10/min")

    def get_cache_key(self, request, view):
        return "throttle_career_api_bad_%s" % client_ip(request)


class CareerKeyPermission(BasePermission):
    message = "Invalid service key."

    def has_permission(self, request, view):
        expected = getattr(settings, "CAREER_API_KEY", "")
        if len(expected) < MIN_KEY_LENGTH:  # empty or too short: treat as off
            raise CareerApiOff()
        given = request.headers.get("X-Career-Key", "")
        if hmac.compare_digest(given.encode(), expected.encode()):
            throttle = CareerApiThrottle()
        else:
            throttle = CareerBadKeyThrottle()
            if throttle.allow_request(request, view):
                return False
            raise Throttled(wait=throttle.wait())
        if not throttle.allow_request(request, view):
            raise Throttled(wait=throttle.wait())
        return True


def _int(value, default, low, high):
    try:
        return max(low, min(high, int(value)))
    except (TypeError, ValueError):
        return default


class _CareerBase(APIView):
    authentication_classes = []  # no cookies, so no CSRF surface
    permission_classes = [CareerKeyPermission]
    throttle_classes = []  # throttling is done in the permission


class CareerCourseListView(_CareerBase):
    def get(self, request):
        qs = Course.objects.filter(status="published", is_internal=False).select_related("category").order_by("title", "id")
        q = request.query_params.get("q", "").strip()[:100]
        if q:
            qs = qs.filter(
                Q(title__icontains=q) | Q(title_ar__icontains=q)
                | Q(subtitle__icontains=q) | Q(category__name__icontains=q)
            )
        limit = _int(request.query_params.get("limit"), 20, 1, 50)
        offset = _int(request.query_params.get("offset"), 0, 0, 100000)
        rows = [
            {
                "slug": c.slug,
                "title": c.title,
                "title_ar": c.title_ar,
                "subtitle": c.subtitle,
                "category": c.category.name,
                "difficulty": c.difficulty,
                "duration_hours": c.duration_hours,
                "language": c.language,
                "pricing_type": c.pricing_type,
                "price": str(c.price),
                "currency": c.currency,
                "skills_covered": c.skills_covered,
            }
            for c in qs[offset:offset + limit]
        ]
        return Response({"count": qs.count(), "results": rows})


class CareerEnrollmentLookupView(_CareerBase):
    """POST so the email never sits in a URL or access log."""

    def post(self, request):
        data = request.data if hasattr(request.data, "get") else {}
        email = data.get("email")
        if not isinstance(email, str) or "@" not in email or len(email) > 254:
            return Response({"detail": "A valid email is required."}, status=400)
        email = email.strip()
        user = User.objects.filter(email__iexact=email).first()
        verified = bool(user) and EmailAddress.objects.filter(
            user=user, email__iexact=email, verified=True).exists()
        rows = []
        if verified:
            enrols = CourseEnrollment.objects.filter(
                user=user, course__status="published").select_related("course")
            rows = [
                {
                    "course_slug": e.course.slug,
                    "course_title": e.course.title,
                    "status": e.status,
                    "progress_percentage": str(e.progress_percentage),
                    "enrolled_at": e.enrolled_at.isoformat(),
                    "completed_at": e.completed_at.isoformat() if e.completed_at else None,
                }
                for e in enrols
            ]
        return Response({"results": rows})  # same shape for unknown and unverified
