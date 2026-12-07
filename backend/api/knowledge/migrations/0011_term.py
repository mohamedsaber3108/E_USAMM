# P17 T9: additive. Depends only on knowledge 0010; courses.Domain already exists via knowledge 0001.

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('knowledge', '0010_ingestion_run'),
    ]

    operations = [
        migrations.CreateModel(
            name='Term',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('en', models.CharField(max_length=200)),
                ('ar', models.CharField(max_length=200)),
                ('ar_variants', models.JSONField(blank=True, default=list, help_text='Other accepted Arabic forms, a list of text.')),
                ('definition_en', models.TextField(blank=True)),
                ('definition_ar', models.TextField(blank=True)),
                ('keep_english_in_parentheses', models.BooleanField(default=False, help_text='Arabic text shows the English term in parentheses after the Arabic term.')),
                ('notes', models.TextField(blank=True)),
                ('domain', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='terms', to='courses.domain')),
            ],
            options={
                'ordering': ['en'],
                'constraints': [models.UniqueConstraint(fields=('en', 'domain'), name='uniq_term_en_domain'), models.UniqueConstraint(condition=models.Q(('domain__isnull', True)), fields=('en',), name='uniq_term_en_global')],
            },
        ),
    ]
