"""Funnel routes (P07-S2-T14). Both answer 404 while PAYMENT_FUNNEL_ENABLED is off."""
from django.conf import settings
from rest_framework import serializers, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import SimpleRateThrottle
from rest_framework.views import APIView

from . import funnel
from .permissions import CanViewPayments


class FunnelEventThrottle(SimpleRateThrottle):
    scope = "payment_funnel"

    def get_rate(self):
        return getattr(settings, "PAYMENT_FUNNEL_THROTTLE_RATE", "60/min")

    def get_cache_key(self, request, view):
        user = getattr(request, "user", None)
        if user is None or not user.is_authenticated:
            return None
        return self.cache_format % {"scope": self.scope, "ident": f"u{user.pk}"}


class FunnelEventSerializer(serializers.Serializer):
    stage = serializers.ChoiceField(choices=list(funnel.CLIENT_STAGES))
    item_type = serializers.ChoiceField(choices=["course", "bundle", "bundle_v2"])
    item_id = serializers.IntegerField(min_value=1)


def _off():
    return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)


class FunnelEventView(APIView):
    """POST /api/v1/payments/funnel/ - the checkout page reports that the price was shown."""

    permission_classes = [IsAuthenticated]
    throttle_classes = [FunnelEventThrottle]

    def post(self, request):
        if not funnel.enabled():
            return _off()
        s = FunnelEventSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data
        funnel.record(d["stage"], request.user, item_type=d["item_type"], item_id=d["item_id"])
        return Response(status=status.HTTP_204_NO_CONTENT)


class FunnelReportView(APIView):
    """GET /api/v1/payments/admin/finance/funnel/?days=30 - counts per stage."""

    permission_classes = [CanViewPayments]

    def get(self, request):
        if not funnel.enabled():
            return _off()
        try:
            days = int(request.query_params.get("days", 30))
        except ValueError:
            days = 30
        return Response(funnel.report(days=max(1, min(days, 365))))
