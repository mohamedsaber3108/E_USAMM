from django.db import migrations, models


class Migration(migrations.Migration):
    """P05 T17: nullable layout_kind, additive. Reverse drops only this column."""

    dependencies = [
        ('courses', '0127_p20_a6_item_visibility'),
    ]

    operations = [
        migrations.AddField(
            model_name='certificatetemplate',
            name='layout_kind',
            field=models.CharField(blank=True, choices=[('simulation', 'Simulation')], max_length=20, null=True),
        ),
    ]
