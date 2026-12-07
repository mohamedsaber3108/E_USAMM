from django.conf import settings
from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAdminUser, AllowAny
from django_filters.rest_framework import DjangoFilterBackend
from django.contrib.contenttypes.models import ContentType
from django.db import transaction

from api.core import audit

from .models import (
    SourceTag,
    SourceCollection,
    KnowledgeSource,
    RightsError,
    ContentCitation,
    QualityStandard,
    GenerationAudit,
    Concept,
    ConceptRelationship,
)
from .serializers import (
    RIGHTS_WRITABLE,
    KnowledgeSourceRightsSerializer,
    SourceTagSerializer,
    SourceCollectionSerializer,
    SourceCollectionDetailSerializer,
    SourceCollectionPublicDetailSerializer,
    KnowledgeSourceListSerializer,
    KnowledgeSourceDetailSerializer,
    KnowledgeSourceCreateSerializer,
    KnowledgeSourcePublicListSerializer,
    KnowledgeSourcePublicDetailSerializer,
    ContentCitationSerializer,
    ContentCitationPublicSerializer,
    QualityStandardSerializer,
    GenerationAuditSerializer,
    ConceptSerializer,
    ConceptRelationshipSerializer,
)


class SourceTagViewSet(viewsets.ModelViewSet):
    queryset = SourceTag.objects.all()
    serializer_class = SourceTagSerializer
    permission_classes = [IsAuthenticated]
    search_fields = ["name", "name_ar"]
    filter_backends = [filters.SearchFilter]

    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            return [AllowAny()]
        return [IsAdminUser()]


