# Replaces the PostgreSQL-only ArrayField on OnboardingStep.tags with a
# standard JSONField that works on SQLite (dev) and PostgreSQL (production).
#
# IMPORTANT (Postgres): the column currently exists as varchar(50)[] (created by
# migration 0003's RunPython). Postgres cannot cast varchar[] -> jsonb directly,
# so a plain AlterField('JSONField') fails with a cast error. We therefore
# drop-and-recreate the column as jsonb on Postgres via RunPython, and keep the
# Django *state* change separate (SeparateDatabaseAndState). On SQLite the
# column is dynamically typed, so a normal AlterField is safe.
#
# No data migration is needed: tags were never populated (0004 was state-only).

from django.db import migrations, models


def convert_tags_array_to_jsonb(apps, schema_editor):
    """Drop the varchar[] column and recreate it as jsonb (Postgres only)."""
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute(
            'ALTER TABLE onboarding_onboardingstep DROP COLUMN IF EXISTS "tags";'
        )
        schema_editor.execute(
            "ALTER TABLE onboarding_onboardingstep "
            "ADD COLUMN \"tags\" jsonb NOT NULL DEFAULT '[]'::jsonb;"
        )


def reverse_tags_jsonb_to_array(apps, schema_editor):
    """Reverse: recreate as varchar(50)[] (Postgres only)."""
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute(
            'ALTER TABLE onboarding_onboardingstep DROP COLUMN IF EXISTS "tags";'
        )
        schema_editor.execute(
            "ALTER TABLE onboarding_onboardingstep "
            "ADD COLUMN \"tags\" varchar(50)[] NOT NULL DEFAULT '{}';"
        )


class Migration(migrations.Migration):

    dependencies = [
        ("onboarding", "0005_add_onboarding_progress"),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            # DB side: Postgres gets a real drop+recreate as jsonb; SQLite is a no-op
            # (its columns are dynamically typed, and the AlterField below is
            # handled entirely in state — Django emits no ALTER for SQLite here).
            database_operations=[
                migrations.RunPython(
                    convert_tags_array_to_jsonb,
                    reverse_tags_jsonb_to_array,
                ),
            ],
            # State side: Django now knows the field is a JSONField.
            state_operations=[
                migrations.AlterField(
                    model_name="onboardingstep",
                    name="tags",
                    field=models.JSONField(
                        blank=True,
                        default=list,
                        help_text="Tags for filtering steps",
                    ),
                ),
            ],
        ),
    ]
