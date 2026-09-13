"""
Notification Serializers - User notifications and preferences
"""

from rest_framework import serializers
from api.core.engines.localization import LocalizedSerializerMixin
from .models import Notification, NotificationPreference, EmailLog


class NotificationSerializer(LocalizedSerializerMixin, serializers.ModelSerializer):
    """Serializer for Notification — title/body served in request language."""

    localized_fields = ['title', 'body', 'action_text']

    class Meta:
        model = Notification
        fields = [
            "id",
            "notif_type",
            "title",
            "body",
            "action_url",
            "action_text",
            "related_type",
            "related_id",
            "is_read",
            "read_at",
            "created_at",
        ]
        read_only_fields = ["user", "read_at"]


class NotificationListSerializer(LocalizedSerializerMixin, serializers.ModelSerializer):
    """Serializer for listing notifications — title in request language."""

    localized_fields = ['title']

    class Meta:
        model = Notification
        fields = ["id", "notif_type", "title", "is_read", "created_at"]


class NotificationCreateSerializer(serializers.Serializer):
    """Serializer for creating a notification"""

    user_id = serializers.IntegerField()
    notif_type = serializers.CharField()
    title = serializers.CharField()
    body = serializers.CharField()
    action_url = serializers.CharField(required=False, allow_blank=True)
    action_text = serializers.CharField(required=False, allow_blank=True)
    related_type = serializers.CharField(required=False, allow_blank=True)
    related_id = serializers.IntegerField(required=False, allow_null=True)
    send_email = serializers.BooleanField(default=False)


class NotificationPreferenceSerializer(serializers.ModelSerializer):
    """Serializer for NotificationPreference"""

    class Meta:
        model = NotificationPreference
        fields = [
            "id",
            "email_course_updates",
            "email_achievements",
            "email_reminders",
            "email_streak_warnings",
            "email_promotions",
            "email_newsletter",
            "push_enabled",
            "push_course_updates",
            "push_achievements",
            "push_reminders",
            "push_streak_warnings",
            "quiet_hours_start",
            "quiet_hours_end",
            "digest_enabled",
            "digest_frequency",
        ]


class EmailLogSerializer(serializers.ModelSerializer):
    """Serializer for EmailLog"""

    class Meta:
        model = EmailLog
        fields = [
            "id",
            "email_type",
            "subject",
            "recipient_email",
            "status",
            "sent_at",
            "delivered_at",
            "opened_at",
            "clicked_at",
            "error_message",
            "created_at",
        ]
        read_only_fields = ["user", "provider_id"]


class MarkReadSerializer(serializers.Serializer):
    """Serializer for marking notifications as read"""

    notification_ids = serializers.ListField(child=serializers.IntegerField())


class BulkActionSerializer(serializers.Serializer):
    """Serializer for bulk actions on notifications"""

    action = serializers.ChoiceField(choices=["read", "unread", "delete"])
    notification_ids = serializers.ListField(child=serializers.IntegerField())
