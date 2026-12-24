"""
Bundle Views - E-USAM Platform
"""

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAdminUser, AllowAny
from rest_framework.permissions import SAFE_METHODS
from api.payments.permissions import CanEditPricing
from django.shortcuts import get_object_or_404
from django.db.models import Q

from .models import Bundle, UserBundle, BundlePromotion
from .redemption import GENERIC_MESSAGE
from .throttles import PromotionApplyThrottle
from .serializers import (
    BundleListSerializer,
    BundleDetailSerializer,
    BundleCreateSerializer,
    UserBundleSerializer,
    UserBundleCreateSerializer,
    BundlePromotionSerializer,
    BundlePromotionCreateSerializer,
)


class BundleViewSet(viewsets.ReadOnlyModelViewSet):
    """Browse and discover bundles."""
    
    permission_classes = [AllowAny]
    queryset = Bundle.objects.filter(is_active=True)
    lookup_field = 'slug'
    
    def get_serializer_class(self):
        if self.action == 'retrieve':
            return BundleDetailSerializer
        return BundleListSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        # Filters
        bundle_type = self.request.query_params.get('type')
        domain = self.request.query_params.get('domain')
        featured = self.request.query_params.get('featured')
        popular = self.request.query_params.get('popular')
        
        if bundle_type:
            queryset = queryset.filter(bundle_type=bundle_type)
        if domain:
            queryset = queryset.filter(domain__slug=domain)
        if featured == 'true':
            queryset = queryset.filter(is_featured=True)
        if popular == 'true':
            queryset = queryset.filter(is_popular=True)
        
        return queryset
    
    @action(detail=False, methods=['get'])
    def featured(self, request):
        """Get featured bundles for homepage."""
        featured = self.get_queryset().filter(is_featured=True)[:6]
        serializer = self.get_serializer(featured, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def popular(self, request):
        """Get popular bundles."""
        popular = self.get_queryset().filter(is_popular=True)[:10]
        serializer = self.get_serializer(popular, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def progress(self, request, slug=None):
        """Get progress for a specific bundle (user-specific)."""
        bundle = self.get_object()
        
        if request.user.is_authenticated:
            user_bundle = UserBundle.objects.filter(
                user=request.user,
                bundle=bundle
            ).first()
            
            if user_bundle:
                return Response({
                    'user_bundle': UserBundleSerializer(user_bundle).data,
                    'bundle': BundleDetailSerializer(bundle).data
                })
        
        return Response({
            'user_bundle': None,
            'bundle': BundleDetailSerializer(bundle).data
        })
    
    @action(detail=True, methods=['get'])
    def content(self, request, slug=None):
        """Get all content in a bundle."""
        bundle = self.get_object()
        
        return Response({
            'bundle': BundleDetailSerializer(bundle).data,
            'courses': BundleListSerializer(bundle.courses.all()[:20], many=True).data,
            'simulations': BundleListSerializer(bundle.simulations.all()[:20], many=True).data,
            'career_journeys': BundleListSerializer(bundle.career_journeys.all()[:20], many=True).data,
        })


class UserBundleViewSet(viewsets.ModelViewSet):
    """A learner reads their own bundles and records progress. Only staff create, change or delete rows.

    RQ-104c r2: an active UserBundle grants course access, so a learner must not write one.
    Purchases do not use this API (the frontend never calls it); staff grants set granted_by.
    """

    serializer_class = UserBundleSerializer
    lookup_field = 'bundle__slug'
    lookup_url_kwarg = 'bundle_slug'
    # Learner actions: read and progress on their own rows. Everything else needs staff.
    LEARNER_ACTIONS = (
        'list', 'retrieve', 'my_bundles', 'progress',
        'complete_course', 'complete_simulation', 'complete_journey',
    )

    def get_permissions(self):
        if self.action in self.LEARNER_ACTIONS:
            return [IsAuthenticated()]
        return [IsAdminUser()]

    def get_queryset(self):
        if self.action in ('update', 'partial_update', 'destroy') and self.request.user.is_staff:
            return UserBundle.objects.all()
        return UserBundle.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        # Staff grant: the row belongs to the staff user unless they use the admin site.
        serializer.save(user=self.request.user, granted_by=self.request.user)

    
    @action(detail=True, methods=['post'])
    def complete_course(self, request, bundle_slug=None):
        """Mark a course as completed in the bundle."""
        user_bundle = self.get_object()
        
        course_id = request.data.get('course_id')
        if not course_id:
            return Response(
                {'error': 'course_id is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        user_bundle.mark_course_completed(course_id)
        
        return Response(UserBundleSerializer(user_bundle).data)
    
    @action(detail=True, methods=['post'])
    def complete_simulation(self, request, bundle_slug=None):
        """Mark a simulation as completed in the bundle."""
        user_bundle = self.get_object()
        
        simulation_id = request.data.get('simulation_id')
        score = request.data.get('score', 0)
        
        if not simulation_id:
            return Response(
                {'error': 'simulation_id is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        user_bundle.mark_simulation_completed(simulation_id, score)
        
        return Response(UserBundleSerializer(user_bundle).data)
    
    @action(detail=True, methods=['post'])
    def complete_journey(self, request, bundle_slug=None):
        """Mark a career journey as completed in the bundle."""
        user_bundle = self.get_object()
        
        journey_id = request.data.get('journey_id')
        if not journey_id:
            return Response(
                {'error': 'journey_id is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        user_bundle.mark_journey_completed(journey_id)
        
        return Response(UserBundleSerializer(user_bundle).data)
    
    @action(detail=True, methods=['get'])
    def progress(self, request, bundle_slug=None):
        """Get detailed progress for a bundle."""
        user_bundle = self.get_object()
        
        return Response({
            'user_bundle': UserBundleSerializer(user_bundle).data,
            'completed_courses': user_bundle.completed_courses,
            'completed_simulations': user_bundle.completed_simulations,
            'completed_journeys': user_bundle.completed_journeys,
        })
    
    @action(detail=False, methods=['get'], url_path='my-bundles')
    def my_bundles(self, request):
        """Get all active bundles for the current user."""
        bundles = UserBundle.objects.filter(
            user=request.user,
            status__in=['active', 'completed']
        ).select_related('bundle')
        
        serializer = self.get_serializer(bundles, many=True)
        return Response(serializer.data)


class BundlePromotionViewSet(viewsets.ReadOnlyModelViewSet):
    """Browse and discover bundle promotions."""
    
    permission_classes = [AllowAny]
    queryset = BundlePromotion.objects.filter(is_active=True)
    serializer_class = BundlePromotionSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        # Filter valid promotions only
        from django.utils import timezone
        queryset = queryset.filter(
            start_date__lte=timezone.now(),
            end_date__gte=timezone.now()
        )
        
        # Additional filters
        bundle_type = self.request.query_params.get('bundle_type')
        code = self.request.query_params.get('code')
        
        if bundle_type:
            queryset = queryset.filter(bundle_type=bundle_type)
        # Looking up by code is staff-only, so the list cannot be used to test codes.
        if code and self.request.user.is_staff:
            queryset = queryset.filter(code=code)

        return queryset
    
    @action(detail=False, methods=['get'])
    def valid(self, request):
        """Get all currently valid promotions."""
        promotions = self.get_queryset()
        serializer = self.get_serializer(promotions, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'], throttle_classes=[PromotionApplyThrottle])
    def apply(self, request, pk=None):
        """
        Check a promotion and show the discount. This NEVER counts a use: the
        use is counted when a paid order is created (api.bundles.redemption).
        Unknown, expired, inactive and used-up codes get the same answer.
        """
        promotion = BundlePromotion.objects.filter(pk=pk).first() if str(pk).isdigit() else None
        if promotion is None or not promotion.is_valid():
            return Response(
                {'error': GENERIC_MESSAGE},
                status=status.HTTP_400_BAD_REQUEST
            )

        return Response({
            'success': True,
            'promotion': {
                'id': promotion.id,
                'name': promotion.name,
                'name_ar': promotion.name_ar,
                'promotion_type': promotion.promotion_type,
                'discount_value': promotion.discount_value,
            },
            'message': 'Promotion is valid. It is counted when your order is paid.'
        })


class FinanceWriteMixin:
    """Admin reads stay IsAdminUser; writes need the pricing_edit permission."""

    def get_permissions(self):
        if self.request.method in SAFE_METHODS or self.action in ('toggle_active', 'toggle_featured'):
            return [IsAdminUser()]
        return [CanEditPricing()]


class AdminBundleViewSet(FinanceWriteMixin, viewsets.ModelViewSet):
    """Full CRUD for bundles (admin only)."""

    permission_classes = [IsAdminUser]
    queryset = Bundle.objects.all()
    lookup_field = 'slug'

    def get_serializer_class(self):
        if self.action in ('create', 'update', 'partial_update'):
            return BundleCreateSerializer
        if self.action == 'retrieve':
            return BundleDetailSerializer
        return BundleListSerializer

    @action(detail=True, methods=['post'], url_path='toggle-active')
    def toggle_active(self, request, slug=None):
        bundle = self.get_object()
        bundle.is_active = not bundle.is_active
        bundle.save(update_fields=['is_active'])
        return Response(BundleListSerializer(bundle).data)

    @action(detail=True, methods=['post'], url_path='toggle-featured')
    def toggle_featured(self, request, slug=None):
        bundle = self.get_object()
        bundle.is_featured = not bundle.is_featured
        bundle.save(update_fields=['is_featured'])
        return Response(BundleListSerializer(bundle).data)


class AdminBundlePromotionViewSet(FinanceWriteMixin, viewsets.ModelViewSet):
    """Full CRUD for bundle promotions (admin only)."""

    permission_classes = [IsAdminUser]
    queryset = BundlePromotion.objects.all()

    def get_serializer_class(self):
        if self.action in ('create', 'update', 'partial_update'):
            return BundlePromotionCreateSerializer
        return BundlePromotionSerializer