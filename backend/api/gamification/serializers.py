"""
Gamification Serializers - XP, Badges, Levels, Streaks, Challenges
"""

from rest_framework import serializers
from api.core.engines.localization import LocalizedSerializerMixin, get_request_language
from .models import Badge, UserBadge, XPTransaction, Challenge, UserChallenge, DailyStreak, WeeklyGoal, GlobalChallenge, ChallengeParticipant


class BadgeSerializer(LocalizedSerializerMixin, serializers.ModelSerializer):
    """Serializer for Badge model — returns title/description in request language."""

    localized_fields = ['title', 'description']

    class Meta:
        model = Badge
        fields = [
            "id",
            "title",
            "description",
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


class BadgeListSerializer(LocalizedSerializerMixin, serializers.ModelSerializer):
    """Serializer for badge listing — returns title/description in request language."""

    localized_fields = ['title', 'description']

    class Meta:
        model = Badge
        fields = [
            "id",
            "title",
            "description",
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


class ChallengeSerializer(LocalizedSerializerMixin, serializers.ModelSerializer):
    """Serializer for Challenge model — title/description in request language."""

    localized_fields = ['title', 'description']

    class Meta:
        model = Challenge
        fields = [
            "id",
            "title",
            "description",
            "challenge_type",
            "target_count",
            "action_type",
            "xp_reward",
            "starts_at",
            "ends_at",
            "active",
            "created_at",
        ]


class ChallengeListSerializer(LocalizedSerializerMixin, serializers.ModelSerializer):
    """Serializer for challenge listing — title in request language."""

    localized_fields = ['title']

    class Meta:
        model = Challenge
        fields = [
            "id",
            "title",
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
        read_only_fields = ["progress", "status", "started_at", "completed_at"]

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


# ─── Global Challenges ───────────────────────────────────────────────────────

class GlobalChallengeListSerializer(LocalizedSerializerMixin, serializers.ModelSerializer):
    localized_fields = ['title', 'description']
    participants_count = serializers.ReadOnlyField()
    time_remaining = serializers.ReadOnlyField()
    is_active = serializers.ReadOnlyField()
    user_joined = serializers.SerializerMethodField()
    user_progress = serializers.SerializerMethodField()

    class Meta:
        model = GlobalChallenge
        fields = [
            "id", "title", "description",
            "icon", "cover_color", "action_type", "target_count",
            "starts_at", "ends_at", "status", "visibility",
            "xp_reward", "reward_title", "featured",
            "participants_count", "time_remaining", "is_active",
            "user_joined", "user_progress",
        ]

    def get_user_joined(self, obj):
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            return obj.participants.filter(user=request.user).exists()
        return False

    def get_user_progress(self, obj):
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            p = obj.participants.filter(user=request.user).first()
            if p:
                return {"progress": p.progress, "percentage": p.progress_percentage, "status": p.status}
        return None


class GlobalChallengeDetailSerializer(GlobalChallengeListSerializer):
    top_participants = serializers.SerializerMethodField()

    class Meta(GlobalChallengeListSerializer.Meta):
        fields = GlobalChallengeListSerializer.Meta.fields + [
            "custom_rule", "reward_description", "badge_reward",
            "min_level", "max_participants", "recurrence",
            "registration_opens_at", "registration_closes_at",
            "top_participants",
        ]

    def get_top_participants(self, obj):
        from .leaderboard_privacy import display_name, request_language

        request = self.context.get("request")
        lang = request_language(request) if request else "en"
        top = (
            obj.participants.filter(status__in=["active", "completed"])
            .exclude(user__profile__leaderboard_opt_out=True)
            .select_related("user")
            .order_by("-progress")[:10]
        )
        return [
            {
                "username": display_name(p.user, rank, lang),
                "progress": p.progress,
                "percentage": p.progress_percentage,
                "status": p.status,
            }
            for rank, p in enumerate(top, start=1)
        ]


class GlobalChallengeAdminSerializer(serializers.ModelSerializer):
    class Meta:
        model = GlobalChallenge
        fields = "__all__"
        read_only_fields = ["created_at", "updated_at", "created_by"]


class ChallengeParticipantSerializer(serializers.ModelSerializer):
    username = serializers.SerializerMethodField()
    progress_percentage = serializers.ReadOnlyField()

    class Meta:
        model = ChallengeParticipant
        fields = ["id", "username", "progress", "progress_percentage", "status", "joined_at", "completed_at"]

    def get_username(self, obj):
        # Display name only; never the email or any part of it.
        from .leaderboard_privacy import display_name, request_language

        request = self.context.get("request")
        lang = request_language(request) if request else "en"
        return display_name(obj.user, getattr(obj, "public_rank", 0), lang)