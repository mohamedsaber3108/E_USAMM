# P27-13a: additive. One new table, no change to existing tables.

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('knowledge', '0014_fetch_state_and_hidden_duplicates'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='LiaImportJob',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('rights_attested', models.BooleanField(default=False)),
                ('licence_text', models.TextField(help_text='Licence and source of the file. Required.')),
                ('file_name', models.CharField(blank=True, default='', max_length=200)),
                ('file_sha256', models.CharField(db_index=True, max_length=64)),
                ('source_text', models.TextField(blank=True, default='')),
                ('status', models.CharField(choices=[('queued', 'Queued'), ('running', 'Running'), ('done', 'Done'), ('failed', 'Failed')], default='queued', max_length=20)),
                ('warnings', models.JSONField(blank=True, default=list)),
                ('gate_result', models.JSONField(blank=True, default=dict)),
                ('error', models.CharField(blank=True, default='', max_length=100)),
                ('result_course_id', models.PositiveIntegerField(blank=True, null=True)),
                ('ai_calls', models.PositiveIntegerField(default=0)),
                ('ai_cost_usd', models.DecimalField(decimal_places=6, default=0, max_digits=12)),
                ('started_at', models.DateTimeField(blank=True, null=True)),
                ('finished_at', models.DateTimeField(blank=True, null=True)),
                ('attested_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='+', to=settings.AUTH_USER_MODEL)),
                ('user', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='+', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'ordering': ['-created_at', '-id'],
            },
        ),
    ]
