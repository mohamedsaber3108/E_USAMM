"""
Add official bundle fields: is_official, domain, learning_outcomes, estimated_hours.
Make user nullable for official bundles.
"""
from django.db import migrations, models
import django.db.models.deletion
from django.conf import settings


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("courses", "0007_add_course_bundle"),
    ]

    operations = [
        migrations.AlterField(
            model_name="coursebundle",
            name="user",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.CASCADE,
                related_name="course_bundles",
                to=settings.AUTH_USER_MODEL,
                verbose_name="User",
                help_text="NULL for official/curated bundles, set for personalized bundles",
            ),
        ),
        migrations.AddField(
            model_name="coursebundle",
            name="is_official",
            field=models.BooleanField(
                default=False,
                help_text="Official bundles curated by USAM (shown on /bundles page)",
            ),
        ),
        migrations.AddField(
            model_name="coursebundle",
            name="domain",
            field=models.CharField(
                blank=True,
                max_length=50,
                help_text="Learning domain: marketing, programming, ai, cybersecurity, business, uiux, data-analysis",
            ),
        ),
        migrations.AddField(
            model_name="coursebundle",
            name="domain_ar",
            field=models.CharField(
                blank=True,
                max_length=50,
                verbose_name="Domain (Arabic)",
            ),
        ),
        migrations.AddField(
            model_name="coursebundle",
            name="learning_outcomes",
            field=models.JSONField(
                blank=True,
                default=list,
                help_text="List of learning outcomes (EN)",
            ),
        ),
        migrations.AddField(
            model_name="coursebundle",
            name="learning_outcomes_ar",
            field=models.JSONField(
                blank=True,
                default=list,
                help_text="List of learning outcomes (AR)",
            ),
        ),
        migrations.AddField(
            model_name="coursebundle",
            name="estimated_hours",
            field=models.PositiveIntegerField(
                default=0,
                help_text="Estimated total hours to complete all courses",
            ),
        ),
    ]
