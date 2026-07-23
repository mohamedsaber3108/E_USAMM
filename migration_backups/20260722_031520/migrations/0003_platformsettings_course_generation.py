"""
Migration for PlatformSettings: course generation, expansion, and email automation fields.
"""

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0002_add_gmail_account_model'),
    ]

    operations = [
        # Course Generation Settings
        migrations.AddField(
            model_name='platformsettings',
            name='course_generation_mode',
            field=models.CharField(
                choices=[
                    ('manual', 'Manual - Admin approves and triggers generation'),
                    ('automatic', 'Automatic - Auto-approve based on demand/priority'),
                ],
                default='manual',
                help_text='How course generation is triggered',
                max_length=20,
            ),
        ),
        migrations.AddField(
            model_name='platformsettings',
            name='auto_generate_threshold',
            field=models.PositiveIntegerField(
                default=3,
                help_text='Auto-approve when demand_count reaches this threshold',
            ),
        ),
        migrations.AddField(
            model_name='platformsettings',
            name='auto_publish',
            field=models.BooleanField(
                default=False,
                help_text='If True, publish courses automatically after generation',
            ),
        ),
        migrations.AddField(
            model_name='platformsettings',
            name='max_concurrent_generations',
            field=models.PositiveIntegerField(
                default=3,
                help_text='Maximum concurrent course generation tasks',
            ),
        ),
        # Course Expansion Settings
        migrations.AddField(
            model_name='platformsettings',
            name='auto_expansion_enabled',
            field=models.BooleanField(
                default=False,
                help_text='Enable automatic course expansion (daily new course generation)',
            ),
        ),
        migrations.AddField(
            model_name='platformsettings',
            name='weekly_course_target',
            field=models.PositiveIntegerField(
                default=50,
                help_text='Target number of new courses per week',
            ),
        ),
        migrations.AddField(
            model_name='platformsettings',
            name='expansion_industries',
            field=models.JSONField(
                default=list,
                blank=True,
                help_text='List of industries to rotate through for expansion',
            ),
        ),
        migrations.AddField(
            model_name='platformsettings',
            name='expansion_difficulties',
            field=models.JSONField(
                default=list,
                blank=True,
                help_text='Distribution e.g. [{"level":"beginner","pct":30}]',
            ),
        ),
        # Email Automation Settings
        migrations.AddField(
            model_name='platformsettings',
            name='email_automation_enabled',
            field=models.BooleanField(
                default=True,
                help_text='Master switch for all automated emails',
            ),
        ),
        migrations.AddField(
            model_name='platformsettings',
            name='digest_frequency',
            field=models.CharField(
                choices=[('daily', 'Daily'), ('weekly', 'Weekly'), ('biweekly', 'Biweekly')],
                default='weekly',
                help_text='How often to send digest emails',
                max_length=10,
            ),
        ),
        migrations.AddField(
            model_name='platformsettings',
            name='reengagement_days_threshold',
            field=models.PositiveIntegerField(
                default=7,
                help_text='Days of inactivity before sending re-engagement email',
            ),
        ),
        migrations.AddField(
            model_name='platformsettings',
            name='streak_warning_hours_before',
            field=models.PositiveIntegerField(
                default=6,
                help_text='Hours before streak breaks to send warning email',
            ),
        ),
    ]
