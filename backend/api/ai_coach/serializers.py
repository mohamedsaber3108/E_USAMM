"""
AI Coach Serializers - Career coaching and tutoring sessions
"""

from rest_framework import serializers
from .models import CoachSession, TutorSession, AIInsight


class MessageSerializer(serializers.Serializer):
    """Serializer for chat messages"""

    role = serializers.CharField()
    content = serializers.CharField()
    timestamp = serializers.DateTimeField()


class CoachSessionSerializer(serializers.ModelSerializer):
    """Serializer for Coach Session"""

    class Meta:
        model = CoachSession
        fields = [
            "id",
            "session_type",
            "title",
            "career_goal",
            "course",
            "messages",
            "message_count",
            "active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["user", "message_count"]


class CoachSessionListSerializer(serializers.ModelSerializer):
    """Serializer for listing coach sessions"""

    class Meta:
        model = CoachSession
        fields = [
            "id",
            "session_type",
            "title",
            "message_count",
            "active",
            "updated_at",
        ]


class CoachSessionCreateSerializer(serializers.Serializer):
    """Serializer for creating a new coach session"""

    session_type = serializers.CharField()
    title = serializers.CharField(required=False, allow_blank=True)
    career_goal_id = serializers.IntegerField(required=False, allow_null=True)
    course_id = serializers.IntegerField(required=False, allow_null=True)


class CoachMessageSerializer(serializers.Serializer):
    """Serializer for sending a message to the coach"""

    message = serializers.CharField()
    context = serializers.DictField(required=False)


class TutorSessionSerializer(serializers.ModelSerializer):
    """Serializer for Tutor Session"""

    class Meta:
        model = TutorSession
        fields = [
            "id",
            "course",
            "card",
            "messages",
            "current_topic",
            "message_count",
            "active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["user", "message_count"]


class TutorSessionListSerializer(serializers.ModelSerializer):
    """Serializer for listing tutor sessions"""

    course_title = serializers.CharField(source="course.title", read_only=True)

    class Meta:
        model = TutorSession
        fields = [
            "id",
            "course",
            "course_title",
            "card",
            "current_topic",
            "message_count",
            "active",
            "updated_at",
        ]


class TutorSessionCreateSerializer(serializers.Serializer):
    """Serializer for creating a new tutor session"""

    course_id = serializers.IntegerField()
    card_id = serializers.IntegerField(required=False, allow_null=True)


class TutorMessageSerializer(serializers.Serializer):
    """Serializer for sending a message to the tutor"""

    message = serializers.CharField()
    card_id = serializers.IntegerField(required=False, allow_null=True)


class AIInsightSerializer(serializers.ModelSerializer):
    """Serializer for AI Insight"""

    class Meta:
        model = AIInsight
        fields = [
            "id",
            "insight_type",
            "title",
            "description",
            "related_course",
            "related_skill",
            "confidence",
            "action_suggested",
            "action_url",
            "is_dismissed",
            "is_actioned",
            "created_at",
        ]
        read_only_fields = ["user"]


class AIInsightListSerializer(serializers.ModelSerializer):
    """Serializer for listing AI insights"""

    class Meta:
        model = AIInsight
        fields = [
            "id",
            "insight_type",
            "title",
            "confidence",
            "is_dismissed",
            "created_at",
        ]
