from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    TranslationStatusView,
    TranslateCourseView,
    TranslateBulkView,
    AdminTranslationGlossaryViewSet,
)

router = DefaultRouter()
router.register(r"glossary", AdminTranslationGlossaryViewSet, basename="translation-glossary")

urlpatterns = [
    path("", include(router.urls)),
    path("status/", TranslationStatusView.as_view(), name="translation-status"),
    path("course/<int:course_id>/", TranslateCourseView.as_view(), name="translate-course"),
    path("bulk/", TranslateBulkView.as_view(), name="translate-bulk"),
]
