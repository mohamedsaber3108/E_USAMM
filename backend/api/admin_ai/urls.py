"""
Admin AI Chat URL Configuration
"""
from django.urls import path

from .views import (
    AdminAIChatView,
    AdminAnalyticsView,
    AdminDashboardView,
    AdminUserDetailView,
    AdminUserStatsView,
    AdminUsersView,
)
from .views_ai_control import (
    CredentialDeactivateView,
    CredentialPrimaryView,
    CredentialListCreateView,
    CredentialRotateView,
    CredentialTestView,
)
from .admin_notifications import AdminInboxAckView, AdminInboxView, AdminModulesView
from .views_agent_caps import AgentCapsView
from .views_copilot_execute import (
    CopilotPlanApproveView, CopilotPlanView, CopilotStepApproveView, CopilotStepRunView,
)
from .views_ai_discovery import (
    CredentialDiscoverView, TaskRouteResetView, TaskRouteSaveView, TaskRouteSoftResetView,
)
from api.core.views_mailbox import MailboxCredentialView, MailboxListView, MailboxSendTestView
from .views_ai_switches import AISwitchesView
from .views_ai_budgets import (
    AIBudgetsView, FeatureGroupDetailView, FeatureGroupsView, FxView, LimitDetailView, LimitsView, PauseView,
    UserOverridesView,
)
from .views_ai_cost_report import (
    AICostAlertsView, AICostBreakdownCsvView, AICostBreakdownView, AICostProjectionView, AICostSummaryView,
)
from .views_launch_state import AdminLaunchStateView
from .views_errors import AdminServerErrorListView
from .views_insights import CourseHealthView, SearchQueriesView
from .views_ops import (
    AdminAuditLogListView,
    AdminBackupStatusView,
    AdminFeatureFlagsView,
    AdminIntegrationsView,
    AdminLeaderboardAnalyticsView,
    AdminMonthlyReportView,
    AdminSystemHealthView,
)
from .views_synthetic import AdminSyntheticView
from .views_learner360 import AdminLearner360View
from .views_users import (
    AdminUserAccessView,
    AdminUserGrantRevokeView,
    AdminUserGrantsView,
    AdminUserNotesView,
    AdminUserTimelineView,
)

app_name = 'admin_ai'

