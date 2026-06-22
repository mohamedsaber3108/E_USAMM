from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import CareerGoalViewSet, RoadmapViewSet, UserCareerGoalViewSet

router = DefaultRouter()
router.register(r"goals", CareerGoalViewSet, basename="career-goal")
router.register(r"roadmaps", RoadmapViewSet, basename="roadmap")
router.register(r"my-goals", UserCareerGoalViewSet, basename="user-career-goal")

urlpatterns = [
    path("", include(router.urls)),
]
