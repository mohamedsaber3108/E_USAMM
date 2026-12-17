from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    SourceTagViewSet,
    SourceCollectionViewSet,
    KnowledgeSourceViewSet,
    ContentCitationViewSet,
    QualityStandardViewSet,
    GenerationAuditViewSet,
    ConceptViewSet,
    ConceptRelationshipViewSet,
)

from .views_manager import (
    RightsQueueView,
    ChunkPreviewView,
    TestRetrievalView,
    UpdateAlertListView,
    UpdateAlertStatusView,
    IngestionView,
    ActivationCheckView,
    KnowledgeAssetListView,
    KnowledgeAssetStatusView,
)

router = DefaultRouter()
router.register(r"tags", SourceTagViewSet, basename="source-tag")
router.register(r"collections", SourceCollectionViewSet, basename="source-collection")
router.register(r"sources", KnowledgeSourceViewSet, basename="knowledge-source")
router.register(r"citations", ContentCitationViewSet, basename="content-citation")
router.register(r"standards", QualityStandardViewSet, basename="quality-standard")
router.register(r"audits", GenerationAuditViewSet, basename="generation-audit")
router.register(r"concepts", ConceptViewSet, basename="concept")
router.register(r"concept-relationships", ConceptRelationshipViewSet, basename="concept-relationship")

from .skill_tree import SkillTreeView

urlpatterns = [
    path("skill-tree/", SkillTreeView.as_view(), name="skill-tree"),
    path("kb-manager/rights-queue/", RightsQueueView.as_view(), name="kb-rights-queue"),
    path("kb-manager/chunks/", ChunkPreviewView.as_view(), name="kb-chunk-preview"),
    path("kb-manager/test-retrieval/", TestRetrievalView.as_view(), name="kb-test-retrieval"),
    path("kb-manager/activation-check/", ActivationCheckView.as_view(), name="kb-activation-check"),
    path("kb-manager/ingest/", IngestionView.as_view(), name="kb-ingest"),
    path("kb-manager/assets/", KnowledgeAssetListView.as_view(), name="kb-assets"),
    path("kb-manager/assets/<int:pk>/status/", KnowledgeAssetStatusView.as_view(), name="kb-asset-status"),
    path("kb-manager/alerts/", UpdateAlertListView.as_view(), name="kb-alerts"),
    path("kb-manager/alerts/<int:pk>/status/", UpdateAlertStatusView.as_view(), name="kb-alert-status"),
    path("lia-import/", include("api.knowledge.views_lia_import")),  # P27-13a
    path("", include(router.urls)),
]
