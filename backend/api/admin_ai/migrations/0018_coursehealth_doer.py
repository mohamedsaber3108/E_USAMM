from django.db import migrations, models


class Migration(migrations.Migration):
    """P27-05: doer-effect KPI columns on CourseHealthReport. Additive only (nullable or defaulted)."""

    dependencies = [
        ("admin_ai", "0017_ai_credential_primary"),
    ]

    operations = [
        migrations.AddField(
            model_name="coursehealthreport",
            name="doer_ratio",
            field=models.FloatField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="coursehealthreport",
            name="doer_low",
            field=models.BooleanField(default=False, db_default=False),
        ),
        migrations.AddField(
            model_name="coursehealthreport",
            name="doer_self_reported_n",
            field=models.PositiveIntegerField(default=0, db_default=0),
        ),
    ]