class SourceCollectionViewSet(viewsets.ModelViewSet):
    queryset = SourceCollection.objects.filter(is_active=True)
    filter_backends = [filters.SearchFilter, DjangoFilterBackend]
    search_fields = ["title", "title_ar", "description"]
    filterset_fields = ["domain", "is_active"]

    def get_serializer_class(self):
        if self.action == "retrieve":
            user = getattr(self.request, "user", None)
            if user and user.is_authenticated and user.is_staff:
                return SourceCollectionDetailSerializer
            return SourceCollectionPublicDetailSerializer
        return SourceCollectionSerializer

    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            return [AllowAny()]
        return [IsAdminUser()]

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class KnowledgeSourceViewSet(viewsets.ModelViewSet):
    queryset = KnowledgeSource.objects.filter(is_active=True)
    filter_backends = [filters.SearchFilter, DjangoFilterBackend]
    search_fields = ["title", "title_ar", "authors", "description", "key_topics"]
    filterset_fields = ["source_type", "credibility", "collection", "language"]

    def _is_staff(self):
        user = getattr(self.request, "user", None)
        return bool(user and user.is_authenticated and user.is_staff)

    def get_queryset(self):
        # Inactive rows are visible to staff only.
        if self._is_staff():
            return KnowledgeSource.objects.all()
        return KnowledgeSource.objects.filter(is_active=True)

    def get_serializer_class(self):
        public = not self._is_staff()
        if self.action == "retrieve":
            return (
                KnowledgeSourcePublicDetailSerializer
                if public else KnowledgeSourceDetailSerializer
            )
        if self.action == "rights":
            return KnowledgeSourceRightsSerializer
        if self.action in ["create", "update", "partial_update"]:
            return KnowledgeSourceCreateSerializer
        return (
            KnowledgeSourcePublicListSerializer
            if public else KnowledgeSourceListSerializer
        )

    def get_permissions(self):
        # Staff only, unless the public library flag is on (default off).
        if self.action in ["list", "retrieve"] and getattr(
            settings, "KB_PUBLIC_LIBRARY_ENABLED", False
        ):
            return [AllowAny()]
        return [IsAdminUser()]

    @action(detail=False, methods=["get"], url_path="by-topic")
    def by_topic(self, request):
        """Find sources by key topic."""
        topic = request.query_params.get("topic", "")
        if not topic:
            return Response(
                {"detail": "topic query param required"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        sources = self.get_queryset().filter(key_topics__contains=[topic])
        serializer = KnowledgeSourceListSerializer(sources, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=["patch"], url_path="rights")
    def rights(self, request, pk=None):
        """Staff write path for rights fields (P15 T2). One audit row per change."""
        source = self.get_object()
        ser = KnowledgeSourceRightsSerializer(source, data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        data = dict(ser.validated_data)
        reviewed = data.pop("reviewed", False)
        before = {f: getattr(source, f) for f in RIGHTS_WRITABLE}
        with transaction.atomic():
            for field, value in data.items():
                setattr(source, field, value)
            if data:
                source.save()  # allowed_use change clears the review stamp
            if reviewed:
                try:
                    source.mark_rights_reviewed(request.user)
                except RightsError as exc:
                    transaction.set_rollback(True)
                    return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
            changes = {
                f: {"old": before[f], "new": getattr(source, f)}
                for f in data if before[f] != getattr(source, f)
            }
            if reviewed:
                changes["rights_reviewed"] = True
            if changes:
                audit.record(
                    request.user, "update", "KnowledgeSource",
                    object_id=source.pk, object_repr=source.title,
                    changes=changes, request=request,
                )
        source.refresh_from_db()
        return Response(KnowledgeSourceDetailSerializer(source).data)

    @action(detail=True, methods=["get"], url_path="citations")
    def citations(self, request, pk=None):
        """Get all citations for a specific source."""
        source = self.get_object()
        citations = ContentCitation.objects.filter(source=source)
        serializer = ContentCitationSerializer(citations, many=True)
        return Response(serializer.data)


class ContentCitationViewSet(viewsets.ModelViewSet):
    queryset = ContentCitation.objects.all()
    serializer_class = ContentCitationSerializer
    permission_classes = [IsAdminUser]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["source", "content_type"]

    def get_permissions(self):
        if self.action == "for_content":
            return [AllowAny()]
        return [IsAdminUser()]

    @action(detail=False, methods=["get"], url_path="for-content")
    def for_content(self, request):
        """Get citations for a specific content object."""
        content_type_param = request.query_params.get("content_type")
        object_id = request.query_params.get("object_id")
        if not content_type_param or not object_id:
            return Response(
                {"detail": "content_type and object_id params required"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Support both content_type ID (int) and model name (string)
        try:
            content_type_id = int(content_type_param)
        except (ValueError, TypeError):
            ct = ContentType.objects.filter(model=content_type_param).first()
            if not ct:
                return Response(
                    {"detail": f"Unknown content type: {content_type_param}"},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            content_type_id = ct.id

        citations = self.get_queryset().filter(
            content_type_id=content_type_id, object_id=object_id
        )
        user = getattr(request, "user", None)
        if not (user and user.is_authenticated and user.is_staff):
            # Kill switch (default ON): KB_SOURCES_PANEL_ENABLED=0 empties the learner panel.
            if not getattr(settings, "KB_SOURCES_PANEL_ENABLED", True):
                return Response([])
            citations = citations.filter(source__is_active=True).select_related("source")
            return Response(ContentCitationPublicSerializer(citations, many=True).data)
        serializer = self.get_serializer(citations, many=True)
        return Response(serializer.data)


class QualityStandardViewSet(viewsets.ModelViewSet):
    queryset = QualityStandard.objects.all()
    serializer_class = QualityStandardSerializer
    permission_classes = [IsAdminUser]
    filterset_fields = ["domain"]


class GenerationAuditViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = GenerationAudit.objects.all()
    serializer_class = GenerationAuditSerializer
    permission_classes = [IsAdminUser]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["status", "model_id", "content_type"]

    @action(detail=False, methods=["get"], url_path="pending-review")
    def pending_review(self, request):
        """Get all generations pending review."""
        pending = self.get_queryset().filter(status="pending")
        serializer = self.get_serializer(pending, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=["post"], url_path="review")
    def review(self, request, pk=None):
        """Approve or reject a generation."""
        audit = self.get_object()
        new_status = request.data.get("status")
        if new_status not in ["approved", "rejected"]:
            return Response(
                {"detail": "status must be 'approved' or 'rejected'"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        from django.core.exceptions import ValidationError
        from django.utils import timezone

        audit.status = new_status
        audit.reviewed_by = request.user
        audit.reviewed_at = timezone.now()
        audit.review_notes = request.data.get("notes", "")
        try:
            audit.save()
        except ValidationError as exc:
            return Response(
                {"detail": " ".join(exc.messages)}, status=status.HTTP_403_FORBIDDEN
            )
        return Response(self.get_serializer(audit).data)


# ============================================================================
# CONCEPT GRAPH VIEWS
# ============================================================================


class ConceptViewSet(viewsets.ModelViewSet):
    """Admin CRUD for concept graph nodes."""

    permission_classes = [IsAdminUser]
    serializer_class = ConceptSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ["domain"]
    search_fields = ["name_en", "name_ar"]

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False):
            return Concept.objects.none()
        return Concept.objects.select_related('domain', 'terminology').order_by('name_en')


class ConceptRelationshipViewSet(viewsets.ModelViewSet):
    """Admin CRUD for concept graph edges."""

    permission_classes = [IsAdminUser]
    serializer_class = ConceptRelationshipSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["relationship_type", "source_concept", "target_concept"]

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False):
            return ConceptRelationship.objects.none()
        return ConceptRelationship.objects.select_related(
            'source_concept', 'target_concept'
        ).order_by('-created_at')
