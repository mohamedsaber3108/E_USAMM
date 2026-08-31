"""
Onboarding & Tour Configuration URLs
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    OnboardingStepViewSet,
    TourAnalyticsViewSet,
    TourConfigViewSet,
    AdminLearningPathViewSet,
)
from .quiz_views import (
    OnboardingQuestionsView,
    OnboardingSubmitView,
    OnboardingPathView,
    LearningPathListView,
    MyPathView,
)

router = DefaultRouter()
router.register(r"steps", OnboardingStepViewSet, basename="onboarding-step")
router.register(r"analytics", TourAnalyticsViewSet, basename="tour-analytics")
router.register(r"config", TourConfigViewSet, basename="tour-config")
router.register(r"admin/learning-paths", AdminLearningPathViewSet, basename="admin-learning-path")

urlpatterns = [
    path("", include(router.urls)),
    # Quiz flow endpoints
    path("questions/", OnboardingQuestionsView.as_view(), name="onboarding-questions"),
    path("submit/", OnboardingSubmitView.as_view(), name="onboarding-submit"),
    path("path/", OnboardingPathView.as_view(), name="onboarding-path"),
    # Learning path catalog & active path
    path("learning-paths/", LearningPathListView.as_view(), name="learning-path-list"),
    path("my-path/", MyPathView.as_view(), name="my-path"),
]