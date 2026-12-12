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
    path("", include(router.urls)),
]
