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

from django.conf import settings
from django.db import transaction
from rest_framework import status, viewsets, mixins
from rest_framework.decorators import api_view, permission_classes, action, throttle_classes
from rest_framework.permissions import IsAuthenticated, AllowAny, IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from api.courses.models import Course, CourseBundle, CourseEnrollment
from api.courses.views_bundle import visible_bundles
from api.bundles.adapter import SOURCE_BUNDLE, get_bundle
from api.bundles.models import Bundle
from .models import Order, Transaction, Refund
from .jobs import lock_until
from .serializers import (
    OrderSerializer, CheckoutRequestSerializer,
    RefundSerializer, RefundRequestSerializer,
)
from .gateways import get_gateway, available_providers, UnknownProviderError
from .permissions import CanApproveRefund
from .audit_helpers import staff_reason, reason_required_response, record_finance_action
from .throttles import PaymentWebhookIPThrottle, PromoCheckoutThrottle, PromoPreviewThrottle

GENERIC_PROMO_MESSAGE = "This promotion code cannot be used."

logger = logging.getLogger(__name__)


def _payments_disabled():
    return Response(
        {"detail": "Online payments are not enabled.", "code": "payments_disabled"},
        status=status.HTTP_503_SERVICE_UNAVAILABLE,
    )


def _provider_blocked(provider_id):
    """True while PAYMENTS_ENABLED is off and the provider is not 'manual'."""
    return provider_id != "manual" and not settings.PAYMENTS_ENABLED


def _promo_generic_refusal(reason="invalid"):
    """
    Wrong, disabled, not-started and already-used codes share ONE message (no enumeration).
    Only three reasons are told apart, each about the code itself or this item: expired,
    used up, not valid for this item. The `code` field lets the page show EN or AR text.
    """
    from .promo import GENERIC_MESSAGE, REASON_MESSAGES
    reason = reason if reason in REASON_MESSAGES else "invalid"
    return Response(
        {"detail": REASON_MESSAGES.get(reason, GENERIC_MESSAGE), "code": f"promo_{reason}"},
        status=status.HTTP_400_BAD_REQUEST,
    )


class PromoPreviewView(APIView):
    """
    Price a promo code for an item without creating an order or counting a use
    (P07 T8, ADR-P07-001). 404 while PROMO_ENGINE_V2 is off. The order itself
    is re-priced by CheckoutView; nothing from this response is trusted there.
    """

    permission_classes = [IsAuthenticated]
    throttle_classes = [PromoPreviewThrottle]

    def post(self, request):
        if not getattr(settings, "PROMO_ENGINE_V2", False):
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        serializer = CheckoutRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        item_type, item_id = data["item_type"], data["item_id"]
        code = (data.get("promo_code") or "").strip()
        if not code:
            return _promo_generic_refusal()
        if item_type == "bundle_v2":
            # shortcut: no promo preview for bundle_v2 yet; add it with P13B pricing.
            return Response({"detail": "Item not found."}, status=status.HTTP_404_NOT_FOUND)
        if item_type == "course":
            item = Course.objects.filter(pk=item_id, status="published").first()
        else:
            item = visible_bundles(request.user).filter(pk=item_id).first()
        if item is None:
            return Response({"detail": "Item not found."}, status=status.HTTP_404_NOT_FOUND)
        price = Decimal(item.price or 0)
        if getattr(item, "pricing_type", "free") == "free" or price <= 0:
            return _promo_generic_refusal()
        currency = (getattr(item, "currency", None) or settings.PLATFORM_BASE_CURRENCY).upper()
        if currency not in settings.PLATFORM_ENABLED_CURRENCIES or item_type == "course":
            currency = settings.PLATFORM_BASE_CURRENCY  # same rule as CheckoutView
        from api.bundles.redemption import PromotionRefused
        from .promo import quote as promo_quote
        try:
            result = promo_quote(request.user, code, price, currency, item_type, item_id)
        except PromotionRefused as exc:
            return _promo_generic_refusal(getattr(exc, "reason", "invalid"))
        return Response({
            "currency": currency,
            "original": f"{price:.2f}",
            "discount": f"{price - result.price:.2f}",
            "final": f"{result.price:.2f}",
        })


