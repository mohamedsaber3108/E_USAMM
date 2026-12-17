from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    UserActivityViewSet,
    CourseAnalyticsViewSet,
    UserLearningStatsViewSet,
    admin_overview,
    user_growth,
    course_performance,
)
from .views_experiments import (
    ExperimentDetailView,
    ExperimentListView,
    ExperimentStartView,
    ExperimentStopView,
    ExperimentWinnerView,
)
from .views_insights import AdminFunnelView, AdminHeatmapView, AdminSegmentsView, MyInsightsView
from .views_room import RoomFeedView
from .views_presence import HeartbeatView, OnlineNowView

router = DefaultRouter()
router.register(r"activity", UserActivityViewSet, basename="user-activity")
router.register(r"course-stats", CourseAnalyticsViewSet, basename="course-analytics")
router.register(r"my-stats", UserLearningStatsViewSet, basename="user-learning-stats")

urlpatterns = [
    path("my-insights/", MyInsightsView.as_view(), name="my-insights"),
    path("admin/funnel/", AdminFunnelView.as_view(), name="admin-funnel"),
    path("admin/heatmap/", AdminHeatmapView.as_view(), name="admin-heatmap"),
    path("room-feed/", RoomFeedView.as_view(), name="room-feed"),
    path("admin/experiments/", ExperimentListView.as_view(), name="admin-experiments"),
    path("admin/experiments/<int:pk>/", ExperimentDetailView.as_view(), name="admin-experiment"),
    path("admin/experiments/<int:pk>/start/", ExperimentStartView.as_view(), name="admin-experiment-start"),
    path("admin/experiments/<int:pk>/stop/", ExperimentStopView.as_view(), name="admin-experiment-stop"),
    path("admin/experiments/<int:pk>/winner/", ExperimentWinnerView.as_view(), name="admin-experiment-winner"),
    path("admin/segments/", AdminSegmentsView.as_view(), name="admin-segments"),
    path("heartbeat/", HeartbeatView.as_view(), name="presence-heartbeat"),
    path("online-now/", OnlineNowView.as_view(), name="presence-online-now"),
    path("", include(router.urls)),
    # Admin Analytics Endpoints
    path("overview/", admin_overview, name="admin-analytics-overview"),
    path("users/", user_growth, name="admin-user-growth"),
    path("courses/", course_performance, name="admin-course-performance"),
]
