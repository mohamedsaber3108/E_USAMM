# P19-A5-T3. Additive: one new table. The Lead must change the dependency to the
# last programs migration on main (0013 from PR 382) after that PR merges.

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('programs', '0012_masar_settings'),
    ]

    operations = [
        migrations.CreateModel(
            name='CohortAutomation',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('key', models.CharField(max_length=40)),
                ('enabled', models.BooleanField(default=False)),
                ('send_mode', models.CharField(default='draft', max_length=14)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('cohort', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='automations', to='programs.cohort')),
            ],
            options={
                'ordering': ['cohort_id', 'key'],
                'constraints': [models.UniqueConstraint(fields=('cohort', 'key'), name='programs_cohortautomation_uniq')],
            },
        ),
    ]
