"""Public read of the landing page section registry (P07-S2-T07).

Anonymous by design: the landing page is public. Read only, no cookies used
(no authentication classes), throttled per client IP, returns only whether a section
shows, where, and its public titles and link. Drafts are not secret, but nothing
else is exposed (no ids, no history, no timestamps).
"""

from django.utils import timezone
from rest_framework.decorators import api_view, authentication_classes, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .models import LandingSection
from .throttles import LandingSectionsThrottle


@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
@throttle_classes([LandingSectionsThrottle])
def landing_sections(request):
    now = timezone.now()
    rows = [
        {
            "key": s.key, "position": s.position, "visible": s.is_visible(now),
            "title_en": s.title_en, "title_ar": s.title_ar, "cta_url": s.cta_url,
        }
        for s in LandingSection.objects.all()
    ]
    return Response({"sections": rows})
