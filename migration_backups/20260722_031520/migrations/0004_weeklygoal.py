# Generated migration for WeeklyGoal model

from django.db import migrations, models
import django.db.models.deletion
from django.conf import settings


class Migration(migrations.Migration):

    dependencies = [
        ('gamification', '0003_dailystreak'),
    ]

    operations = [
        migrations.CreateModel(
            name='WeeklyGoal',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('week_start', models.DateField(help_text='Start of the week (Monday)')),
                ('goal_cards', models.PositiveIntegerField(default=7, help_text='Target number of cards to complete this week')),
                ('completed_cards', models.PositiveIntegerField(default=0)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('user', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='weekly_goals',
                    to=settings.AUTH_USER_MODEL
                )),
            ],
            options={
                'verbose_name': 'Weekly Goal',
                'verbose_name_plural': 'Weekly Goals',
                'ordering': ['-week_start'],
            },
        ),
        migrations.AlterUniqueTogether(
            name='weeklygoal',
            unique_together={('user', 'week_start')},
        ),
    ]