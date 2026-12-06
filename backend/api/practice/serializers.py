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
            "tags", "domain", "course", "xp_reward",
            "objective", "skill", "completion_criteria", "pass_score", "prerequisites",
        ]

    objective = serializers.SerializerMethodField()
    completion_criteria = serializers.SerializerMethodField()
    prerequisites = serializers.SerializerMethodField()

    def get_objective(self, obj):
        if get_lang(self.context) == "ar" and obj.objective_ar:
            return obj.objective_ar
        return obj.objective

    def get_completion_criteria(self, obj):
        if get_lang(self.context) == "ar" and obj.completion_criteria_ar:
            return obj.completion_criteria_ar
        return obj.completion_criteria

    def get_prerequisites(self, obj):
        """[{id, title, passed}] for active prerequisites; passed is for the signed-in learner."""
        request = self.context.get("request")
        user = getattr(request, "user", None)
        prereqs = [p for p in obj.prerequisites.filter(is_active=True).exclude(pk=obj.pk)]
        passed = set()
        if user is not None and user.is_authenticated and prereqs:
            passed = set(PracticeAttempt.objects.filter(
                user=user, problem__in=prereqs, passed=True).values_list("problem_id", flat=True))
        ar = get_lang(self.context) == "ar"
        return [{"id": p.id, "title": (p.title_ar if ar and p.title_ar else p.title), "passed": p.id in passed}
                for p in prereqs]

    def get_title(self, obj):
        if get_lang(self.context) == "ar" and obj.title_ar:
            return obj.title_ar
        return obj.title

    def get_prompt(self, obj):
        if get_lang(self.context) == "ar" and obj.prompt_ar:
            return obj.prompt_ar
        return obj.prompt


class PracticeProblemStaffDetailSerializer(PracticeProblemDetailSerializer):
    """Staff only: the learner detail plus the expected output."""

    class Meta(PracticeProblemDetailSerializer.Meta):
        fields = PracticeProblemDetailSerializer.Meta.fields + ["expected_output"]


class PracticeAttemptSerializer(serializers.ModelSerializer):
    # Every attempt is graded (or marked ungraded) by the server, never by the client.
    graded_by = serializers.SerializerMethodField()

    class Meta:
        model = PracticeAttempt
        fields = [
            "id", "problem", "submission", "output", "score", "passed",
            "feedback", "evaluation", "xp_awarded", "created_at", "graded_by",
        ]
        read_only_fields = [
            "output", "score", "passed", "feedback", "evaluation", "xp_awarded", "created_at",
        ]

    def get_graded_by(self, obj):
        return "server"
