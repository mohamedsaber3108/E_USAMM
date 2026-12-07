from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('gamification', '0009_xprule'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='LeagueResult',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('week_start', models.DateField(db_index=True, help_text='Monday of the week (UTC)')),
                ('tier', models.PositiveSmallIntegerField(help_text='Tier played in')),
                ('xp', models.PositiveIntegerField()),
                ('rank', models.PositiveIntegerField()),
                ('cohort_size', models.PositiveIntegerField()),
                ('outcome', models.CharField(choices=[('promoted', 'promoted'), ('stayed', 'stayed'), ('demoted', 'demoted')], max_length=10)),
                ('new_tier', models.PositiveSmallIntegerField(help_text='Tier for the next week')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='league_results', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'ordering': ['-week_start', 'tier', 'rank'],
                'constraints': [models.UniqueConstraint(fields=('user', 'week_start'), name='unique_league_result_per_week')],
            },
        ),
    ]
