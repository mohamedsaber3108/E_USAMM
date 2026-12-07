# P10-S2-T01. Additive: one new column with a safe default, two new constraints.

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('programs', '0003_program_certificate'),
    ]

    operations = [
        migrations.AddField(
            model_name='programitem',
            name='is_capstone',
            field=models.BooleanField(default=False),
        ),
        migrations.AddConstraint(
            model_name='programitem',
            constraint=models.UniqueConstraint(condition=models.Q(('is_capstone', True)), fields=('program',), name='programs_item_one_capstone'),
        ),
        migrations.AddConstraint(
            model_name='programitem',
            constraint=models.CheckConstraint(check=models.Q(('is_capstone', False), models.Q(('item_type', 'simulation'), ('required', True)), _connector='OR'), name='programs_item_capstone_sim_required'),
        ),
    ]
