from django.urls import path

from .views_v2 import (
    ActionView, AdvanceView, BriefingView, ConsultView, DebriefView, FinishView, ReflectionView,
    ScenarioListView, SeriesView, SessionCreateView, SessionStateView,
    AdvisorsView, ForecastView,
)
from .views_v2_slice2 import AttemptsView, DailyView, DebriefChatView, LeaderboardView, RewindView
from .views_v2_stakeholders import (
    RoundCloseView, RunCreateView, RunDebriefView, RunStateView, ScenariosView, TurnView,
)

# Mounted at simulations/sim/v2/ by the app urls.py.
urlpatterns = [
    path('stakeholders/scenarios/', ScenariosView.as_view(), name='sim-v3-sh-scenarios'),
    path('stakeholders/runs/', RunCreateView.as_view(), name='sim-v3-sh-create'),
    path('stakeholders/runs/<int:pk>/', RunStateView.as_view(), name='sim-v3-sh-state'),
    path('stakeholders/runs/<int:pk>/turns/', TurnView.as_view(), name='sim-v3-sh-turns'),
    path('stakeholders/runs/<int:pk>/rounds/close/', RoundCloseView.as_view(), name='sim-v3-sh-close'),
    path('stakeholders/runs/<int:pk>/debrief/', RunDebriefView.as_view(), name='sim-v3-sh-debrief'),
    path('scenarios/', ScenarioListView.as_view(), name='sim-v2-scenarios'),
    path('scenarios/<str:scenario>/briefing/', BriefingView.as_view(), name='sim-v2-briefing'),
    path('sessions/', SessionCreateView.as_view(), name='sim-v2-create'),
    path('sessions/<int:pk>/', SessionStateView.as_view(), name='sim-v2-state'),
    path('sessions/<int:pk>/actions/', ActionView.as_view(), name='sim-v2-actions'),
    path('sessions/<int:pk>/series/', SeriesView.as_view(), name='sim-v2-series'),
    path('sessions/<int:pk>/advisors/', AdvisorsView.as_view(), name='sim-v2-advisors'),
    path('sessions/<int:pk>/forecast/', ForecastView.as_view(), name='sim-v2-forecast'),
    path('sessions/<int:pk>/consult/', ConsultView.as_view(), name='sim-v2-consult'),
    path('sessions/<int:pk>/debrief/', DebriefView.as_view(), name='sim-v2-debrief'),
    path('sessions/<int:pk>/debrief/chat/', DebriefChatView.as_view(), name='sim-v2-debrief-chat'),
    path('daily/', DailyView.as_view(), name='sim-v2-daily'),
    path('leaderboard/', LeaderboardView.as_view(), name='sim-v2-leaderboard'),
    path('sessions/<int:pk>/rewind/', RewindView.as_view(), name='sim-v2-rewind'),
    path('sessions/<int:pk>/attempts/', AttemptsView.as_view(), name='sim-v2-attempts'),
    path('sessions/<int:pk>/reflection/', ReflectionView.as_view(), name='sim-v2-reflection'),
    path('sessions/<int:pk>/advance/', AdvanceView.as_view(), name='sim-v2-advance'),
    path('sessions/<int:pk>/finish/', FinishView.as_view(), name='sim-v2-finish'),
]
