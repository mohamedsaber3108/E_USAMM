"""AI cost control: add the email/template drafts feature group (RQ-044, TaskType EMAIL_TEMPLATE_DRAFT).

Additive data row only. Without it the draft calls fall in "other" and no group limit counts them.
"""

from django.db import migrations

PATTERNS = ["email_template_draft*"]


def seed(apps, schema_editor):
    Group = apps.get_model("admin_ai", "AIFeatureGroup")
    Group.objects.get_or_create(
        key="email_drafts",
        defaults={"name_en": "Email template drafts", "name_ar": "مسودات قوالب البريد", "patterns": PATTERNS,
                  "sort_order": 80},
    )


class Migration(migrations.Migration):
    dependencies = [("admin_ai", "0015_seed_ai_feature_groups")]
    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