class CheckoutView(APIView):
    """Create an order for a course/bundle and start a provider checkout."""

    permission_classes = [IsAuthenticated]

    def get_throttles(self):
        # Default throttles plus a per-user cap that only counts requests with a promo_code.
        return super().get_throttles() + [PromoCheckoutThrottle()]

    def post(self, request):
        serializer = CheckoutRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        item_type = data["item_type"]
        item_id = data["item_id"]
        provider = data.get("provider") or None

        # bundle_v2 is behind its own flag (off by default): no lookup, no order.
        if item_type == "bundle_v2" and not settings.ORDER_BUNDLE_V2_ENABLED:
            return Response({"detail": "Item not found."}, status=status.HTTP_404_NOT_FOUND)

        # Kill switch (ADR-P07-004) FIRST: while PAYMENTS_ENABLED is off only
        # 'manual' may start a paid checkout. A refused request does no
        # idempotency or promo lookup. shortcut: free items still need one
        # price read to tell them from paid ones, because free grants stay allowed.
        try:
            early_provider = get_gateway(provider).provider_id
        except UnknownProviderError:
            early_provider = "manual"  # the 400 for an unknown provider comes later
        if early_provider != "manual" and not settings.PAYMENTS_ENABLED:
            if item_type == "bundle_v2":
                # Same price field as the sale below: the adapter's price_minor.
                gate_view = get_bundle(SOURCE_BUNDLE, item_id)
                if gate_view is not None and gate_view.price_minor > 0:
                    return _payments_disabled()
            else:
                model = Course if item_type == "course" else CourseBundle
                row = model.objects.filter(pk=item_id).values("pricing_type", "price").first()
                if row is not None and not (
                    row["pricing_type"] == "free" or Decimal(row["price"] or 0) <= 0
                ):
                    return _payments_disabled()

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
            ).exclude(status="expired").order_by("-created_at").first()  # expired: re-quote as a new order
            if existing:
                return Response(
                    {"order": OrderSerializer(existing).data, "idempotent_replay": True},
                    status=status.HTTP_200_OK,
                )

        # Resolve the item and its price.
        snapshot = {}
        if item_type == "course":
            try:
                item = Course.objects.get(pk=item_id, status="published")
            except Course.DoesNotExist:
                return Response({"detail": "Course not found."}, status=status.HTTP_404_NOT_FOUND)
            already = CourseEnrollment.objects.filter(user=request.user, course=item).exists()
        elif item_type == "bundle_v2":
            # ADR-P07-003: price, courses and "can it be sold" come from the adapter.
            bundle_view = get_bundle(SOURCE_BUNDLE, item_id)
            if bundle_view is None:
                return Response({"detail": "Bundle not found."}, status=status.HTTP_404_NOT_FOUND)
            if not bundle_view.is_purchasable or not bundle_view.courses:
                return Response(
                    {"detail": "This bundle is not available for purchase."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            item = Bundle.objects.get(pk=item_id)
            # Saved now, granted from at payment time (bundle may change or vanish).
            snapshot = {"bundle_v2_course_ids": list(bundle_view.courses)}
            owned = CourseEnrollment.objects.filter(
                user=request.user, course_id__in=bundle_view.courses
            ).count()
            already = owned >= len(bundle_view.courses)
        else:
            try:
                item = visible_bundles(request.user).get(pk=item_id)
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

        if item_type == "bundle_v2":
            # Adapter price in minor units, no discount applied here. A promo
            # (if any) is applied once, below.
            price = Decimal(bundle_view.price_minor) / 100
            is_free = price <= 0
        else:
            price = Decimal(item.price or 0)
            is_free = getattr(item, "pricing_type", "free") == "free" or price <= 0

        # Server-side currency verification — the frontend NEVER decides currency.
        # We take it from the product (DB), validate it against enabled currencies,
        # and fall back to the platform base currency (EGP).
        item_currency = (getattr(item, "currency", None) or settings.PLATFORM_BASE_CURRENCY).upper()
        if item_currency not in settings.PLATFORM_ENABLED_CURRENCIES:
            item_currency = settings.PLATFORM_BASE_CURRENCY
        if item_type == "course":
            # A course price is canonical EGP by rule (see api/payments/pricing.py).
            # Never reinterpret that number in another currency — charge the
            # stored EGP amount, in EGP.
            item_currency = settings.PLATFORM_BASE_CURRENCY
            if not is_free:
                from .pricing import is_approved_course_price
                if not is_approved_course_price(price):
                    logger.warning(
                        "Checkout for course %s at %s EGP, which is not an approved price point",
                        item.pk, price,
                    )

        # Free items: grant immediately, no payment.
        if is_free:
            order = Order.objects.create(
                user=request.user,
                item_type=item_type,
                course=item if item_type == "course" else None,
                bundle=item if item_type == "bundle" else None,
                bundle_v2=item if item_type == "bundle_v2" else None,
                amount=Decimal("0.00"),
                currency=item_currency,
                provider="manual",
                status="pending",
                idempotency_key=idempotency_key,
                metadata=dict(snapshot),
            )
            order.mark_paid(provider_reference=f"free-{order.id}")
            return Response(
                {
                    "order": OrderSerializer(order).data,
                    "checkout": {"free": True},
                },
                status=status.HTTP_201_CREATED,
            )

        # Optional promo code: validate and price it now (this does NOT count a
        # use; the use is counted when the order is paid, in Order.mark_paid).
        order_metadata = dict(snapshot)
        promo_code = (data.get("promo_code") or "").strip()
        if promo_code and getattr(settings, "PROMO_ENGINE_V2", False):
            # ADR-P07-001: one engine call. It reads PromoCode, then the old
            # BundlePromotion through an adapter. One code per order.
            from api.bundles.redemption import PromotionRefused
            from .promo import quote as promo_quote
            try:
                promo_result = promo_quote(
                    request.user, promo_code, price, item_currency, item_type, item_id
                )
            except PromotionRefused as e:
                return _promo_generic_refusal(getattr(e, "reason", "invalid"))
            price = promo_result.price
            # Snapshot last: a promo key can never overwrite bundle_v2_course_ids.
            order_metadata = {**promo_result.metadata, **snapshot}
            if price <= 0:
                # 100% discount: a free order, no gateway call.
                order = Order.objects.create(
                    user=request.user, item_type=item_type,
                    course=item if item_type == "course" else None,
                    bundle=item if item_type == "bundle" else None,
                    bundle_v2=item if item_type == "bundle_v2" else None,
                    amount=Decimal("0.00"), currency=item_currency, provider="manual",
                    status="pending", idempotency_key=idempotency_key, metadata=order_metadata,
                )
                try:
                    order.mark_paid(provider_reference=f"free-{order.id}")
                except PromotionRefused:
                    # Last use was taken during redeem. No money moved, so remove
                    # the failed zero-amount order (an idempotent retry must not
                    # replay it) and give the same text as any other bad code.
                    order.delete()
                    return _promo_generic_refusal()
                return Response(
                    {"order": OrderSerializer(order).data, "checkout": {"free": True}},
                    status=status.HTTP_201_CREATED,
                )
        elif promo_code:
            from api.bundles.redemption import PromotionRefused, quote
            try:
                promotion, price = quote(request.user, promo_code, price, item_currency)
            except PromotionRefused as e:
                return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)
            order_metadata = {
                **snapshot,
                "promotion_id": promotion.pk,
                "promotion_code": promotion.code,
            }
            if price <= 0:
                return Response({"detail": "This promotion code cannot be used."},
                                status=status.HTTP_400_BAD_REQUEST)

        # Paid item: resolve the gateway FIRST. An explicitly requested but
        # unknown provider must fail safely and explicitly (HTTP 400) — never a
        # silent fallback to another provider and never an uncontrolled 500.
        # Resolving before creating the Order means a bad request leaves no
        # dangling order row.
        try:
            gateway = get_gateway(provider)
        except UnknownProviderError as e:
            return Response(
                {"detail": str(e), "available_providers": available_providers()},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Late defence in depth (ADR-P07-004): right before any order or gateway
        # call, refuse a non-manual provider while the switch is off.
        if _provider_blocked(gateway.provider_id):
            return _payments_disabled()

        # Create the order and a provider checkout.
        order = Order.objects.create(
            user=request.user,
            item_type=item_type,
            course=item if item_type == "course" else None,
            bundle=item if item_type == "bundle" else None,
            bundle_v2=item if item_type == "bundle_v2" else None,
            amount=price,
            currency=item_currency,
            provider=gateway.provider_id,
            status="pending",
            idempotency_key=idempotency_key,
            metadata=order_metadata,
            price_locked_until=lock_until(),
        )

        from .funnel import record as funnel_record
        funnel_record("checkout_started", request.user, order=order, item_id=item_id)
        if order_metadata.get("promo_code_id") or order_metadata.get("promotion_id"):
            funnel_record("promo_applied", request.user, order=order, item_id=item_id)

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
        if _provider_blocked(order.provider):
            return _payments_disabled()
        reason = staff_reason(request, "reason")
        if not reason:
            return reason_required_response()
        if order.status == "paid":
            return Response(OrderSerializer(order).data)

        reference = request.data.get("reference", f"manual-{order.id}")
        from api.bundles.redemption import PromotionRefused
        with transaction.atomic():
            Transaction.objects.create(
                order=order,
                provider="manual",
                provider_txn_id=reference,
                status="succeeded",
                amount=order.amount,
                currency=order.currency,
                raw_response={"confirmed_by": request.user.email},
            )
            try:
                order.mark_paid(provider_reference=reference)
            except PromotionRefused as e:
                return Response({"detail": str(e)}, status=status.HTTP_409_CONFLICT)
            record_finance_action(
                request, "order_confirm", "payments.Order", order, reason,
                {"reference": str(reference)[:100], "amount_minor": order.amount_minor},
            )
        return Response(OrderSerializer(order).data)


WEBHOOK_MAX_BODY_BYTES = 64 * 1024
WEBHOOK_MAX_EVENT_ID_LEN = 128


@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([PaymentWebhookIPThrottle])
def payment_webhook(request, provider):
    """
    Provider webhook endpoint: POST /api/v1/payments/webhook/<provider>/.
    Open (AllowAny) because providers call it server-to-server. Security comes
    from the gateway's signature check, NOT from auth, so the order of steps is:

      1. unknown / manual provider -> 404, no write
      2. body too large            -> 413, no write
      3. verify signature on the raw body
           provider not configured -> 501, no write
           signature invalid       -> 400, no write
      4. dedupe id comes from the SIGNED payload (never from a header)
      5. only now write the WebhookEvent row (signature_valid=True)
      6. settle; mark `processed` after the gateway handled the event
    """
    from .models import WebhookEvent
    import hashlib

    # Unknown provider in the URL -> explicit 404, never a 500 and never a
    # silent fallback to a different provider's webhook handler.
    try:
        gateway = get_gateway(provider)
    except UnknownProviderError:
        return Response(
            {"detail": f"Unknown payment provider '{provider}'."},
            status=status.HTTP_404_NOT_FOUND,
        )

    # The manual gateway has no webhook.
    if gateway.provider_id == "manual":
        return Response(
            {"detail": "This provider does not use webhooks."},
            status=status.HTTP_404_NOT_FOUND,
        )

    # Kill switch: nothing is verified, stored or settled while payments are off.
    if _provider_blocked(gateway.provider_id):
        return _payments_disabled()

    # Cap the body before reading it.
    try:
        declared = int(request.META.get("CONTENT_LENGTH") or 0)
    except ValueError:
        declared = 0
    too_big = Response({"detail": "Payload too large."}, status=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE)
    if declared > WEBHOOK_MAX_BODY_BYTES:
        return too_big
    raw_body = request.body or b""
    if len(raw_body) > WEBHOOK_MAX_BODY_BYTES:
        return too_big

    # Signature first. NotImplementedError = provider not configured.
    try:
        signature_ok = gateway.verify_signature(raw_body, request.headers)
    except NotImplementedError:
        return Response(
            {"detail": f"Provider '{provider}' webhook not configured."},
            status=status.HTTP_501_NOT_IMPLEMENTED,
        )
    except Exception:
        logger.error("Webhook signature check crashed for provider %s", provider, exc_info=True)
        signature_ok = False
    if signature_ok is not True:
        return Response({"detail": "Invalid signature."}, status=status.HTTP_400_BAD_REQUEST)

    # Dedupe id from the signed payload only.
    try:
        event_id = (gateway.event_id_from_signed_payload(raw_body) or "").strip()
    except Exception:
        event_id = ""
    if not event_id or len(event_id) > WEBHOOK_MAX_EVENT_ID_LEN:
        return Response({"detail": "Invalid event id."}, status=status.HTTP_400_BAD_REQUEST)

    # The signature is valid: this is the first point a row may be written.
    event, created = WebhookEvent.objects.get_or_create(
        provider=provider,
        event_id=event_id,
        defaults={
            "payload_hash": hashlib.sha256(raw_body).hexdigest(),
            "signature_valid": True,
        },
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
        # Return 400 so the provider retries (the row stays unprocessed).
        return Response({"detail": "Webhook processing failed."}, status=status.HTTP_400_BAD_REQUEST)

    if not order_id:
        event.processed = True
        event.save(update_fields=["processed", "updated_at"])
        return Response({"detail": "Ignored."}, status=status.HTTP_200_OK)

    try:
        order = Order.objects.get(pk=order_id)
    except Order.DoesNotExist:
        event.processed = True
        event.save(update_fields=["processed", "updated_at"])
        return Response({"detail": "Order not found."}, status=status.HTTP_404_NOT_FOUND)

    # The gateway is expected to have already recorded a succeeded Transaction;
    # settle the order (idempotent).
    from api.bundles.redemption import PromotionRefused
    try:
        order.mark_paid(provider_reference=order.provider_reference)
    except PromotionRefused as e:
        # Promo code used up: the order is refused (status failed) and mark_paid has
        # already queued one pending Refund (reason promotion_refused) for finance.
        # Acknowledge the event so the provider does not retry. No money is returned
        # here: finance approves that Refund and sends the money back.
        event.order = order
        event.processed = True
        event.save(update_fields=["signature_valid", "processed", "order", "updated_at"])
        return Response({"detail": str(e), "order_id": order.id}, status=status.HTTP_409_CONFLICT)

    event.order = order
    event.processed = True
    event.save(update_fields=["order", "processed", "updated_at"])
    return Response({"detail": "ok", "order_id": order.id}, status=status.HTTP_200_OK)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def payment_providers(request):
    """List providers usable right now (for the checkout UI, which needs login)."""
    from .pricing import promo_field_visible_for

    item_type = request.query_params.get("item_type")
    try:
        item_id = int(request.query_params.get("item_id", ""))
    except ValueError:
        item_id = None
    if item_type not in ("course", "bundle", "package"):
        item_type = item_id = None
    return Response({
        "providers": available_providers(),
        # The checkout shows the promo field only while the promo engine is on.
        "promo_enabled": bool(getattr(settings, "PROMO_ENGINE_V2", False)),
        # Admin switch: global, with a per-item override (item_type + item_id query).
        "promo_field_visible": promo_field_visible_for(item_type, item_id),
    })


# ── FX / display currency (display-only; EGP is always the settled base) ──────

@api_view(["GET"])
@permission_classes([AllowAny])
def fx_currencies(request):
    """
    Display currencies the user may choose. EGP (base) is always first and is
    the only settlement currency; the rest are display-only conversions.
    """
    from .fx import CurrencyConversionService
    base = getattr(settings, "PLATFORM_BASE_CURRENCY", "EGP")
    return Response({
        "base_currency": base,
        "display_currencies": CurrencyConversionService.display_currencies(),
        "note": "Non-base currencies are display-only estimates, not the "
                "settlement amount. All payments settle in the base currency.",
    })


@api_view(["GET"])
@permission_classes([AllowAny])
def fx_rates(request):
    """Current resolved display rates (1 base = rate * currency), or null if
    unavailable (then the UI must fall back to the base currency)."""
    from .fx import CurrencyConversionService
    base = getattr(settings, "PLATFORM_BASE_CURRENCY", "EGP")
    out = []
    for cur in CurrencyConversionService.display_currencies():
        if cur == base:
            out.append({"currency": cur, "rate": "1", "source": "base",
                        "timestamp": None, "available": True})
            continue
        resolved = CurrencyConversionService.get_rate(cur)
        if resolved:
            rate, source, ts = resolved
            out.append({"currency": cur, "rate": str(rate), "source": source,
                        "timestamp": ts, "available": True})
        else:
            out.append({"currency": cur, "rate": None, "source": "fallback",
                        "timestamp": None, "available": False})
    return Response({"base_currency": base, "rates": out})


@api_view(["GET"])
@permission_classes([AllowAny])
def fx_convert(request):
    """
    Display-only conversion of a base (EGP) minor-unit amount into a display
    currency. Falls back to the base amount if no rate is available.
    Query: ?base_amount_minor=<int>&display_currency=<CODE>
    """
    from .fx import CurrencyConversionService
    try:
        base_amount_minor = int(request.query_params.get("base_amount_minor", "0"))
    except (TypeError, ValueError):
        return Response({"detail": "base_amount_minor must be an integer (minor units)."},
                        status=status.HTTP_400_BAD_REQUEST)
    display_currency = request.query_params.get("display_currency", "")
    result = CurrencyConversionService.convert(base_amount_minor, display_currency)
    return Response(result.to_dict())


class RefundViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """
    Refunds. Users can request a refund on their own paid order and view their
    refunds. Approval/rejection + provider execution are staff-only (RBAC).
    """

    serializer_class = RefundSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Refund.objects.none()
        user = self.request.user
        qs = Refund.objects.select_related("order").all()
        if user.is_staff or user.is_superuser:
            return qs
        return qs.filter(order__user=user)

    def create(self, request):
        """User (or admin) requests a refund on an order they own."""
        serializer = RefundRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        try:
            order = Order.objects.get(pk=data["order_id"])
        except Order.DoesNotExist:
            return Response({"detail": "Order not found."}, status=status.HTTP_404_NOT_FOUND)

        # Ownership: a non-staff user may only refund their own order.
        if not (request.user.is_staff or request.user.is_superuser) and order.user_id != request.user.id:
            return Response({"detail": "Not permitted."}, status=status.HTTP_403_FORBIDDEN)

        amount_minor = data.get("amount_minor") or (order.amount_minor - _refunded_minor(order))
        refund = Refund(
            order=order,
            amount_minor=amount_minor,
            currency=order.currency,
            reason=data.get("reason", ""),
            requested_by=request.user,
            status="requested",
        )
        eligible, msg = refund.is_eligible()
        if not eligible:
            return Response({"detail": msg}, status=status.HTTP_400_BAD_REQUEST)
        refund._log("requested", request.user, refund.reason)
        refund.save()
        return Response(RefundSerializer(refund).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], permission_classes=[CanApproveRefund])
    def approve(self, request, pk=None):
        """
        Staff with the `refund.approve` permission executes a refund via the
        provider gateway. Enforced server-side (the real boundary).
        """
        refund = self.get_object()
        if _provider_blocked(refund.order.provider):
            return _payments_disabled()
        if refund.status not in ("requested",):
            return Response({"detail": f"Cannot approve a refund in status '{refund.status}'."}, status=400)

        reason = staff_reason(request, "reason", "notes")
        if not reason:
            return reason_required_response()
        eligible, msg = refund.is_eligible()
        if not eligible:
            return Response({"detail": msg}, status=status.HTTP_400_BAD_REQUEST)

        with transaction.atomic():
            refund.status = "approved"
            refund.approved_by = request.user
            refund.admin_notes = request.data.get("notes", "")
            refund._log("approved", request.user, refund.admin_notes)
            refund.save(update_fields=["status", "approved_by", "admin_notes", "status_history", "updated_at"])
            record_finance_action(
                request, "refund_approve", "payments.Refund", refund, reason,
                {"order": refund.order.reference, "amount_minor": refund.amount_minor},
            )

        # Execute via the order's provider gateway.
        gateway = get_gateway(refund.order.provider)
        refund.status = "processing"
        refund._log("processing", request.user)
        refund.save(update_fields=["status", "status_history", "updated_at"])
        try:
            result = gateway.refund(refund.order, refund.amount_minor, refund.reason)
        except NotImplementedError as e:
            refund.status = "approved"  # provider can't execute yet
            refund._log("provider_unavailable", request.user, str(e))
            refund.save(update_fields=["status", "status_history", "updated_at"])
            return Response(
                {"detail": "Refund approved but the provider adapter is not configured yet.",
                 "refund": RefundSerializer(refund).data},
                status=status.HTTP_501_NOT_IMPLEMENTED,
            )
        except Exception as e:
            logger.error("Refund execution failed for %s: %s", refund.reference, e, exc_info=True)
            refund.status = "failed"
            refund._log("failed", request.user, str(e))
            refund.save(update_fields=["status", "status_history", "updated_at"])
            return Response({"detail": "Refund failed at the provider."}, status=status.HTTP_502_BAD_GATEWAY)

        if result.success and result.completed:
            refund.mark_completed(provider_refund_id=result.provider_refund_id, by=request.user)
        elif result.success:
            # Provider will confirm asynchronously via webhook.
            refund.provider_refund_id = result.provider_refund_id
            refund.save(update_fields=["provider_refund_id", "updated_at"])
        else:
            refund.status = "failed"
            refund._log("failed", request.user, result.message)
            refund.save(update_fields=["status", "status_history", "updated_at"])
            return Response({"detail": result.message or "Refund failed."}, status=status.HTTP_502_BAD_GATEWAY)

        return Response(RefundSerializer(refund).data)

    @action(detail=True, methods=["post"], permission_classes=[CanApproveRefund])
    def reject(self, request, pk=None):
        refund = self.get_object()
        if refund.status not in ("requested", "approved"):
            return Response({"detail": f"Cannot reject a refund in status '{refund.status}'."}, status=400)
        reason = staff_reason(request, "reason", "notes")
        if not reason:
            return reason_required_response()
        with transaction.atomic():
            refund.status = "rejected"
            refund.approved_by = request.user
            refund.admin_notes = request.data.get("notes", "")
            refund._log("rejected", request.user, refund.admin_notes)
            refund.save(update_fields=["status", "approved_by", "admin_notes", "status_history", "updated_at"])
            record_finance_action(
                request, "refund_reject", "payments.Refund", refund, reason,
                {"order": refund.order.reference, "amount_minor": refund.amount_minor},
            )
        return Response(RefundSerializer(refund).data)


def _refunded_minor(order) -> int:
    from django.db.models import Sum
    return (
        Refund.objects.filter(order=order, status="completed")
        .aggregate(s=Sum("amount_minor"))["s"] or 0
    )
