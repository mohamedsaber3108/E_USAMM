"""AI cost control: add the Strategy Studio feature group (TaskType STRATEGY_STUDIO).

Additive data row only. Without it the studio calls fall in "other" and no group limit counts them.
Lives in this app so the admin_ai migration numbers stay free for other work.
"""

from django.db import migrations


def seed(apps, schema_editor):
    Group = apps.get_model("admin_ai", "AIFeatureGroup")
    Group.objects.get_or_create(
        key="strategy_studio",
        defaults={"name_en": "Strategy Studio feedback", "name_ar": "ملاحظات استوديو الاستراتيجية",
                  "patterns": ["strategy_studio*"], "sort_order": 90},
    )


class Migration(migrations.Migration):
    dependencies = [
        ("strategy_studio", "0001_initial"),
        ("admin_ai", "0016_seed_email_drafts_group"),
    ]
    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
