# P19-A7-T4..T7. Additive: 3 new fields with defaults, 3 new tables. Depends on 0016 for now.
# The Lead re-points it to 0017 (PR 393) after that merges.

import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('programs', '0016_material_deck_kind'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name='assignment',
            name='kind',
            field=models.CharField(choices=[('assignment', 'Assignment'), ('pre', 'Pre-assessment'), ('post', 'Post-assessment'), ('exam', 'Final exam')], db_index=True, default='assignment', max_length=10),
        ),
        migrations.AddField(
            model_name='assignment',
            name='pass_percent',
            field=models.PositiveSmallIntegerField(default=60),
        ),
        migrations.AddField(
            model_name='submission',
            name='ai_use_declaration',
            field=models.CharField(blank=True, default='', max_length=300),
        ),
        migrations.CreateModel(
            name='GradeDispute',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('reason', models.TextField()),
                ('status', models.CharField(choices=[('open', 'Open'), ('upheld', 'Grade upheld'), ('adjusted', 'Grade adjusted')], db_index=True, default='open', max_length=10)),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now)),
                ('resolved_at', models.DateTimeField(blank=True, null=True)),
                ('resolution_note', models.TextField(blank=True, default='')),
                ('old_points', models.DecimalField(blank=True, decimal_places=2, max_digits=7, null=True)),
                ('new_points', models.DecimalField(blank=True, decimal_places=2, max_digits=7, null=True)),
                ('resolved_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='+', to=settings.AUTH_USER_MODEL)),
                ('submission', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='dispute', to='programs.submission')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='+', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'ordering': ['created_at', 'id'],
            },
        ),
        migrations.CreateModel(
            name='GradeSuggestion',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('rubric_scores', models.JSONField(default=dict)),
                ('feedback', models.TextField(blank=True, default='')),
                ('evidence', models.JSONField(default=dict)),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now)),
                ('requested_by', models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='+', to=settings.AUTH_USER_MODEL)),
                ('submission', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='ai_suggestions', to='programs.submission')),
            ],
            options={
                'ordering': ['-created_at', '-id'],
            },
        ),
        migrations.CreateModel(
            name='IntegrityFlag',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('kind', models.CharField(default='similarity', max_length=16)),
                ('score', models.DecimalField(decimal_places=3, max_digits=4)),
                ('status', models.CharField(db_index=True, default='open', max_length=10)),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now)),
                ('other_submission', models.ForeignKey(null=True, on_delete=django.db.models.deletion.CASCADE, related_name='+', to='programs.submission')),
                ('reviewed_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='+', to=settings.AUTH_USER_MODEL)),
                ('submission', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='integrity_flags', to='programs.submission')),
            ],
            options={
                'ordering': ['-score', 'id'],
                'constraints': [models.UniqueConstraint(fields=('submission', 'other_submission', 'kind'), name='programs_integrity_pair_uniq')],
            },
        ),
    ]
