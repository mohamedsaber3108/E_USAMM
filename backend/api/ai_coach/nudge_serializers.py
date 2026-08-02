"""
Serializers for Smart Nudges and Learning Analytics
"""

from rest_framework import serializers
from .models import UserLearningPattern, StudySession, SmartNudge


class UserLearningPatternSerializer(serializers.ModelSerializer):
    best_study_time_message = serializers.SerializerMethodField()
    streak_at_risk = serializers.SerializerMethodField()

    class Meta:
        model = UserLearningPattern
        fields = [
            'best_study_hour',
            'best_study_day',
            'average_session_minutes',
            'total_study_minutes',
            'study_sessions_count',
            'learning_style',
            'completion_rate',
            'average_quiz_score',
            'consecutive_study_days',
            'at_risk_of_dropout',
            'burnout_risk',
            'best_study_time_message',
            'streak_at_risk',
            'weak_skills',
        ]

    def get_best_study_time_message(self, obj):
        request = self.context.get('request')
        language = 'ar' if request and request.LANGUAGE_CODE == 'ar' else 'en'
        return obj.get_best_study_time_message(language)

    def get_streak_at_risk(self, obj):
        return obj.calculate_streak_risk()


class StudySessionSerializer(serializers.ModelSerializer):
    course_title = serializers.CharField(source='course.title', read_only=True)
    duration_human = serializers.SerializerMethodField()

    class Meta:
        model = StudySession
        fields = [
            'id',
            'course',
            'course_title',
            'started_at',
            'ended_at',
            'duration_minutes',
            'duration_human',
            'cards_completed',
            'quizzes_attempted',
            'quizzes_passed',
            'focus_score',
        ]
        read_only_fields = ['started_at', 'ended_at', 'duration_minutes']

    def get_duration_human(self, obj):
        if obj.duration_minutes < 60:
            return f"{obj.duration_minutes} min"
        hours = obj.duration_minutes // 60
        minutes = obj.duration_minutes % 60
        return f"{hours}h {minutes}m"


class SmartNudgeSerializer(serializers.ModelSerializer):
    is_active = serializers.SerializerMethodField()

    class Meta:
        model = SmartNudge
        fields = [
            'id',
            'nudge_type',
            'title',
            'title_ar',
            'message',
            'message_ar',
            'expression',
            'pose',
            'cta_label',
            'cta_label_ar',
            'cta_url',
            'priority',
            'related_course_id',
            'context_data',
            'is_dismissed',
            'is_actioned',
            'is_active',
            'created_at',
            'expires_at',
        ]
        read_only_fields = ['created_at']

    def get_is_active(self, obj):
        return obj.is_active()


class SmartNudgeCreateSerializer(serializers.Serializer):
    """Serializer for generating smart nudges"""
    force_refresh = serializers.BooleanField(default=False)
    limit = serializers.IntegerField(default=3, min_value=1, max_value=10)
