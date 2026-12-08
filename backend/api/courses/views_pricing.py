"""
Pricing Management Views
API endpoints for managing course and bundle pricing.

Course price writes are validated against the approved price ladder and go
through `pricing_ops.apply_course_pricing` (atomic, audited, cache-invalidating).
The richer admin-dashboard API lives in `views_pricing_admin.py`.
"""

from decimal import Decimal

from django.db import transaction
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAdminUser, IsAuthenticated, AllowAny
from rest_framework.views import APIView

from api.core import audit
from api.payments.permissions import CanEditPricing
from api.payments.pricing import PricingError, invalidate_price_caches, record_price_change
from .models import Course, CourseBundle
from .pricing_ops import apply_course_pricing, _UNSET
from .serializers_pricing import (
    CoursePricingSerializer,
    BundlePricingSerializer,
    PricingUpdateSerializer,
    CoursePricingUpdateSerializer,
    BulkPricingUpdateSerializer,
)


def _bundle_price_snapshot(bundle):
    return {
        'pricing_type': bundle.pricing_type,
        'price': None if bundle.price is None else str(bundle.price),
        'currency': bundle.currency,
    }


def _audit_bundle_price(request, bundle, before, source='update_pricing'):
    """P13C T4: one AdminAuditLog row per bundle whose price fields changed. Same transaction as the write."""
    after = _bundle_price_snapshot(bundle)
    if after == before:
        return
    audit.record(
        request.user, 'update', 'CourseBundle', object_id=bundle.pk, object_repr=str(bundle),
        changes={'source': source, 'before': before, 'after': after}, request=request,
    )


class CoursePricingViewSet(viewsets.ReadOnlyModelViewSet):
    """Public pricing information for courses"""
    queryset = Course.objects.filter(status='published')
    serializer_class = CoursePricingSerializer
    permission_classes = [AllowAny]

    def get_permissions(self):
        # SECURITY: urls.py wires `update_pricing` with
        # `as_view({'patch': 'update_pricing'})`. DRF only applies an @action's own
        # `permission_classes` when a ROUTER builds the route, so with this manual
        # wiring the class-level AllowAny used to apply to the write action too.
        # Enforce the permission here, where it cannot be bypassed by how the view
        # is mounted.
        if getattr(self, 'action', None) == 'update_pricing':
            return [CanEditPricing()]
        return super().get_permissions()

    @action(detail=True, methods=['patch'], permission_classes=[CanEditPricing])
    def update_pricing(self, request, pk=None):
        """Update ONE course's pricing (requires the `pricing_edit` permission)."""
        course = self.get_object()
        serializer = CoursePricingUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        try:
            apply_course_pricing(
                [course.pk],
                price=data.get('price', _UNSET),
                pricing_type=data.get('pricing_type'),
                user=request.user,
                request=request,
                source='legacy_update_pricing',
            )
        except PricingError as exc:
            return Response({'detail': exc.message, 'code': exc.code}, status=status.HTTP_400_BAD_REQUEST)
        course.refresh_from_db()
        return Response(CoursePricingSerializer(course).data)


class BundlePricingViewSet(viewsets.ReadOnlyModelViewSet):
    """Public pricing information for bundles"""
    queryset = CourseBundle.objects.filter(is_active=True, is_official=True)
    serializer_class = BundlePricingSerializer
    permission_classes = [AllowAny]

    def get_permissions(self):
        # SECURITY: see CoursePricingViewSet.get_permissions — the @action's
        # permission_classes is ignored when the action is mounted via as_view().
        if getattr(self, 'action', None) == 'update_pricing':
            return [CanEditPricing()]
        return super().get_permissions()

    @action(detail=True, methods=['patch'], permission_classes=[CanEditPricing])
    def update_pricing(self, request, pk=None):
        """Update bundle pricing (requires the pricing_edit permission)"""
        bundle = self.get_object()
        serializer = PricingUpdateSerializer(data=request.data)

        if serializer.is_valid():
            with transaction.atomic():
                before = _bundle_price_snapshot(bundle)
                for key, value in serializer.validated_data.items():
                    setattr(bundle, key, value)
                bundle.save()
                _audit_bundle_price(request, bundle, before)
                if _bundle_price_snapshot(bundle)["price"] != before["price"]:
                    record_price_change(
                        'bundle', bundle.pk,
                        None if before['price'] is None else Decimal(before['price']),
                        bundle.price, actor=request.user, reason='update_pricing', label=str(bundle),
                    )
            invalidate_price_caches()
            return Response(BundlePricingSerializer(bundle).data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class BulkPricingUpdateView(APIView):
    """Bulk pricing updates (requires the pricing_edit permission)"""
    permission_classes = [CanEditPricing]

    def post(self, request):
        """Bulk update pricing for multiple items"""
        serializer = BulkPricingUpdateSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        item_type = data['item_type']
        item_ids = data['item_ids']

        if item_type == 'course':
            # Course prices are RBAC-gated and validated against the price ladder.
            if not CanEditPricing().has_permission(request, self):
                return Response(
                    {'detail': CanEditPricing.message}, status=status.HTTP_403_FORBIDDEN
                )
            try:
                results = apply_course_pricing(
                    item_ids,
                    price=data.get('price', _UNSET),
                    pricing_type=data.get('pricing_type'),
                    user=request.user,
                    request=request,
                    source='legacy_bulk_update',
                )
            except PricingError as exc:
                return Response({'detail': exc.message, 'code': exc.code}, status=status.HTTP_400_BAD_REQUEST)
            return Response({
                'success': True,
                'updated_count': sum(1 for r in results if r['changed']),
                'item_type': item_type,
            })

        items = CourseBundle.objects.filter(id__in=item_ids)
        update_fields = {}
        if 'pricing_type' in data:
            update_fields['pricing_type'] = data['pricing_type']
        if 'price' in data:
            update_fields['price'] = data['price']
        if 'currency' in data:
            update_fields['currency'] = data['currency']

        with transaction.atomic():
            before = {b.pk: (b, _bundle_price_snapshot(b)) for b in items}
            updated_count = items.update(**update_fields)
            for bundle, snap in before.values():
                bundle.refresh_from_db()
                _audit_bundle_price(request, bundle, snap, source='bulk_update')
        invalidate_price_caches()
        return Response({
            'success': True,
            'updated_count': updated_count,
            'item_type': item_type
        })
