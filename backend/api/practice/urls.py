from django.urls import path

from .views import (
    PracticeProblemListView,
    PracticeProblemDetailView,
    PracticeSubmitView,
    PracticeHistoryView,
)
from .views_admin import (
    TemplateDetailView,
    TemplateListCreateView,
    TemplatePreviewView,
    TemplatePublishView,
    TemplateRetireView,
    TemplateReviewView,
    TemplateValidateView,
)
from .views_assess import ItemGenerateView, ItemListView, ItemVisibilityView
from .views_v2 import (
    AttemptView,
    DailyDrillView,
    HintView,
    HistoryView,
    InstanceDetailView,
    NextView,
    RevealView,
    TemplateListView,
)

urlpatterns = [
    path("problems/", PracticeProblemListView.as_view(), name="practice-problem-list"),
    path("problems/<int:pk>/", PracticeProblemDetailView.as_view(), name="practice-problem-detail"),
    path("problems/<int:problem_id>/submit/", PracticeSubmitView.as_view(), name="practice-submit"),
    path("history/", PracticeHistoryView.as_view(), name="practice-history"),
    # P14 T6: v2 (ADR-P14-005). Every one answers 404 while PRACTICE_V2_ENABLED is off.
    path("v2/templates/", TemplateListView.as_view(), name="practice-v2-templates"),
    path("v2/next/", NextView.as_view(), name="practice-v2-next"),
    path("v2/instances/<int:pk>/", InstanceDetailView.as_view(), name="practice-v2-instance"),
    path("v2/instances/<int:pk>/attempt/", AttemptView.as_view(), name="practice-v2-attempt"),
    path("v2/instances/<int:pk>/hint/", HintView.as_view(), name="practice-v2-hint"),
    path("v2/instances/<int:pk>/reveal/", RevealView.as_view(), name="practice-v2-reveal"),
    path("v2/history/", HistoryView.as_view(), name="practice-v2-history"),
    path("v2/daily/", DailyDrillView.as_view(), name="practice-v2-daily"),
    # P14 T8: staff API. Staff only; not behind PRACTICE_V2_ENABLED (staff review drafts while it is off).
    path("admin/templates/", TemplateListCreateView.as_view(), name="practice-admin-templates"),
    path("admin/templates/<int:pk>/", TemplateDetailView.as_view(), name="practice-admin-template"),
    path("admin/templates/<int:pk>/preview/", TemplatePreviewView.as_view(), name="practice-admin-preview"),
    path("admin/templates/<int:pk>/validate/", TemplateValidateView.as_view(), name="practice-admin-validate"),
    path("admin/templates/<int:pk>/review/", TemplateReviewView.as_view(), name="practice-admin-review"),
    path("admin/templates/<int:pk>/publish/", TemplatePublishView.as_view(), name="practice-admin-publish"),
    path("admin/templates/<int:pk>/retire/", TemplateRetireView.as_view(), name="practice-admin-retire"),
    # P20 A6: staff items across content. Staff only; 404 while ASSESS_V2_ENABLED is off.
    path("admin/items/", ItemListView.as_view(), name="practice-admin-items"),
    path("admin/items/generate/", ItemGenerateView.as_view(), name="practice-admin-items-generate"),
    path("admin/items/<str:kind>/<int:pk>/visibility/", ItemVisibilityView.as_view(), name="practice-admin-item-visibility"),
]
