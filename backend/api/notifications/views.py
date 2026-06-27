"""
Notification Views - ViewSets for user notifications and preferences
"""

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.db.models import Q

from .models import Notification, NotificationPreference
from .serializers import (
    NotificationSerializer,
    NotificationListSerializer,
    NotificationPreferenceSerializer,
    MarkReadSerializer,
    BulkActionSerializer,
)


class NotificationViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for managing user notifications.
    """

    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """Only return the current user's notifications"""
        if getattr(self, "swagger_fake_view", False):
            return Notification.objects.none()
        queryset = Notification.objects.filter(user=self.request.user)

        # Filter by read status
        is_read = self.request.query_params.get("is_read")
        if is_read is not None:
            is_read_bool = is_read.lower() == "true"
            queryset = queryset.filter(is_read=is_read_bool)

        # Filter by type
        notif_type = self.request.query_params.get("notif_type")
        if notif_type:
            queryset = queryset.filter(notif_type=notif_type)

        return queryset

    def get_serializer_class(self):
        if self.action == "list":
            return NotificationListSerializer
        return NotificationSerializer

    @action(detail=True, methods=["post"], url_path="read")
    def mark_read(self, request, pk=None):
        """Mark a notification as read"""
        notification = self.get_object()
        notification.is_read = True
        notification.read_at = timezone.now()
        notification.save()
        return Response({"detail": _("Notification marked as read.")})

    @action(detail=True, methods=["post"], url_path="unread")
    def mark_unread(self, request, pk=None):
        """Mark a notification as unread"""
        notification = self.get_object()
        notification.is_read = False
        notification.read_at = None
        notification.save()
        return Response({"detail": _("Notification marked as unread.")})

    @action(detail=False, methods=["post"], url_path="mark-read")
    def mark_multiple_read(self, request):
        """Mark multiple notifications as read"""
        serializer = MarkReadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        notification_ids = serializer.validated_data["notification_ids"]
        updated = Notification.objects.filter(
            id__in=notification_ids, user=request.user
        ).update(is_read=True, read_at=timezone.now())

        return Response({"detail": _(f"{updated} notifications marked as read.")})

    @action(detail=False, methods=["post"], url_path="mark-all-read")
    def mark_all_read(self, request):
        """Mark all notifications as read"""
        updated = Notification.objects.filter(user=request.user, is_read=False).update(
            is_read=True, read_at=timezone.now()
        )

        return Response({"detail": _(f"{updated} notifications marked as read.")})

    @action(detail=False, methods=["post"], url_path="bulk-action")
    def bulk_action(self, request):
        """Perform bulk action on notifications"""
        serializer = BulkActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        action_type = serializer.validated_data["action"]
        notification_ids = serializer.validated_data["notification_ids"]

        notifications = Notification.objects.filter(
            id__in=notification_ids, user=request.user
        )

        if action_type == "read":
            notifications.update(is_read=True, read_at=timezone.now())
            return Response(
                {"detail": _(f"{notifications.count()} notifications marked as read.")}
            )
        elif action_type == "unread":
            notifications.update(is_read=False, read_at=None)
            return Response(
                {
                    "detail": _(
                        f"{notifications.count()} notifications marked as unread."
                    )
                }
            )
        elif action_type == "delete":
            count = notifications.count()
            notifications.delete()
            return Response({"detail": _(f"{count} notifications deleted.")})

        return Response(
            {"detail": _("Invalid action.")}, status=status.HTTP_400_BAD_REQUEST
        )

    @action(detail=False, methods=["get"], url_path="unread-count")
    def unread_count(self, request):
        """Get count of unread notifications"""
        count = Notification.objects.filter(user=request.user, is_read=False).count()
        return Response({"unread_count": count})

    @action(detail=False, methods=["get"], url_path="recent")
    def get_recent(self, request):
        """Get recent notifications (last 5)"""
        recent = self.get_queryset()[:5]
        serializer = NotificationListSerializer(recent, many=True)
        return Response(serializer.data)


class NotificationPreferenceViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing user notification preferences.
    """

    serializer_class = NotificationPreferenceSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """Only return the current user's preferences"""
        if getattr(self, "swagger_fake_view", False):
            return NotificationPreference.objects.none()
        return NotificationPreference.objects.filter(user=self.request.user)

    def get_object(self):
        """Get or create preferences for the current user"""
        obj, created = NotificationPreference.objects.get_or_create(
            user=self.request.user
        )
        return obj

    def list(self, request, *args, **kwargs):
        """Return the user's preferences (single object)"""
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return Response(serializer.data)

    def update(self, request, *args, **kwargs):
        """Update the user's preferences"""
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    @action(detail=False, methods=["post"], url_path="reset")
    def reset_to_defaults(self, request):
        """Reset preferences to defaults"""
        instance = self.get_object()
        instance.email_course_updates = True
        instance.email_achievements = True
        instance.email_reminders = True
        instance.email_streak_warnings = True
        instance.email_promotions = False
        instance.email_newsletter = False
        instance.push_enabled = True
        instance.push_course_updates = True
        instance.push_achievements = True
        instance.push_reminders = True
        instance.push_streak_warnings = True
        instance.quiet_hours_start = None
        instance.quiet_hours_end = None
        instance.digest_enabled = False
        instance.digest_frequency = "daily"
        instance.save()

        serializer = self.get_serializer(instance)
        return Response(
            {
                "detail": _("Preferences reset to defaults."),
                "preferences": serializer.data,
            }
        )
