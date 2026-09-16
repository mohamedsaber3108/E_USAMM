from django.urls import path

from .views import (
    PracticeProblemListView,
    PracticeProblemDetailView,
    PracticeSubmitView,
    PracticeHistoryView,
)

urlpatterns = [
    path("problems/", PracticeProblemListView.as_view(), name="practice-problem-list"),
    path("problems/<int:pk>/", PracticeProblemDetailView.as_view(), name="practice-problem-detail"),
    path("problems/<int:problem_id>/submit/", PracticeSubmitView.as_view(), name="practice-submit"),
    path("history/", PracticeHistoryView.as_view(), name="practice-history"),
]
