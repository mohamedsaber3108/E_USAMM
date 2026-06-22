from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import UserActivityViewSet, CourseAnalyticsViewSet, UserLearningStatsViewSet

router = DefaultRouter()
router.register(r"activity", UserActivityViewSet, basename="user-activity")
router.register(r"course-stats", CourseAnalyticsViewSet, basename="course-analytics")
router.register(r"my-stats", UserLearningStatsViewSet, basename="user-learning-stats")

urlpatterns = [
    path("", include(router.urls)),
]
