from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('admin_ai', '0010_agentplan_agenttoolcall'),
    ]

    operations = [
        migrations.CreateModel(
            name='SearchQueryDay',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('day', models.DateField()),
                ('query', models.CharField(max_length=80)),
                ('count', models.PositiveIntegerField(default=0)),
            ],
            options={
                'ordering': ['-day', '-count'],
            },
        ),
        migrations.AddConstraint(
            model_name='searchqueryday',
            constraint=models.UniqueConstraint(fields=('day', 'query'), name='search_query_day_uniq'),
        ),
    ]
