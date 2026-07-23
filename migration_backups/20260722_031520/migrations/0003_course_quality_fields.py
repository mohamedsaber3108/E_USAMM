# Generated migration for Course quality assurance fields

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('courses', '0002_certificatetemplate_certificate'),
    ]

    operations = [
        migrations.AddField(
            model_name='course',
            name='quality_score',
            field=models.PositiveIntegerField(
                default=0,
                help_text='Automated quality score (0-100) based on completeness audit',
                validators=[MinValueValidator(0), MaxValueValidator(100)],
                verbose_name='Quality Score'
            ),
        ),
        migrations.AddField(
            model_name='course',
            name='is_quality_reviewed',
            field=models.BooleanField(
                default=False,
                help_text='Has been manually reviewed by admin for quality',
                verbose_name='Quality Reviewed'
            ),
        ),
        migrations.AddField(
            model_name='course',
            name='quality_issues',
            field=models.JSONField(
                blank=True,
                default=list,
                help_text='List of identified quality issues from audit',
                verbose_name='Quality Issues'
            ),
        ),
    ]
