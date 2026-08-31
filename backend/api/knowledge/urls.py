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

router = DefaultRouter()
router.register(r"tags", SourceTagViewSet, basename="source-tag")
router.register(r"collections", SourceCollectionViewSet, basename="source-collection")
router.register(r"sources", KnowledgeSourceViewSet, basename="knowledge-source")
router.register(r"citations", ContentCitationViewSet, basename="content-citation")
router.register(r"standards", QualityStandardViewSet, basename="quality-standard")
router.register(r"audits", GenerationAuditViewSet, basename="generation-audit")
router.register(r"concepts", ConceptViewSet, basename="concept")
router.register(r"concept-relationships", ConceptRelationshipViewSet, basename="concept-relationship")

urlpatterns = [
    path("", include(router.urls)),
]
