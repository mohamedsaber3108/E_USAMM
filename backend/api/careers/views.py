"""
Career Views - ViewSets for career goals, roadmaps, and user progress
"""

import logging
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAdminUser, AllowAny
from django.utils.translation import gettext_lazy as _
from django.db.models import Q

from .models import CareerGoal, Roadmap, RoadmapStage, RoadmapMilestone, UserCareerGoal
from .serializers import (
    CareerGoalListSerializer,
    CareerGoalDetailSerializer,
    CareerGoalAdminSerializer,
    RoadmapSerializer,
    RoadmapAdminSerializer,
    RoadmapStageAdminSerializer,
    RoadmapMilestoneAdminSerializer,
    UserCareerGoalSerializer,
    UserCareerGoalCreateSerializer,
)


class CareerGoalViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for viewing career goals.
    List returns minimal info, detail returns full roadmap.
    """

    queryset = CareerGoal.objects.filter(active=True)
    lookup_field = "slug"

    def get_serializer_class(self):
        if self.action == "retrieve":
            return CareerGoalDetailSerializer
        return CareerGoalListSerializer

    def get_permissions(self):
        """Allow anyone to view career goals"""
        return [AllowAny()]

    @action(detail=True, methods=["get"], url_path="roadmap")
    def roadmap_detail(self, request, slug=None):
        """Get the full roadmap for a career goal"""
        career_goal = self.get_object()
        try:
            roadmap = career_goal.roadmap
            serializer = RoadmapSerializer(roadmap)
            return Response(serializer.data)
        except Roadmap.DoesNotExist:
            return Response(
                {"detail": _("No roadmap available for this career goal.")},
                status=status.HTTP_404_NOT_FOUND,
            )


class RoadmapViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for viewing roadmaps.
    """

    queryset = Roadmap.objects.all()
    serializer_class = RoadmapSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        """Optionally filter by career goal"""
        if getattr(self, "swagger_fake_view", False):
            return self.queryset.none() if hasattr(self, "queryset") else []
        queryset = super().get_queryset()
        career_goal_slug = self.request.query_params.get("career_goal")
        if career_goal_slug:
            queryset = queryset.filter(career_goal__slug=career_goal_slug)
        return queryset


class UserCareerGoalViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing user's career goal selections.
    Users can view, create, and update their career goal progress.
    """

    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """Only return the current user's career goals"""
        if getattr(self, "swagger_fake_view", False):
            return UserCareerGoal.objects.none()
        return UserCareerGoal.objects.filter(user=self.request.user)

    def get_serializer_class(self):
        if self.action in ["create", "update", "partial_update"]:
            return UserCareerGoalCreateSerializer
        return UserCareerGoalSerializer

    def perform_create(self, serializer):
        """Set the user to the current user when creating"""
        serializer.save(user=self.request.user)

    @action(detail=True, methods=["post"], url_path="complete-milestone")
    def complete_milestone(self, request, pk=None):
        """Mark a milestone as completed"""
        user_career_goal = self.get_object()
        milestone_id = request.data.get("milestone_id")

        if not milestone_id:
            return Response(
                {"detail": _("Milestone ID is required.")},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            milestone = RoadmapMilestone.objects.get(
                id=milestone_id,
                stage__roadmap__career_goal=user_career_goal.career_goal,
            )
        except RoadmapMilestone.DoesNotExist:
            return Response(
                {
                    "detail": _(
                        "Milestone not found or does not belong to this career goal."
                    )
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        user_career_goal.completed_milestones.add(milestone)

        # Emit milestone completed event
        try:
            from api.core.engines.event_bus import EventBus
            EventBus.emit('career.milestone_completed', event_type='career.milestone_completed', user=request.user, milestone=milestone, career_goal=user_career_goal.career_goal)
        except Exception:
            logging.getLogger(__name__).debug("ignored error", exc_info=True)  # EDU-SEC-11: was a silent pass

        # Update current stage if needed
        if milestone.stage != user_career_goal.current_stage:
            # Check if all milestones in current stage are completed
            if user_career_goal.current_stage:
                current_stage_milestones = (
                    user_career_goal.current_stage.milestones.count()
                )
                completed_in_stage = user_career_goal.completed_milestones.filter(
                    stage=user_career_goal.current_stage
                ).count()

                if current_stage_milestones == completed_in_stage:
                    # Move to next stage
                    next_stage = RoadmapStage.objects.filter(
                        roadmap__career_goal=user_career_goal.career_goal,
                        position__gt=user_career_goal.current_stage.position,
                    ).first()
                    if next_stage:
                        user_career_goal.current_stage = next_stage

        user_career_goal.save()

        serializer = self.get_serializer(user_career_goal)
        return Response(serializer.data)

    @action(detail=True, methods=["post"], url_path="set-stage")
    def set_current_stage(self, request, pk=None):
        """Set the current stage for a user's career goal"""
        user_career_goal = self.get_object()
        stage_id = request.data.get("stage_id")

        if not stage_id:
            return Response(
                {"detail": _("Stage ID is required.")},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            stage = RoadmapStage.objects.get(
                id=stage_id, roadmap__career_goal=user_career_goal.career_goal
            )
        except RoadmapStage.DoesNotExist:
            return Response(
                {
                    "detail": _(
                        "Stage not found or does not belong to this career goal."
                    )
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        user_career_goal.current_stage = stage
        user_career_goal.save()

        serializer = self.get_serializer(user_career_goal)
        return Response(serializer.data)

    @action(detail=False, methods=["get"], url_path="active")
    def get_active(self, request):
        """Get the user's active career goal"""
        active_goal = self.get_queryset().filter(is_active=True).first()
        if active_goal:
            serializer = self.get_serializer(active_goal)
            return Response(serializer.data)
        return Response(
            {"detail": _("No active career goal found.")},
            status=status.HTTP_404_NOT_FOUND,
        )


# ============================================================================
# ADMIN VIEWS
# ============================================================================


class AdminCareerGoalViewSet(viewsets.ModelViewSet):
    """Admin CRUD for career goals."""

    permission_classes = [IsAdminUser]
    serializer_class = CareerGoalAdminSerializer
    lookup_field = 'slug'

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False):
            return CareerGoal.objects.none()
        qs = CareerGoal.objects.all().order_by('-created_at')
        search = self.request.query_params.get('search')
        if search:
            qs = qs.filter(Q(title__icontains=search) | Q(title_ar__icontains=search))
        return qs

    @action(detail=True, methods=['post'], url_path='toggle-active')
    def toggle_active(self, request, slug=None):
        goal = self.get_object()
        goal.active = not goal.active
        goal.save(update_fields=['active'])
        return Response(CareerGoalAdminSerializer(goal).data)


class AdminRoadmapViewSet(viewsets.ModelViewSet):
    """Admin CRUD for roadmaps."""

    permission_classes = [IsAdminUser]
    serializer_class = RoadmapAdminSerializer

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False):
            return Roadmap.objects.none()
        return Roadmap.objects.select_related('career_goal').order_by('-created_at')


class AdminRoadmapStageViewSet(viewsets.ModelViewSet):
    """Admin CRUD for roadmap stages."""

    permission_classes = [IsAdminUser]
    serializer_class = RoadmapStageAdminSerializer

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False):
            return RoadmapStage.objects.none()
        qs = RoadmapStage.objects.select_related('roadmap').order_by('roadmap', 'position')
        roadmap_id = self.request.query_params.get('roadmap')
        if roadmap_id:
            qs = qs.filter(roadmap_id=roadmap_id)
        return qs


class AdminRoadmapMilestoneViewSet(viewsets.ModelViewSet):
    """Admin CRUD for roadmap milestones."""

    permission_classes = [IsAdminUser]
    serializer_class = RoadmapMilestoneAdminSerializer

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False):
            return RoadmapMilestone.objects.none()
        qs = RoadmapMilestone.objects.select_related('stage', 'course', 'simulation').order_by('stage', 'position')
        stage_id = self.request.query_params.get('stage')
        if stage_id:
            qs = qs.filter(stage_id=stage_id)
        return qs
