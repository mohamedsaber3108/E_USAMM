"""P13C T3: public packages list. Anonymous read, behind the pricing.packages_public switch."""

from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from api.admin_ai import flags

from .pricing_read import PUBLIC_FLAG, public_packages


class PublicPackagesView(APIView):
    """GET: active packages with public features and the prices in force now. Switch off: empty list."""

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = []

    def get(self, request):
        if not flags.is_enabled(PUBLIC_FLAG):
            return Response([])
        return Response(public_packages())
