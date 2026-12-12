"""Public read of the landing page section registry (P07-S2-T07).

Anonymous by design: the landing page is public. Read only, no cookies used
(no authentication classes), throttled per client IP. Sections that are live (enabled,
inside the schedule window) return position, titles and link. Any other section
returns only its key and visible=false. No ids, history or timestamps.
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
    rows = []
    for s in LandingSection.objects.all():
        if s.is_visible(now):
            rows.append({
                "key": s.key, "position": s.position, "visible": True,
                "title_en": s.title_en, "title_ar": s.title_ar, "cta_url": s.cta_url,
            })
        else:
            # The page must know to leave the block out, but disabled or not yet live copy and links stay private.
            rows.append({"key": s.key, "visible": False})
    return Response({"sections": rows})
