"""
Payments API.

Flow:
  1. POST /api/v1/payments/checkout/    -> creates an Order + provider checkout
  2. user pays via the provider (or admin confirms, for the manual gateway)
  3. provider webhook  -> POST /api/v1/payments/webhook/<provider>/  (settles order)
     OR admin/manual   -> POST /api/v1/payments/orders/<id>/confirm/ (staff only)
  4. Order.mark_paid() grants entitlement (enrollment) idempotently
  5. GET /api/v1/payments/orders/       -> user's order history
"""

import logging
from decimal import Decimal

from rest_framework import status, viewsets, mixins
from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.permissions import IsAuthenticated, AllowAny, IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from api.courses.models import Course, CourseBundle, CourseEnrollment
from .models import Order, Transaction
from .serializers import OrderSerializer, CheckoutRequestSerializer
from .gateways import get_gateway, available_providers

logger = logging.getLogger(__name__)


class CheckoutView(APIView):
    """Create an order for a course/bundle and start a provider checkout."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = CheckoutRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        item_type = data["item_type"]
        item_id = data["item_id"]
        provider = data.get("provider") or None

        # Idempotency: a repeated POST with the same key (e.g. page refresh)
        # returns the existing order instead of creating a duplicate charge.
        idempotency_key = (
            request.headers.get("Idempotency-Key")
            or request.data.get("idempotency_key")
            or ""
        ).strip()[:80]
        if idempotency_key:
            existing = Order.objects.filter(
                user=request.user, idempotency_key=idempotency_key
            ).order_by("-created_at").first()
            if existing:
                return Response(
                    {"order": OrderSerializer(existing).data, "idempotent_replay": True},
                    status=status.HTTP_200_OK,
                )

        # Resolve the item and its price.
        if item_type == "course":
            try:
                item = Course.objects.get(pk=item_id, status="published")
            except Course.DoesNotExist:
                return Response({"detail": "Course not found."}, status=status.HTTP_404_NOT_FOUND)
            already = CourseEnrollment.objects.filter(user=request.user, course=item).exists()
        else:
            try:
                item = CourseBundle.objects.get(pk=item_id, is_active=True)
            except CourseBundle.DoesNotExist:
                return Response({"detail": "Bundle not found."}, status=status.HTTP_404_NOT_FOUND)
            # A bundle is "owned" only if enrolled in every course it contains.
            course_ids = list(item.courses.values_list("id", flat=True))
            owned = CourseEnrollment.objects.filter(
                user=request.user, course_id__in=course_ids
            ).count()
            already = bool(course_ids) and owned >= len(course_ids)

        if already:
            return Response(
                {"detail": "You already have access to this item."},
                status=status.HTTP_409_CONFLICT,
            )

        price = Decimal(item.price or 0)
        is_free = getattr(item, "pricing_type", "free") == "free" or price <= 0

        # Server-side currency verification — the frontend NEVER decides currency.
        # We take it from the product (DB), validate it against enabled currencies,
        # and fall back to the platform base currency (EGP).
        from django.conf import settings as dj_settings
        item_currency = (getattr(item, "currency", None) or dj_settings.PLATFORM_BASE_CURRENCY).upper()
        if item_currency not in dj_settings.PLATFORM_ENABLED_CURRENCIES:
            item_currency = dj_settings.PLATFORM_BASE_CURRENCY

        # Free items: grant immediately, no payment.
        if is_free:
            order = Order.objects.create(
                user=request.user,
                item_type=item_type,
                course=item if item_type == "course" else None,
                bundle=item if item_type == "bundle" else None,
                amount=Decimal("0.00"),
                currency=item_currency,
                provider="manual",
                status="pending",
                idempotency_key=idempotency_key,
            )
            order.mark_paid(provider_reference=f"free-{order.id}")
            return Response(
                {
                    "order": OrderSerializer(order).data,
                    "checkout": {"free": True},
                },
                status=status.HTTP_201_CREATED,
            )

        # Paid item: create the order and a provider checkout.
        gateway = get_gateway(provider)
        order = Order.objects.create(
            user=request.user,
            item_type=item_type,
            course=item if item_type == "course" else None,
            bundle=item if item_type == "bundle" else None,
            amount=price,
            currency=item_currency,
            provider=gateway.provider_id,
            status="pending",
            idempotency_key=idempotency_key,
        )

        try:
            session = gateway.create_checkout(order)
        except NotImplementedError as e:
            # Provider not configured yet — keep the order as a record and tell the client.
            logger.info("Checkout provider not configured: %s", e)
            return Response(
                {
                    "order": OrderSerializer(order).data,
                    "detail": str(e),
                    "available_providers": available_providers(),
                },
                status=status.HTTP_501_NOT_IMPLEMENTED,
            )

        if session.provider_reference:
            order.provider_reference = session.provider_reference
            order.status = "processing"
            order.save(update_fields=["provider_reference", "status", "updated_at"])

        return Response(
            {
                "order": OrderSerializer(order).data,
                "checkout": {
                    "provider": session.provider,
                    "redirect_url": session.redirect_url,
                    "client_secret": session.client_secret,
                    "provider_reference": session.provider_reference,
                    "extra": session.extra or {},
                },
            },
            status=status.HTTP_201_CREATED,
        )


class OrderViewSet(mixins.RetrieveModelMixin, mixins.ListModelMixin, viewsets.GenericViewSet):
    """A user's own orders (read-only) + a staff-only manual confirm action."""

    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Order.objects.none()
        user = self.request.user
        qs = Order.objects.all().prefetch_related("transactions")
        # Staff see all; users see only their own.
        if user.is_staff or user.is_superuser:
            return qs
        return qs.filter(user=user)

    @action(detail=True, methods=["post"], permission_classes=[IsAdminUser])
    def confirm(self, request, pk=None):
        """
        Staff-only manual settlement (bank transfer / cash / offline).
        Idempotent — safe to call more than once.
        """
        order = self.get_object()
        if order.status == "paid":
            return Response(OrderSerializer(order).data)

        reference = request.data.get("reference", f"manual-{order.id}")
        Transaction.objects.create(
            order=order,
            provider="manual",
            provider_txn_id=reference,
            status="succeeded",
            amount=order.amount,
            currency=order.currency,
            raw_response={"confirmed_by": request.user.email},
        )
        order.mark_paid(provider_reference=reference)
        return Response(OrderSerializer(order).data)


