"""
Career Serializers - Career goals, roadmaps, and user progress
"""

from rest_framework import serializers
from .models import CareerGoal, Roadmap, RoadmapStage, RoadmapMilestone, UserCareerGoal


def get_lang(context):
    """Extract language from request: ?lang= param or Accept-Language header."""
    request = context.get("request")
    if not request:
        return "en"
    lang = request.query_params.get("lang") or ""
    if lang in ("ar", "en"):
        return lang
    accept = request.META.get("HTTP_ACCEPT_LANGUAGE", "")
    if accept.startswith("ar"):
        return "ar"
    return "en"


def localized(obj, field, context):
    """Return Arabic field value if lang=ar and field is populated, else English."""
    lang = get_lang(context)
    if lang == "ar":
        ar_value = getattr(obj, f"{field}_ar", None)
        if ar_value:
            return ar_value
    return getattr(obj, field)


class RoadmapMilestoneSerializer(serializers.ModelSerializer):
    """Serializer for roadmap milestones"""

    title = serializers.SerializerMethodField()
    description = serializers.SerializerMethodField()

    class Meta:
        model = RoadmapMilestone
        fields = [
            "id",
            "title",
            "description",
            "position",
            "course",
            "xp_reward",
        ]

    def get_title(self, obj):
        return localized(obj, "title", self.context)

    def get_description(self, obj):
        return localized(obj, "description", self.context)


class RoadmapStageSerializer(serializers.ModelSerializer):
    """Serializer for roadmap stages with milestones"""

    milestones = serializers.SerializerMethodField()
    title = serializers.SerializerMethodField()
    description = serializers.SerializerMethodField()

    class Meta:
        model = RoadmapStage
        fields = [
            "id",
            "title",
            "description",
            "position",
            "estimated_weeks",
            "milestones",
        ]

    def get_title(self, obj):
        return localized(obj, "title", self.context)

    def get_description(self, obj):
        return localized(obj, "description", self.context)

    def get_milestones(self, obj):
        return RoadmapMilestoneSerializer(obj.milestones.all(), many=True, context=self.context).data


class RoadmapSerializer(serializers.ModelSerializer):
    """Serializer for complete roadmap with stages"""

    stages = serializers.SerializerMethodField()
    title = serializers.SerializerMethodField()
    description = serializers.SerializerMethodField()

    class Meta:
        model = Roadmap
        fields = [
            "id",
            "title",
            "description",
            "total_estimated_hours",
            "stages",
        ]

    def get_title(self, obj):
        return localized(obj, "title", self.context)

    def get_description(self, obj):
        return localized(obj, "description", self.context)

    def get_stages(self, obj):
        return RoadmapStageSerializer(obj.stages.all(), many=True, context=self.context).data


class CareerGoalListSerializer(serializers.ModelSerializer):
    """Serializer for career goal listing"""

    title = serializers.SerializerMethodField()

    class Meta:
        model = CareerGoal
        fields = [
            "id",
            "title",
            "slug",
            "icon",
            "color_hex",
            "difficulty_level",
            "avg_timeline_months",
            "user_count",
        ]

    def get_title(self, obj):
        return localized(obj, "title", self.context)


class CareerGoalDetailSerializer(serializers.ModelSerializer):
    """Serializer for career goal detail with roadmap"""

    roadmap = serializers.SerializerMethodField()
    title = serializers.SerializerMethodField()
    description = serializers.SerializerMethodField()

    class Meta:
        model = CareerGoal
        fields = [
            "id",
            "title",
            "slug",
            "description",
            "icon",
            "color_hex",
            "difficulty_level",
            "avg_timeline_months",
            "user_count",
            "roadmap",
            "created_at",
        ]

    def get_title(self, obj):
        return localized(obj, "title", self.context)

    def get_description(self, obj):
        return localized(obj, "description", self.context)

    def get_roadmap(self, obj):
        if obj.roadmap:
            return RoadmapSerializer(obj.roadmap, context=self.context).data
        return None


class UserCareerGoalSerializer(serializers.ModelSerializer):
    """Serializer for user's career goal progress"""

    career_goal = serializers.SerializerMethodField()
    current_stage = serializers.SerializerMethodField()
    progress_percentage = serializers.FloatField(read_only=True)

    class Meta:
        model = UserCareerGoal
        fields = [
            "id",
            "career_goal",
            "current_stage",
            "progress_percentage",
            "is_active",
            "started_at",
            "completed_at",
        ]

    def get_career_goal(self, obj):
        return CareerGoalListSerializer(obj.career_goal, context=self.context).data

    def get_current_stage(self, obj):
        if obj.current_stage:
            return RoadmapStageSerializer(obj.current_stage, context=self.context).data
        return None


class UserCareerGoalCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating user career goal selection"""

    class Meta:
        model = UserCareerGoal
        fields = ["career_goal"]

    def create(self, validated_data):
        user = self.context['request'].user
        user_career_goal = UserCareerGoal.objects.create(user=user, **validated_data)

        # Emit career goal selected event
        try:
            from api.core.engines.event_bus import EventBus
            EventBus.emit('career.goal_selected', event_type='career.goal_selected', user=user, career_goal=user_career_goal.career_goal, user_career_goal=user_career_goal)
        except Exception:
            pass

        return user_career_goal
