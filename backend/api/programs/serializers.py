"""Learner-facing program output. Public fields only (no completion rules
internals, no certificate template, no draft data)."""
from rest_framework import serializers

from .models import Program, ProgramEnrollment


def _lang(request):
    return (request.query_params.get("lang") or request.headers.get("Accept-Language") or "en")[:5]


class EnrollmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProgramEnrollment
        fields = ["status", "progress_percentage", "enrolled_at", "completed_at"]


class ProgramListSerializer(serializers.ModelSerializer):
    title = serializers.SerializerMethodField()
    description = serializers.SerializerMethodField()
    item_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Program
        fields = [
            "slug", "kind", "title", "title_en", "title_ar", "description", "outcomes",
            "level", "duration_hours", "access_mode", "item_count",
        ]

    def get_title(self, obj):
        return obj.title_for(_lang(self.context["request"]))

    def get_description(self, obj):
        if _lang(self.context["request"]).lower().startswith("ar") and obj.description_ar:
            return obj.description_ar
        return obj.description_en


class MyProgramSerializer(serializers.ModelSerializer):
    program = ProgramListSerializer(read_only=True)

    class Meta:
        model = ProgramEnrollment
        fields = ["program", "status", "progress_percentage", "enrolled_at", "completed_at"]


def item_payload(row):
    it = row["item"]
    if it.course_id:
        ref = {"type": "course", "slug": it.course.slug, "title": it.course.title}
    else:
        ref = {"type": "simulation", "slug": it.simulation_template.slug, "title": it.simulation_template.title}
    return {
        "order": it.order,
        "required": it.required,
        "status": row["status"],
        "locked": row["locked"],
        **ref,
    }
