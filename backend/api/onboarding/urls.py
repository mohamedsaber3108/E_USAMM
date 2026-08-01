"""
Onboarding & Tour Configuration URLs
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    OnboardingStepViewSet,
    TourAnalyticsViewSet,
    TourConfigViewSet,
)

router = DefaultRouter()
router.register(r"steps", OnboardingStepViewSet, basename="onboarding-step")
router.register(r"analytics", TourAnalyticsViewSet, basename="tour-analytics")
router.register(r"config", TourConfigViewSet, basename="tour-config")

urlpatterns = [
    path("", include(router.urls)),
]