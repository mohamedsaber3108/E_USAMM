"""E0-2: real numbers for the public pages, cached so the landing page stays cheap."""
from django.core.cache import cache
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

CACHE_KEY = "public_counters:v1"
CACHE_SECONDS = 600


def compute_counters():
    from api.courses.models import Card, Course, CourseCategory

    public = Course.objects.filter(status="published", is_internal=False)
    return {
        "courses": public.count(),
        "cards": Card.objects.filter(course__in=public).count(),
        "categories": CourseCategory.objects.filter(
            is_active=True, courses__in=public
        ).distinct().count(),
    }


@api_view(["GET"])
@permission_classes([AllowAny])
def public_counters(request):
    data = cache.get(CACHE_KEY)
    if data is None:
        data = compute_counters()
        cache.set(CACHE_KEY, data, CACHE_SECONDS)
    return Response(data)
