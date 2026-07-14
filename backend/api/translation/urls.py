from django.urls import path
from .views import TranslationStatusView, TranslateCourseView, TranslateBulkView

urlpatterns = [
    path("status/", TranslationStatusView.as_view(), name="translation-status"),
    path("course/<int:course_id>/", TranslateCourseView.as_view(), name="translate-course"),
    path("bulk/", TranslateBulkView.as_view(), name="translate-bulk"),
]
