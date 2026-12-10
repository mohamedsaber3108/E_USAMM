"""AI cost control: seed the editable feature groups from the TaskType values. No limit rows are seeded."""

from django.db import migrations

# (key, English name, Arabic name, patterns). Patterns match AIUsageLog.feature; a trailing * is a prefix.
GROUPS = [
    ("deck_builder", "Deck builder", "منشئ العروض", ["course_enhancement*"]),
    (
        "course_generation", "Course generation", "توليد المقررات",
        ["course_generation*", "template_generation*", "card_formatting*", "assessment_generation*",
         "diagnostic_questions*", "quiz_variants*", "sandbox_search*"],
    ),
    ("simulations", "Simulations", "المحاكاة", ["simulation_*"]),
    ("masar_chat", "Masar chat", "محادثة مسار", ["learning_coach*"]),
    ("tutor_hints", "Tutor hints", "تلميحات المدرس الذكي", ["tutor_response*"]),
    # Translation is checked before grading: both use EVALUATION, translation calls carry the tag.
    ("translation", "Translation", "الترجمة", ["evaluation:translation*"]),
    ("ai_grading", "AI grading", "التصحيح الذكي", ["evaluation*", "answer_correction*", "assessment_analysis*"]),
    ("copilot", "Admin copilot", "مساعد الإدارة", ["copilot*", "admin_copilot*"]),
]


def seed(apps, schema_editor):
    Group = apps.get_model("admin_ai", "AIFeatureGroup")
    for order, (key, en, ar, patterns) in enumerate(GROUPS):
        Group.objects.get_or_create(
            key=key, defaults={"name_en": en, "name_ar": ar, "patterns": patterns, "sort_order": order * 10}
        )


class Migration(migrations.Migration):
    dependencies = [("admin_ai", "0014_ai_cost_limits")]
    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