urlpatterns = [
    path('chat/', AdminAIChatView.as_view(), name='chat'),
    path('dashboard/', AdminDashboardView.as_view(), name='dashboard'),
    path('analytics/', AdminAnalyticsView.as_view(), name='analytics'),
    path('users/', AdminUsersView.as_view(), name='admin-users-list'),
    path('users/stats/', AdminUserStatsView.as_view(), name='admin-users-stats'),
    path('users/<int:user_id>/', AdminUserDetailView.as_view(), name='admin-user-detail'),
    path('users/<int:user_id>/timeline/', AdminUserTimelineView.as_view(), name='admin-user-timeline'),
    path('users/<int:user_id>/notes/', AdminUserNotesView.as_view(), name='admin-user-notes'),
    path('users/<int:user_id>/grants/', AdminUserGrantsView.as_view(), name='admin-user-grants'),
    path('users/<int:user_id>/grants/<int:grant_id>/revoke/', AdminUserGrantRevokeView.as_view(),
         name='admin-user-grant-revoke'),
    path('users/<int:user_id>/360/', AdminLearner360View.as_view(), name='admin-user-360'),
    path('users/<int:user_id>/access/', AdminUserAccessView.as_view(), name='admin-user-access'),
    path('audit-log/', AdminAuditLogListView.as_view(), name='admin-audit-log'),
    path('health/', AdminSystemHealthView.as_view(), name='admin-health'),
    path('synthetic/', AdminSyntheticView.as_view(), name='admin-synthetic'),
    path('leaderboard-analytics/', AdminLeaderboardAnalyticsView.as_view(), name='admin-leaderboard-analytics'),
    path('monthly-report/', AdminMonthlyReportView.as_view(), name='admin-monthly-report'),
    path('backup-status/', AdminBackupStatusView.as_view(), name='admin-backup-status'),
    path('integrations/', AdminIntegrationsView.as_view(), name='admin-integrations'),
    path('server-errors/', AdminServerErrorListView.as_view(), name='admin-server-errors'),
    path('modules/', AdminModulesView.as_view(), name='admin-modules'),
    path('inbox/', AdminInboxView.as_view(), name='admin-inbox'),
    path('inbox/<int:pk>/ack/', AdminInboxAckView.as_view(), name='admin-inbox-ack'),
    path('feature-flags/', AdminFeatureFlagsView.as_view(), name='admin-feature-flags'),
    path('ai-control/search-queries/', SearchQueriesView.as_view(), name='ai-search-queries'),
    path('ai-control/course-health/', CourseHealthView.as_view(), name='ai-course-health'),
    path('launch-state/', AdminLaunchStateView.as_view(), name='admin-launch-state'),
    path('ai-control/credentials/', CredentialListCreateView.as_view(), name='ai-credentials'),
    path('ai-control/credentials/<int:pk>/rotate/', CredentialRotateView.as_view(), name='ai-credentials-rotate'),
    path('ai-control/credentials/<int:pk>/deactivate/', CredentialDeactivateView.as_view(),
         name='ai-credentials-deactivate'),
    path('ai-control/credentials/<int:pk>/primary/', CredentialPrimaryView.as_view(),
         name='ai-credentials-primary'),
    path('ai-control/credentials/<int:pk>/test/', CredentialTestView.as_view(), name='ai-credentials-test'),
    path('ai-control/credentials/<int:pk>/discover/', CredentialDiscoverView.as_view(),
         name='ai-credentials-discover'),
    path('ai-control/agent-caps/', AgentCapsView.as_view(), name='ai-agent-caps'),
    path('ai-control/routes/', TaskRouteSaveView.as_view(), name='ai-routes'),
    path('ai-control/routes/reset/', TaskRouteResetView.as_view(), name='ai-routes-reset'),
    path('ai-control/routes/<str:task>/reset/', TaskRouteSoftResetView.as_view(), name='ai-routes-soft-reset'),
    path('ai-control/switches/', AISwitchesView.as_view(), name='ai-switches'),
    path('ai-control/budgets/', AIBudgetsView.as_view(), name='ai-budgets'),
    path('ai-control/limits/', LimitsView.as_view(), name='ai-limits'),
    path('ai-control/limits/user-overrides/', UserOverridesView.as_view(), name='ai-limits-user-overrides'),
    path('ai-control/limits/<int:pk>/', LimitDetailView.as_view(), name='ai-limit-detail'),
    path('ai-control/feature-groups/', FeatureGroupsView.as_view(), name='ai-feature-groups'),
    path('ai-control/feature-groups/<int:pk>/', FeatureGroupDetailView.as_view(), name='ai-feature-group-detail'),
    path('ai-control/pause/', PauseView.as_view(), name='ai-pause'),
    path('ai-control/fx/', FxView.as_view(), name='ai-fx'),
    path('ai-control/reports/summary/', AICostSummaryView.as_view(), name='ai-cost-summary'),
    path('ai-control/reports/breakdown/', AICostBreakdownView.as_view(), name='ai-cost-breakdown'),
    path('ai-control/reports/breakdown.csv', AICostBreakdownCsvView.as_view(), name='ai-cost-breakdown-csv'),
    path('ai-control/reports/projection/', AICostProjectionView.as_view(), name='ai-cost-projection'),
    path('ai-control/reports/alerts/', AICostAlertsView.as_view(), name='ai-cost-alerts'),
    path('copilot/plans/', CopilotPlanView.as_view(), name='copilot-plan'),
    path('copilot/plans/<str:plan_id>/approve/', CopilotPlanApproveView.as_view(), name='copilot-plan-approve'),
    path('copilot/plans/<str:plan_id>/steps/<int:step>/approve/', CopilotStepApproveView.as_view(),
         name='copilot-step-approve'),
    path('copilot/plans/<str:plan_id>/steps/<int:step>/run/', CopilotStepRunView.as_view(), name='copilot-step-run'),
    path('mailboxes/', MailboxListView.as_view(), name='mailboxes'),
    path('mailboxes/<int:pk>/credential/', MailboxCredentialView.as_view(), name='mailbox-credential'),
    path('mailboxes/<int:pk>/send-test/', MailboxSendTestView.as_view(), name='mailbox-send-test'),
]
