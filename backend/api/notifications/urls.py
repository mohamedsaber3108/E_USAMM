from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    NotificationViewSet,
    NotificationPreferenceViewSet,
    AdminNotificationViewSet,
    AdminEmailLogViewSet,
)

from .unsubscribe_views import UnsubscribeView
from .views_ai_drafts import AIDraftApproveView, AIDraftView
from .views_automations_admin import AutomationsAdminView
from .views_pause import MailPauseView, MailResumeView
from .views_timeline import LearnerTimelineView
from .views_campaigns import (
    CampaignApproveView, CampaignCancelView, CampaignDetailView, CampaignListView,
    CampaignPreviewView, CampaignReportView, CampaignSendNextBatchView, CampaignSendView,
    CampaignSubmitView, CampaignTestSendView,
)

router = DefaultRouter()
router.register(r"notifications", NotificationViewSet, basename="notification")
router.register(
    r"preferences", NotificationPreferenceViewSet, basename="notification-preference"
)
router.register(r"admin/notifications", AdminNotificationViewSet, basename="admin-notification")
router.register(r"admin/email-logs", AdminEmailLogViewSet, basename="admin-email-log")

urlpatterns = [
    path("unsubscribe/<str:token>/", UnsubscribeView.as_view(), name="email-unsubscribe"),
    path("admin/templates/ai-draft/", AIDraftView.as_view(), name="admin-email-template-ai-draft"),
    path("admin/templates/<int:pk>/approve/", AIDraftApproveView.as_view(), name="admin-email-template-approve"),
    path("admin/automations/", AutomationsAdminView.as_view(), name="admin-automations"),
    path("admin/campaigns/", CampaignListView.as_view(), name="admin-campaign-list"),
    path("admin/campaigns/<int:pk>/", CampaignDetailView.as_view(), name="admin-campaign-detail"),
    path("admin/campaigns/<int:pk>/preview/", CampaignPreviewView.as_view(), name="admin-campaign-preview"),
    path("admin/campaigns/<int:pk>/test-send/", CampaignTestSendView.as_view(), name="admin-campaign-test-send"),
    path("admin/campaigns/<int:pk>/submit/", CampaignSubmitView.as_view(), name="admin-campaign-submit"),
    path("admin/campaigns/<int:pk>/approve/", CampaignApproveView.as_view(), name="admin-campaign-approve"),
    path("admin/campaigns/<int:pk>/send/", CampaignSendView.as_view(), name="admin-campaign-send"),
    path("admin/campaigns/<int:pk>/send-next-batch/", CampaignSendNextBatchView.as_view(), name="admin-campaign-send-next-batch"),
    path("admin/campaigns/<int:pk>/cancel/", CampaignCancelView.as_view(), name="admin-campaign-cancel"),
    path("admin/campaigns/<int:pk>/report/", CampaignReportView.as_view(), name="admin-campaign-report"),
    path("admin/users/<int:user_id>/timeline/", LearnerTimelineView.as_view(), name="admin-learner-timeline"),
    path("admin/mail-pause/", MailPauseView.as_view(), name="admin-mail-pause"),
    path("admin/mail-pause/resume/", MailResumeView.as_view(), name="admin-mail-resume"),
    path("", include("api.notifications.urls_inbox")),
    path("", include(router.urls)),
]
