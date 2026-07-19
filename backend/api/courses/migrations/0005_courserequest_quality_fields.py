# Generated migration for quality score and generation progress fields

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("courses", "0004_courserequest"),
    ]

    operations = [
        migrations.AddField(
            model_name="courserequest",
            name="quality_score",
            field=models.JSONField(
                blank=True,
                default=dict,
                help_text="Quality assessment score with breakdown",
                verbose_name="Quality Score",
            ),
        ),
        migrations.AddField(
            model_name="courserequest",
            name="generation_progress",
            field=models.PositiveIntegerField(
                default=0,
                help_text="Progress percentage (0-100)",
                verbose_name="Generation Progress",
            ),
        ),
        migrations.AddField(
            model_name="courserequest",
            name="generation_status",
            field=models.CharField(
                blank=True,
                help_text="Current generation step description",
                max_length=50,
                verbose_name="Generation Status",
            ),
        ),
    ]