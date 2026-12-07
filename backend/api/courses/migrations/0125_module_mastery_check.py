import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('courses', '0124_card_beat_progress'),
        ('knowledge', '0006_knowledgesource_license'),
    ]

    operations = [
        migrations.CreateModel(
            name='ModuleMasteryCheck',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('item_ids', models.JSONField(default=list)),
                ('status', models.CharField(choices=[('open', 'Open'), ('passed', 'Passed'), ('failed', 'Failed')], default='open', max_length=8)),
                ('score', models.FloatField(blank=True, null=True)),
                ('threshold', models.FloatField(default=0.8)),
                ('remediation', models.JSONField(blank=True, default=dict)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('submitted_at', models.DateTimeField(blank=True, null=True)),
                ('enrollment', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='mastery_checks', to='courses.courseenrollment')),
                ('module', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='mastery_checks', to='courses.coursemodule')),
                ('weakest_concept', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='+', to='knowledge.concept')),
            ],
            options={
                'ordering': ['id'],
                'indexes': [models.Index(fields=['enrollment', 'module'], name='courses_mmc_enr_mod_idx')],
            },
        ),
    ]
