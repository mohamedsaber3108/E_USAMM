from django.urls import path

from .views_bulk import (
    BulkRunView, ExportDownloadView, ExportLinkView, ExportRequestView, TagDetailView, TagListView
)

urlpatterns = [
    path("tags/", TagListView.as_view(), name="users-tags"),
    path("tags/<int:pk>/", TagDetailView.as_view(), name="users-tag"),
    path("bulk/", BulkRunView.as_view(), name="users-bulk-run"),
    path("bulk/export/", ExportRequestView.as_view(), name="users-bulk-export"),
    path("bulk/export/<int:approval_id>/link/", ExportLinkView.as_view(), name="users-bulk-export-link"),
    path("bulk/export/<int:approval_id>/", ExportDownloadView.as_view(), name="users-bulk-export-file"),
]
