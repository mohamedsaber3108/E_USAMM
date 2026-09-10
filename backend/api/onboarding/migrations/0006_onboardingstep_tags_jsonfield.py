# Replaces the PostgreSQL-only ArrayField on OnboardingStep.tags with a
# standard JSONField that works on SQLite (dev) and PostgreSQL (production).
# The existing DB column is dropped and re-created as jsonb/text depending on
# the backend; no data migration is needed because tags were never populated
# in production (the previous migration was state-only).

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("onboarding", "0005_add_onboarding_progress"),
    ]

    operations = [
        migrations.AlterField(
            model_name="onboardingstep",
            name="tags",
            field=models.JSONField(
                blank=True,
                default=list,
                help_text="Tags for filtering steps",
            ),
        ),
    ]
