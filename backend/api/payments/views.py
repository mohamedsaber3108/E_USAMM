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

        # Free items: grant immediately, no payment.
        if is_free:
            order = Order.objects.create(
                user=request.user,
                item_type=item_type,
                course=item if item_type == "course" else None,
                bundle=item if item_type == "bundle" else None,
                amount=Decimal("0.00"),
                currency=getattr(item, "currency", "EGP"),
                provider="manual",
                status="pending",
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
            currency=getattr(item, "currency", "EGP"),
            provider=gateway.provider_id,
            status="pending",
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
    gateway = get_gateway(provider)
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

    if not order_id:
        return Response({"detail": "Ignored."}, status=status.HTTP_200_OK)

    try:
        order = Order.objects.get(pk=order_id)
    except Order.DoesNotExist:
        return Response({"detail": "Order not found."}, status=status.HTTP_404_NOT_FOUND)

    # The gateway is expected to have already recorded a succeeded Transaction;
    # settle the order (idempotent).
    order.mark_paid(provider_reference=order.provider_reference)
    return Response({"detail": "ok", "order_id": order.id}, status=status.HTTP_200_OK)


@api_view(["GET"])
@permission_classes([AllowAny])
def payment_providers(request):
    """List providers usable right now (for the checkout UI)."""
    return Response({"providers": available_providers()})
