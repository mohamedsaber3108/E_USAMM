from rest_framework import serializers

from api.courses.serializers import get_lang
from .models import PracticeProblem, PracticeAttempt


class PracticeProblemListSerializer(serializers.ModelSerializer):
    """Lightweight list view. Title localized; no solution/guidance leaked."""

    title = serializers.SerializerMethodField()
    difficulty_display = serializers.CharField(source="get_difficulty_display", read_only=True)
    problem_type_display = serializers.CharField(source="get_problem_type_display", read_only=True)

    class Meta:
        model = PracticeProblem
        fields = [
            "id", "title", "problem_type", "problem_type_display",
            "difficulty", "difficulty_display", "language", "tags",
            "domain", "course", "xp_reward",
        ]

    def get_title(self, obj):
        if get_lang(self.context) == "ar" and obj.title_ar:
            return obj.title_ar
        return obj.title


class PracticeProblemDetailSerializer(serializers.ModelSerializer):
    """Detail view for solving. Localized prompt/title; solution stays hidden."""

    title = serializers.SerializerMethodField()
    prompt = serializers.SerializerMethodField()
    difficulty_display = serializers.CharField(source="get_difficulty_display", read_only=True)
    problem_type_display = serializers.CharField(source="get_problem_type_display", read_only=True)

    class Meta:
        model = PracticeProblem
        fields = [
            "id", "title", "prompt", "problem_type", "problem_type_display",
            "difficulty", "difficulty_display", "language", "starter_code",
            "expected_output", "tags", "domain", "course", "xp_reward",
        ]

    def get_title(self, obj):
        if get_lang(self.context) == "ar" and obj.title_ar:
            return obj.title_ar
        return obj.title

    def get_prompt(self, obj):
        if get_lang(self.context) == "ar" and obj.prompt_ar:
            return obj.prompt_ar
        return obj.prompt


class PracticeAttemptSerializer(serializers.ModelSerializer):
    class Meta:
        model = PracticeAttempt
        fields = [
            "id", "problem", "submission", "output", "score", "passed",
            "feedback", "evaluation", "xp_awarded", "created_at",
        ]
        read_only_fields = [
            "score", "passed", "feedback", "evaluation", "xp_awarded", "created_at",
        ]
