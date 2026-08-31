"""
Onboarding & Tour Configuration Views
"""

from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Count, Avg, F, Q
from django.utils import timezone
from datetime import timedelta

from rest_framework.permissions import IsAdminUser
from .models import OnboardingStep, TourAnalytics, TourConfig, LearningPath
from .serializers import (
    LearningPathAdminSerializer,
    OnboardingStepSerializer,
    TourAnalyticsSerializer,
    TourConfigSerializer,
    TourStepOrderSerializer,
    TourAnalyticsSummarySerializer,
)


class OnboardingStepViewSet(viewsets.ModelViewSet):
    """ViewSet for OnboardingStep model with admin configurability."""

    queryset = OnboardingStep.objects.all().order_by("tour_name", "order")
    serializer_class = OnboardingStepSerializer

    def get_queryset(self):
        queryset = OnboardingStep.objects.all()
        tour_name = self.request.query_params.get("tour_name")
        variant = self.request.query_params.get("variant")
        is_active = self.request.query_params.get("is_active")

        if tour_name:
            queryset = queryset.filter(tour_name=tour_name)
        if variant:
            queryset = queryset.filter(variant=variant)
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == "true")

        return queryset

    @action(detail=False, methods=["post"])
    def reorder(self, request):
        """Reorder tour steps."""
        serializer = TourStepOrderSerializer(data=request.data, many=True)
        serializer.is_valid(raise_exception=True)

        updates = serializer.validated_data
        for update in updates:
            step = OnboardingStep.objects.get(id=update["step_id"])
            step.order = update["new_order"]
            step.save()

        return Response({"message": "Steps reordered successfully"})

    @action(detail=False, methods=["get"])
    def by_tour(self, request):
        """Get all steps for a specific tour."""
        tour_name = request.query_params.get("tour_name")
        variant = request.query_params.get("variant", "control")

        if not tour_name:
            return Response(
                {"error": "tour_name query parameter is required"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        steps = OnboardingStep.objects.filter(
            tour_name=tour_name, variant=variant, is_active=True
        ).order_by("order")

        serializer = self.get_serializer(steps, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=["post"])
    def track_view(self, request, pk=None):
        """Track when a step is viewed."""
        step = self.get_object()
        step.increment_view()
        return Response({"message": "View tracked"})

    @action(detail=True, methods=["post"])
    def track_completion(self, request, pk=None):
        """Track when a step is completed."""
        step = self.get_object()
        step.increment_completion()
        return Response({"message": "Completion tracked"})

    @action(detail=True, methods=["post"])
    def track_skip(self, request, pk=None):
        """Track when a step is skipped."""
        step = self.get_object()
        step.increment_skip()
        return Response({"message": "Skip tracked"})


class TourAnalyticsViewSet(viewsets.ModelViewSet):
    """ViewSet for TourAnalytics model."""

    queryset = TourAnalytics.objects.all()
    serializer_class = TourAnalyticsSerializer

    def get_queryset(self):
        queryset = TourAnalytics.objects.all()
        tour_name = self.request.query_params.get("tour_name")
        variant = self.request.query_params.get("variant")
        status_filter = self.request.query_params.get("status")

        if tour_name:
            queryset = queryset.filter(tour_name=tour_name)
        if variant:
            queryset = queryset.filter(variant=variant)
        if status_filter:
            queryset = queryset.filter(status=status_filter)

        return queryset

    @action(detail=False, methods=["get"])
    def summary(self, request):
        """Get analytics summary for tours."""
        tour_name = request.query_params.get("tour_name")

        if not tour_name:
            return Response(
                {"error": "tour_name query parameter is required"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Get all variants for this tour
        variants = TourAnalytics.objects.filter(tour_name=tour_name).values(
            "variant"
        ).annotate(
            total_starts=Count("id"),
            total_completions=Count("id", filter=Q(status="completed")),
            avg_duration=Avg("total_duration_seconds"),
        )

        # Get drop-off points
        dropped_data = TourAnalytics.objects.filter(
            tour_name=tour_name, status__in=["dropped", "skipped"]
        ).values("last_step_index").annotate(count=Count("id")).order_by("-count")[:5]

        # Get device breakdown
        device_breakdown = TourAnalytics.objects.filter(tour_name=tour_name).values(
            "device_type"
        ).annotate(count=Count("id"))

        # Get language breakdown
        language_breakdown = TourAnalytics.objects.filter(tour_name=tour_name).values(
            "language"
        ).annotate(count=Count("id"))

        # Calculate completion rate
        total_starts = TourAnalytics.objects.filter(tour_name=tour_name).count()
        total_completions = TourAnalytics.objects.filter(
            tour_name=tour_name, status="completed"
        ).count()
        completion_rate = (total_completions / total_starts * 100) if total_starts > 0 else 0

        summary = {
            "tour_name": tour_name,
            "total_starts": total_starts,
            "total_completions": total_completions,
            "completion_rate": round(completion_rate, 2),
            "variants": list(variants),
            "dropped_at_step": list(dropped_data),
            "device_breakdown": {item["device_type"]: item["count"] for item in device_breakdown},
            "language_breakdown": {item["language"]: item["count"] for item in language_breakdown},
        }

        return Response(summary)

    @action(detail=False, methods=["post"])
    def record_start(self, request):
        """Record tour start."""
        serializer = TourAnalyticsSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        analytics = serializer.save()

        return Response(
            {"id": analytics.id, "message": "Tour started"},
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["post"])
    def record_complete(self, request, pk=None):
        """Record tour completion."""
        analytics = self.get_object()
        analytics.status = "completed"
        analytics.completed_at = timezone.now()
        analytics.save()

        return Response({"message": "Tour completed"})


class TourConfigViewSet(viewsets.ModelViewSet):
    """ViewSet for TourConfig model."""

    queryset = TourConfig.objects.all()
    serializer_class = TourConfigSerializer

    def get_object(self):
        """Get the singleton TourConfig instance."""
        return TourConfig.load()

    def list(self, request):
        """Get the tour configuration."""
        config = TourConfig.load()
        serializer = self.get_serializer(config)
        return Response(serializer.data)

    def create(self, request):
        """Create or update the tour configuration."""
        config = TourConfig.load()
        serializer = self.get_serializer(config, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(serializer.data)

    def update(self, request, *args, **kwargs):
        """Update the tour configuration."""
        config = TourConfig.load()
        serializer = self.get_serializer(config, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(serializer.data)

    def partial_update(self, request, *args, **kwargs):
        """Partial update the tour configuration."""
        return self.update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        """Delete is not allowed for TourConfig."""
        return Response(
            {"error": "Cannot delete tour configuration"},
            status=status.HTTP_405_METHOD_NOT_ALLOWED,
        )


# ============================================================================
# ADMIN VIEWS
# ============================================================================


class AdminLearningPathViewSet(viewsets.ModelViewSet):
    """Admin CRUD for all learning paths across all users."""

    permission_classes = [IsAdminUser]
    serializer_class = LearningPathAdminSerializer

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False):
            return LearningPath.objects.none()
        qs = LearningPath.objects.select_related('user').order_by('-created_at')
        path_type = self.request.query_params.get('path_type')
        if path_type:
            qs = qs.filter(path_type=path_type)
        is_active = self.request.query_params.get('is_active')
        if is_active is not None:
            qs = qs.filter(is_active=is_active.lower() == 'true')
        search = self.request.query_params.get('search')
        if search:
            qs = qs.filter(
                Q(user__email__icontains=search)
                | Q(user__first_name__icontains=search)
                | Q(title__icontains=search)
            )
        return qs

    @action(detail=True, methods=['post'], url_path='toggle-active')
    def toggle_active(self, request, pk=None):
        path = self.get_object()
        path.is_active = not path.is_active
        path.save(update_fields=['is_active'])
        return Response(LearningPathAdminSerializer(path).data)