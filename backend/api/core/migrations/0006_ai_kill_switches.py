from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0005_syntheticcheckrun'),
    ]

    operations = [
        migrations.AddField(
            model_name='platformsettings',
            name='ai_enabled',
            field=models.BooleanField(default=True, help_text='Global AI switch. Off: no AI model call is made'),
        ),
        migrations.AddField(
            model_name='platformsettings',
            name='ai_disabled_tasks',
            field=models.JSONField(blank=True, default=list, help_text='AI task keys switched off (TaskType values)'),
        ),
    ]
