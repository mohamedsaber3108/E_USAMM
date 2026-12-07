from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    # 0010 (leagueresult) is in PR 285. When it lands, change this to 0010.
    dependencies = [
        ('gamification', '0009_xprule'),
    ]

    operations = [
        migrations.AlterField(
            model_name='badge',
            name='criteria_type',
            field=models.CharField(choices=[('courses_completed', 'Courses Completed'), ('total_xp', 'Total XP'), ('streak_days', 'Streak Days'), ('cards_completed', 'Cards Completed'), ('level_reached', 'Level Reached'), ('simulations_completed', 'Simulations Completed'), ('simulation_grade_a', 'Simulation A Grades'), ('simulation_domains', 'Domains Practiced'), ('evidence_rule', 'Evidence rule')], max_length=30),
        ),
        migrations.CreateModel(
            name='AchievementRule',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('verb', models.CharField(max_length=20)),
                ('object_type', models.CharField(blank=True, help_text='Empty = any', max_length=40)),
                ('success_only', models.BooleanField(default=False, help_text='Count only events whose result.success is true')),
                ('min_count', models.PositiveIntegerField(default=1, help_text='Distinct objects needed')),
                ('active', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('badge', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='rules', to='gamification.badge')),
            ],
            options={
                'ordering': ['id'],
            },
        ),
    ]
