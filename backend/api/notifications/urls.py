from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    NotificationViewSet,
    NotificationPreferenceViewSet,
    AdminNotificationViewSet,
    AdminEmailLogViewSet,
)

router = DefaultRouter()
router.register(r"notifications", NotificationViewSet, basename="notification")
router.register(
    r"preferences", NotificationPreferenceViewSet, basename="notification-preference"
)
router.register(r"admin/notifications", AdminNotificationViewSet, basename="admin-notification")
router.register(r"admin/email-logs", AdminEmailLogViewSet, basename="admin-email-log")

urlpatterns = [
    path("", include(router.urls)),
]
