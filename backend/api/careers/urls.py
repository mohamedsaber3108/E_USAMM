from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    CareerGoalViewSet,
    RoadmapViewSet,
    UserCareerGoalViewSet,
    AdminCareerGoalViewSet,
    AdminRoadmapViewSet,
    AdminRoadmapStageViewSet,
    AdminRoadmapMilestoneViewSet,
)

router = DefaultRouter()
router.register(r"goals", CareerGoalViewSet, basename="career-goal")
router.register(r"roadmaps", RoadmapViewSet, basename="roadmap")
router.register(r"my-goals", UserCareerGoalViewSet, basename="user-career-goal")
router.register(r"admin/goals", AdminCareerGoalViewSet, basename="admin-career-goal")
router.register(r"admin/roadmaps", AdminRoadmapViewSet, basename="admin-roadmap")
router.register(r"admin/stages", AdminRoadmapStageViewSet, basename="admin-roadmap-stage")
router.register(r"admin/milestones", AdminRoadmapMilestoneViewSet, basename="admin-roadmap-milestone")

urlpatterns = [
    path("", include(router.urls)),
]
