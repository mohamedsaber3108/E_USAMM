import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    """P25-A2-T5: additive. One new table, no change to an existing one."""

    dependencies = [
        ('simulations', '0018_run_rank_daily'),
    ]

    operations = [
        migrations.CreateModel(
            name='SimulationRound',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('number', models.PositiveSmallIntegerField()),
                ('kind', models.CharField(choices=[('practice', 'Practice'), ('scored', 'Scored')], max_length=10)),
                ('status', models.CharField(choices=[('open', 'Open'), ('closed', 'Closed')], default='open', max_length=10)),
                ('seed', models.BigIntegerField()),
                ('actions', models.JSONField(blank=True, default=list)),
                ('report_card', models.JSONField(blank=True, default=dict)),
                ('score', models.FloatField(blank=True, null=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('closed_at', models.DateTimeField(blank=True, null=True)),
                ('session', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='rounds', to='simulations.simulationsession')),
            ],
            options={
                'ordering': ['session_id', 'number'],
            },
        ),
        migrations.AddConstraint(
            model_name='simulationround',
            constraint=models.UniqueConstraint(fields=('session', 'number'), name='sim_round_session_number_unique'),
        ),
    ]
