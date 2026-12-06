"""
Global Challenges API Views
"""

from rest_framework import viewsets, status, generics
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from django.utils import timezone

from .models import GlobalChallenge, ChallengeParticipant
from .serializers import (
    GlobalChallengeListSerializer,
    GlobalChallengeDetailSerializer,
    GlobalChallengeAdminSerializer,
    ChallengeParticipantSerializer,
)


class GlobalChallengeViewSet(viewsets.ReadOnlyModelViewSet):
    """Public-facing global challenges (read-only for users)."""
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = GlobalChallenge.objects.filter(status__in=["active", "scheduled", "completed"])
        filter_status = self.request.query_params.get("status")
        if filter_status:
            qs = qs.filter(status=filter_status)
        if self.request.query_params.get("featured"):
            qs = qs.filter(featured=True)
        return qs

    def get_serializer_class(self):
        if self.action == "retrieve":
            return GlobalChallengeDetailSerializer
        return GlobalChallengeListSerializer

    def get_serializer_context(self):
        return {"request": self.request}

    @action(detail=True, methods=["post"])
    def join(self, request, pk=None):
        challenge = self.get_object()
        now = timezone.now()

        if not challenge.is_registration_open:
            return Response({"error": "Registration is closed."}, status=status.HTTP_400_BAD_REQUEST)

        if challenge.max_participants > 0 and challenge.participants_count >= challenge.max_participants:
            return Response({"error": "Challenge is full."}, status=status.HTTP_400_BAD_REQUEST)

        participant, created = ChallengeParticipant.objects.get_or_create(
            challenge=challenge, user=request.user
        )
        if not created:
            return Response({"error": "Already joined."}, status=status.HTTP_400_BAD_REQUEST)

        return Response({"message": "Joined successfully.", "participant_id": participant.id}, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get"])
    def leaderboard(self, request, pk=None):
        challenge = self.get_object()
        participants = list(
            challenge.participants.filter(status__in=["active", "completed"])
            .exclude(user__profile__leaderboard_opt_out=True)
            .select_related("user")
            .order_by("-progress", "joined_at")[:50]
        )
        for rank, p in enumerate(participants, start=1):
            p.public_rank = rank
        serializer = ChallengeParticipantSerializer(
            participants, many=True, context={"request": request}
        )
        return Response(serializer.data)

    @action(detail=False, methods=["get"])
    def my_challenges(self, request):
        participations = ChallengeParticipant.objects.filter(user=request.user).select_related("challenge")
        data = []
        for p in participations:
            data.append({
                "challenge": GlobalChallengeListSerializer(p.challenge, context={"request": request}).data,
                "progress": p.progress,
                "percentage": p.progress_percentage,
                "status": p.status,
                "joined_at": p.joined_at,
                "completed_at": p.completed_at,
            })
        return Response(data)


class GlobalChallengeAdminViewSet(viewsets.ModelViewSet):
    """Admin CRUD for global challenges."""
    permission_classes = [IsAdminUser]
    queryset = GlobalChallenge.objects.all()
    serializer_class = GlobalChallengeAdminSerializer

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    @action(detail=True, methods=["post"])
    def activate(self, request, pk=None):
        challenge = self.get_object()
        challenge.status = "active"
        challenge.save(update_fields=["status", "updated_at"])
        return Response({"status": "active"})

    @action(detail=True, methods=["post"])
    def pause(self, request, pk=None):
        challenge = self.get_object()
        challenge.status = "paused"
        challenge.save(update_fields=["status", "updated_at"])
        return Response({"status": "paused"})

    @action(detail=True, methods=["post"])
    def complete(self, request, pk=None):
        challenge = self.get_object()
        challenge.status = "completed"
        challenge.save(update_fields=["status", "updated_at"])
        return Response({"status": "completed"})

    @action(detail=True, methods=["post"])
    def duplicate(self, request, pk=None):
        original = self.get_object()
        original.pk = None
        original.title = f"{original.title} (Copy)"
        original.status = "draft"
        original.save()
        return Response(GlobalChallengeAdminSerializer(original).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get"])
    def participants(self, request, pk=None):
        challenge = self.get_object()
        participants = list(
            challenge.participants.all().select_related("user").order_by("-progress")
        )
        for rank, p in enumerate(participants, start=1):
            p.public_rank = rank
        serializer = ChallengeParticipantSerializer(
            participants, many=True, context={"request": request}
        )
        return Response(serializer.data)
