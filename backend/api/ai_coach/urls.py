from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    CoachSessionViewSet,
    TutorSessionViewSet,
    AIInsightViewSet,
    AssessmentAnalysisView,
    PathRecommendationView,
    CoachChatView,
    TutorHelpView,
    SubmissionEvaluationView,
    MasarSuggestionsView,
    MasarSuggestionClickView,
)
from .views_program_assistant import ProgramAssistantView
from .nudge_views import (
    LearningAnalyticsViewSet,
    SmartNudgeViewSet,
)

router = DefaultRouter()
router.register(r"sessions", CoachSessionViewSet, basename="coach-session")
router.register(r"tutor", TutorSessionViewSet, basename="tutor-session")
router.register(r"insights", AIInsightViewSet, basename="ai-insight")
router.register(r"analytics", LearningAnalyticsViewSet, basename="learning-analytics")
router.register(r"nudges", SmartNudgeViewSet, basename="smart-nudge")

urlpatterns = [
    path("", include(router.urls)),
    # AI Feature Endpoints
    path("analyze/", AssessmentAnalysisView.as_view(), name="ai-analyze-assessment"),
    path("recommend/", PathRecommendationView.as_view(), name="ai-recommend-path"),
    path("chat/", CoachChatView.as_view(), name="ai-coach-chat"),
    path("program-assistant/", ProgramAssistantView.as_view(), name="ai-program-assistant"),
    path("help/", TutorHelpView.as_view(), name="ai-tutor-help"),
    path(
        "evaluate/", SubmissionEvaluationView.as_view(), name="ai-evaluate-submission"
    ),
    path("suggestions/", MasarSuggestionsView.as_view(), name="ai-suggestions"),
    path(
        "suggestion-click/",
        MasarSuggestionClickView.as_view(),
        name="ai-suggestion-click",
    ),
]
