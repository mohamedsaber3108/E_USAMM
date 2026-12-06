from django.urls import path

from .views import (
    PracticeProblemListView,
    PracticeProblemDetailView,
    PracticeSubmitView,
    PracticeHistoryView,
)
from .views_v2 import (
    AttemptView,
    HintView,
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
]
