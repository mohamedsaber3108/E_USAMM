"""
Pricing Management Views
API endpoints for managing course and bundle pricing
"""

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAdminUser, IsAuthenticated
from rest_framework.views import APIView
from django.shortcuts import get_object_or_404
from .models import Course, CourseBundle
from .serializers_pricing import (
    CoursePricingSerializer,
    BundlePricingSerializer,
    PricingUpdateSerializer,
    BulkPricingUpdateSerializer
)


class CoursePricingViewSet(viewsets.ReadOnlyModelViewSet):
    """Public pricing information for courses"""
    queryset = Course.objects.filter(status='published')
    serializer_class = CoursePricingSerializer
    permission_classes = [IsAuthenticated]

    @action(detail=True, methods=['patch'], permission_classes=[IsAdminUser])
    def update_pricing(self, request, pk=None):
        """Update course pricing (admin only)"""
        course = self.get_object()
        serializer = PricingUpdateSerializer(data=request.data)

        if serializer.is_valid():
            for key, value in serializer.validated_data.items():
                setattr(course, key, value)
            course.save()

            return Response(CoursePricingSerializer(course).data)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class BundlePricingViewSet(viewsets.ReadOnlyModelViewSet):
    """Public pricing information for bundles"""
    queryset = CourseBundle.objects.filter(is_active=True, is_official=True)
    serializer_class = BundlePricingSerializer
    permission_classes = [IsAuthenticated]

    @action(detail=True, methods=['patch'], permission_classes=[IsAdminUser])
    def update_pricing(self, request, pk=None):
        """Update bundle pricing (admin only)"""
        bundle = self.get_object()
        serializer = PricingUpdateSerializer(data=request.data)

        if serializer.is_valid():
            for key, value in serializer.validated_data.items():
                setattr(bundle, key, value)
            bundle.save()

            return Response(BundlePricingSerializer(bundle).data)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class BulkPricingUpdateView(APIView):
    """Bulk pricing updates (admin only)"""
    permission_classes = [IsAdminUser]

    def post(self, request):
        """Bulk update pricing for multiple items"""
        serializer = BulkPricingUpdateSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        item_type = data['item_type']
        item_ids = data['item_ids']

        # Select model
        Model = Course if item_type == 'course' else CourseBundle
        items = Model.objects.filter(id__in=item_ids)

        # Update pricing
        update_fields = {}
        if 'pricing_type' in data:
            update_fields['pricing_type'] = data['pricing_type']
        if 'price' in data:
            update_fields['price'] = data['price']
        if 'currency' in data:
            update_fields['currency'] = data['currency']

        updated_count = items.update(**update_fields)

        return Response({
            'success': True,
            'updated_count': updated_count,
            'item_type': item_type,
            'updates': update_fields
        })
