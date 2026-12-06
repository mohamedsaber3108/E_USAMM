from django.contrib import admin

try:
    from unfold.admin import ModelAdmin
except Exception:  # pragma: no cover - fallback if unfold unavailable
    from django.contrib.admin import ModelAdmin

from .models import ItemTemplate, PracticeProblem, PracticeAttempt


@admin.register(ItemTemplate)
class ItemTemplateAdmin(ModelAdmin):
    list_display = ["code", "family", "title", "status", "version", "domain", "course", "updated_at"]
    list_filter = ["status", "family", "domain"]
    search_fields = ["code", "title", "title_ar", "stem", "stem_ar"]
    # validation_report is written only by validate_practice_templates (P14 T7).
    readonly_fields = ["validation_report", "created_at", "updated_at"]
    raw_id_fields = ["course"]
    filter_horizontal = ["concepts"]


@admin.register(PracticeProblem)
class PracticeProblemAdmin(ModelAdmin):
    list_display = ["title", "problem_type", "difficulty", "language", "xp_reward", "is_active", "created_at"]
    list_filter = ["problem_type", "difficulty", "is_active", "language", "domain"]
    search_fields = ["title", "title_ar", "prompt", "prompt_ar", "tags"]
    readonly_fields = ["created_at", "updated_at"]
    filter_horizontal = ["prerequisites"]
    fieldsets = (
        (None, {"fields": ("title", "title_ar", "problem_type", "difficulty")}),
        ("Prompt", {"fields": ("prompt", "prompt_ar")}),
        ("Practice standard", {"fields": ("objective", "objective_ar", "skill", "prerequisites",
                                          "completion_criteria", "completion_criteria_ar", "pass_score")}),
        ("Coding support", {"fields": ("language", "starter_code", "expected_output")}),
        ("Evaluation", {"fields": ("evaluation_guidance", "solution", "xp_reward")}),
        ("Links & meta", {"fields": ("tags", "domain", "course", "source_card", "is_active", "created_by")}),
        ("Timestamps", {"fields": ("created_at", "updated_at"), "classes": ("collapse",)}),
    )


@admin.register(PracticeAttempt)
class PracticeAttemptAdmin(ModelAdmin):
    list_display = ["user", "problem", "score", "passed", "xp_awarded", "created_at"]
    list_filter = ["passed", "created_at"]
    search_fields = ["user__email", "problem__title"]
    readonly_fields = ["created_at", "updated_at"]
    raw_id_fields = ["user", "problem"]
