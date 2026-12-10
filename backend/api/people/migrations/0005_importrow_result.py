from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('people', '0004_importbatch_target'),
    ]

    operations = [
        migrations.AddField(
            model_name='importrow',
            name='result',
            field=models.JSONField(blank=True, default=dict),
        ),
    ]
