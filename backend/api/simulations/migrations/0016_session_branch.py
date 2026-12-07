"""P05 T10: rewind and branch. Additive: two nullable columns."""
import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('simulations', '0015_scenario_presentation'),
    ]

    operations = [
        migrations.AddField(
            model_name='simulationsession',
            name='parent_session',
            field=models.ForeignKey(
                blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                related_name='branches', to='simulations.simulationsession'),
        ),
        migrations.AddField(
            model_name='simulationsession',
            name='branch_point_tick',
            field=models.PositiveIntegerField(blank=True, null=True),
        ),
    ]