@api_view(["POST"])
@permission_classes([AllowAny])
def payment_webhook(request, provider):
    """
    Provider webhook endpoint: POST /api/v1/payments/webhook/<provider>/.
    The gateway verifies the signature and returns the settled order id.
    Open (AllowAny) because providers call it server-to-server — security comes
    from the gateway's signature verification, NOT from auth.
    """
    import hashlib
    from .models import WebhookEvent

    gateway = get_gateway(provider)

    # Replay protection + idempotency. Providers may redeliver the same event;
    # we dedup on (provider, event_id). event_id comes from a provider header or
    # a hash of the raw body as a fallback.
    raw_body = request.body or b""
    payload_hash = hashlib.sha256(raw_body).hexdigest()
    event_id = (
        request.headers.get("X-Event-Id")
        or request.headers.get("Idempotency-Key")
        or payload_hash
    )[:255]

    event, created = WebhookEvent.objects.get_or_create(
        provider=provider,
        event_id=event_id,
        defaults={"payload_hash": payload_hash},
    )
    if not created and event.processed:
        # Already handled — acknowledge without reprocessing (prevents replay).
        return Response({"detail": "Duplicate event ignored."}, status=status.HTTP_200_OK)

    try:
        order_id = gateway.handle_webhook(request)
    except NotImplementedError:
        return Response(
            {"detail": f"Provider '{provider}' webhook not configured."},
            status=status.HTTP_501_NOT_IMPLEMENTED,
        )
    except Exception as e:
        logger.error("Webhook error for provider %s: %s", provider, e, exc_info=True)
        # Return 400 so the provider retries.
        return Response({"detail": "Webhook processing failed."}, status=status.HTTP_400_BAD_REQUEST)

    # The gateway verified the signature if it returned an order id.
    event.signature_valid = True

    if not order_id:
        event.processed = True
        event.save(update_fields=["signature_valid", "processed", "updated_at"])
        return Response({"detail": "Ignored."}, status=status.HTTP_200_OK)

    try:
        order = Order.objects.get(pk=order_id)
    except Order.DoesNotExist:
        event.processed = True
        event.save(update_fields=["signature_valid", "processed", "updated_at"])
        return Response({"detail": "Order not found."}, status=status.HTTP_404_NOT_FOUND)

    # The gateway is expected to have already recorded a succeeded Transaction;
    # settle the order (idempotent).
    order.mark_paid(provider_reference=order.provider_reference)

    event.order = order
    event.processed = True
    event.save(update_fields=["signature_valid", "processed", "order", "updated_at"])
    return Response({"detail": "ok", "order_id": order.id}, status=status.HTTP_200_OK)


@api_view(["GET"])
@permission_classes([AllowAny])
def payment_providers(request):
    """List providers usable right now (for the checkout UI)."""
    return Response({"providers": available_providers()})
