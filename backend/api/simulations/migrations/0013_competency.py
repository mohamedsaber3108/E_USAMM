import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('simulations', '0012_tick_snapshot'),
    ]

    operations = [
        migrations.CreateModel(
            name='SimulationAssessment',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('competencies', models.JSONField(blank=True, default=dict)),
                ('ticks_observed', models.PositiveIntegerField(default=0)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('session', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='assessment', to='simulations.simulationsession')),
            ],
        ),
        migrations.CreateModel(
            name='CompetencyEvidence',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('competency', models.CharField(max_length=64)),
                ('rule', models.CharField(max_length=64)),
                ('tick', models.PositiveIntegerField()),
                ('positive', models.BooleanField()),
                ('weight', models.FloatField(default=1.0)),
                ('detail', models.CharField(blank=True, default='', max_length=300)),
                ('assessment', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='evidence', to='simulations.simulationassessment')),
            ],
            options={
                'ordering': ['assessment_id', 'tick', 'rule', 'id'],
            },
        ),
    ]
