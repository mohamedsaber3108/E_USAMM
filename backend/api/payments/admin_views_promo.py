"""Staff API for promo batch tools (P07-S2-T11). 404 while PROMO_BATCH_TOOLS_ENABLED is off."""
from django.db import transaction
from django.utils.dateparse import parse_datetime
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from api.core import audit

from . import promo_batch
from .models import PromoCode
from .permissions import CanEditPricing


def _off():
    return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)


def _int(value, default):
    if value in (None, ""):
        return default
    if isinstance(value, bool):
        raise promo_batch.BatchError("Whole numbers only.")
    try:
        return int(value)
    except (TypeError, ValueError, OverflowError):
        raise promo_batch.BatchError("Whole numbers only.")


def _dt(value):
    if not value:
        return None
    try:
        parsed = parse_datetime(str(value))
    except ValueError:
        parsed = None
    if parsed is None:
        raise promo_batch.BatchError("Dates must be ISO 8601.")
    return parsed


class PromoBatchView(APIView):
    """POST /api/v1/payments/admin/promo/batch/ - make many codes. GET shows the limits."""

    permission_classes = [CanEditPricing]

    def get(self, request):
        if not promo_batch.enabled():
            return _off()
        return Response({
            "max_count": promo_batch.MAX_BATCH,
            "stacking_rule": promo_batch.STACKING_RULE,
            "code_length": promo_batch.CODE_LENGTH,
        })

    def post(self, request):
        if not promo_batch.enabled():
            return _off()
        d = request.data
        try:
            with transaction.atomic():
                codes = promo_batch.generate_batch(
                    count=_int(d.get("count"), 0),
                    prefix=d.get("prefix", ""),
                    discount_type=d.get("discount_type", ""),
                    discount_value=d.get("discount_value"),
                    currency=(d.get("currency") or "EGP").upper(),
                    min_order_amount=d.get("min_order_amount") or 0,
                    max_uses=_int(d.get("max_uses"), 1),
                    per_user_limit=_int(d.get("per_user_limit"), 1),
                    starts_at=_dt(d.get("starts_at")),
                    expires_at=_dt(d.get("expires_at")),
                )
                first = PromoCode.objects.get(code=codes[0])
                audit.record(
                    request.user, "promo_batch_create", "PromoCode",
                    object_repr=f"{len(codes)} codes",
                    # Validated values read back from the saved row, never the raw request.
                    changes={
                        "count": len(codes), "prefix": promo_batch._clean_prefix(d.get("prefix", "")),
                        "discount_type": first.discount_type,
                        "discount_value": str(first.discount_value),
                        "max_uses": first.max_uses, "per_user_limit": first.per_user_limit,
                    },
                    request=request,
                )
        except promo_batch.BatchError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response({"count": len(codes), "codes": codes}, status=status.HTTP_201_CREATED)


class PromoImpactView(APIView):
    """GET /api/v1/payments/admin/promo/impact/ - cost of a discount on the last N days of orders."""

    permission_classes = [CanEditPricing]

    def get(self, request):
        if not promo_batch.enabled():
            return _off()
        p = request.query_params
        try:
            return Response(promo_batch.impact_preview(
                discount_type=p.get("discount_type", ""),
                discount_value=p.get("discount_value"),
                min_order_amount=p.get("min_order_amount") or 0,
                days=_int(p.get("days"), 30),
            ))
        except promo_batch.BatchError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
