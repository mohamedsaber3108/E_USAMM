from django.urls import path

from .views import (
    BatchDetailView,
    BatchListView,
    CommitView,
    DryRunView,
    ErrorFileView,
    ImportPreviewView,
    OptionsView,
    RowFixView,
    UndoView,
)

urlpatterns = [
    path("preview/", ImportPreviewView.as_view(), name="people-import-preview"),
    path("options/", OptionsView.as_view(), name="people-import-options"),
    path("batches/", BatchListView.as_view(), name="people-import-batches"),
    path("batches/<int:pk>/", BatchDetailView.as_view(), name="people-import-batch"),
    path("batches/<int:pk>/rows/<int:row_no>/", RowFixView.as_view(), name="people-import-row"),
    path("batches/<int:pk>/commit/", CommitView.as_view(), name="people-import-commit"),
    path("batches/<int:pk>/dry-run/", DryRunView.as_view(), name="people-import-dry-run"),
    path("batches/<int:pk>/undo/", UndoView.as_view(), name="people-import-undo"),
    path("batches/<int:pk>/errors.csv", ErrorFileView.as_view(), name="people-import-errors"),
]
