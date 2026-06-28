from django.urls import path
from .views import QuizQuestionsView, QuizSubmitView, LearningPathView, OnboardingStatusView

urlpatterns = [
    path("status/", OnboardingStatusView.as_view(), name="onboarding-status"),
    path("questions/", QuizQuestionsView.as_view(), name="onboarding-questions"),
    path("submit/", QuizSubmitView.as_view(), name="onboarding-submit"),
    path("path/", LearningPathView.as_view(), name="onboarding-path"),
]
