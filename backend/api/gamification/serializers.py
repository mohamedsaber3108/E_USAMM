"""
Gamification Serializers - XP, Badges, Levels, Streaks, Challenges
"""

from rest_framework import serializers
from .models import Badge, UserBadge, XPTransaction, Challenge, UserChallenge, DailyStreak, WeeklyGoal


class BadgeSerializer(serializers.ModelSerializer):
    """Serializer for Badge model"""

    class Meta:
        model = Badge
        fields = [
            "id",
            "title",
            "title_ar",
            "description",
            "description_ar",
            "icon",
            "color_hex",
            "rarity",
            "badge_type",
            "criteria_type",
            "criteria_value",
            "xp_reward",
            "active",
            "created_at",
        ]


class BadgeListSerializer(serializers.ModelSerializer):
    """Serializer for badge listing (now includes description and rarity for UI)"""

    class Meta:
        model = Badge
        fields = [
            "id",
            "title",
            "title_ar",
            "description",
            "description_ar",
            "icon",
            "color_hex",
            "rarity",
            "badge_type",
            "xp_reward",
        ]


class UserBadgeSerializer(serializers.ModelSerializer):
    """Serializer for UserBadge with badge details"""

    badge = BadgeListSerializer(read_only=True)

    class Meta:
        model = UserBadge
        fields = ["id", "badge", "earned_at"]


class XPTransactionSerializer(serializers.ModelSerializer):
    """Serializer for XP Transaction"""

    class Meta:
        model = XPTransaction
        fields = [
            "id",
            "amount",
            "source",
            "description",
            "source_type",
            "source_id",
            "created_at",
        ]
        read_only_fields = ["user"]


class ChallengeSerializer(serializers.ModelSerializer):
    """Serializer for Challenge model"""

    class Meta:
        model = Challenge
        fields = [
            "id",
            "title",
            "title_ar",
            "description",
            "description_ar",
            "challenge_type",
            "target_count",
            "action_type",
            "xp_reward",
            "starts_at",
            "ends_at",
            "active",
            "created_at",
        ]


class ChallengeListSerializer(serializers.ModelSerializer):
    """Serializer for challenge listing"""

    class Meta:
        model = Challenge
        fields = [
            "id",
            "title",
            "title_ar",
            "challenge_type",
            "xp_reward",
            "starts_at",
            "ends_at",
            "active",
        ]


class UserChallengeSerializer(serializers.ModelSerializer):
    """Serializer for UserChallenge with challenge details"""

    challenge = ChallengeListSerializer(read_only=True)
    progress_percentage = serializers.FloatField(read_only=True)

    class Meta:
        model = UserChallenge
        fields = [
            "id",
            "challenge",
            "progress",
            "status",
            "progress_percentage",
            "started_at",
            "completed_at",
        ]

    def get_progress_percentage(self, obj):
        """Calculate progress percentage"""
        if obj.challenge.target_count == 0:
            return 0
        return min(100, (obj.progress / obj.challenge.target_count) * 100)


class UserChallengeCreateSerializer(serializers.Serializer):
    """Serializer for joining a challenge"""

    challenge_id = serializers.IntegerField()


class UserChallengeProgressSerializer(serializers.Serializer):
    """Serializer for updating challenge progress"""

    action_type = serializers.CharField()
    count = serializers.IntegerField(min_value=1, default=1)


class DailyStreakSerializer(serializers.ModelSerializer):
    """Serializer for DailyStreak model"""

    class Meta:
        model = DailyStreak
        fields = ["current_streak", "longest_streak", "last_activity_date"]
        read_only_fields = fields


class WeeklyGoalSerializer(serializers.ModelSerializer):
    """Serializer for WeeklyGoal model"""

    progress_percentage = serializers.FloatField(read_only=True)
    is_completed = serializers.BooleanField(read_only=True)
    days_remaining = serializers.SerializerMethodField()

    class Meta:
        model = WeeklyGoal
        fields = [
            "id",
            "week_start",
            "goal_cards",
            "completed_cards",
            "progress_percentage",
            "is_completed",
            "days_remaining",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "completed_cards", "created_at", "updated_at"]

    def get_days_remaining(self, obj):
        """Calculate days remaining in the week"""
        from django.utils import timezone
        today = timezone.now().date()
        week_end = obj.week_start + timezone.timedelta(days=6)
        return max(0, (week_end - today).days)


class WeeklyGoalSetSerializer(serializers.Serializer):
    """Serializer for setting weekly goal"""

    goal_cards = serializers.IntegerField(min_value=1, max_value=100)