"""
Career Serializers - Career goals, roadmaps, and user progress
"""

from rest_framework import serializers
from .models import CareerGoal, Roadmap, RoadmapStage, RoadmapMilestone, UserCareerGoal


class RoadmapMilestoneSerializer(serializers.ModelSerializer):
    """Serializer for roadmap milestones"""

    class Meta:
        model = RoadmapMilestone
        fields = [
            "id",
            "title",
            "title_ar",
            "description",
            "description_ar",
            "position",
            "course",
            "xp_reward",
        ]


class RoadmapStageSerializer(serializers.ModelSerializer):
    """Serializer for roadmap stages with milestones"""

    milestones = RoadmapMilestoneSerializer(many=True, read_only=True)

    class Meta:
        model = RoadmapStage
        fields = [
            "id",
            "title",
            "title_ar",
            "description",
            "description_ar",
            "position",
            "estimated_weeks",
            "milestones",
        ]


class RoadmapSerializer(serializers.ModelSerializer):
    """Serializer for complete roadmap with stages"""

    stages = RoadmapStageSerializer(many=True, read_only=True)

    class Meta:
        model = Roadmap
        fields = [
            "id",
            "title",
            "title_ar",
            "description",
            "description_ar",
            "total_estimated_hours",
            "stages",
        ]


class CareerGoalListSerializer(serializers.ModelSerializer):
    """Serializer for career goal listing"""

    class Meta:
        model = CareerGoal
        fields = [
            "id",
            "title",
            "title_ar",
            "slug",
            "icon",
            "color_hex",
            "difficulty_level",
            "avg_timeline_months",
            "user_count",
        ]


class CareerGoalDetailSerializer(serializers.ModelSerializer):
    """Serializer for career goal detail with roadmap"""

    roadmap = RoadmapSerializer(read_only=True)

    class Meta:
        model = CareerGoal
        fields = [
            "id",
            "title",
            "title_ar",
            "slug",
            "description",
            "description_ar",
            "icon",
            "color_hex",
            "difficulty_level",
            "avg_timeline_months",
            "user_count",
            "roadmap",
            "created_at",
        ]


class UserCareerGoalSerializer(serializers.ModelSerializer):
    """Serializer for user's career goal progress"""

    career_goal = CareerGoalListSerializer(read_only=True)
    current_stage = RoadmapStageSerializer(read_only=True)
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


class UserCareerGoalCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating user career goal selection"""

    class Meta:
        model = UserCareerGoal
        fields = ["career_goal"]
