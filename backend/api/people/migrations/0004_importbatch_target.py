from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('people', '0003_import_hardening'),
    ]

    operations = [
        migrations.AddField(
            model_name='importbatch',
            name='target',
            field=models.JSONField(blank=True, default=dict),
        ),
    ]
