# Generated manually for UserProfile creation + Masar personalization fields

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('users', '0003_useraddress'),
    ]

    operations = [
        migrations.CreateModel(
            name='UserProfile',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('total_xp', models.PositiveIntegerField(default=0)),
                ('current_level', models.PositiveSmallIntegerField(default=1)),
                ('current_streak', models.PositiveSmallIntegerField(default=0)),
                ('longest_streak', models.PositiveSmallIntegerField(default=0)),
                ('last_activity_date', models.DateField(blank=True, null=True)),
                ('language', models.CharField(choices=[('en', 'English'), ('ar', 'Arabic')], default='en', max_length=2)),
                ('learning_pace', models.CharField(choices=[('relaxed', 'Relaxed (2-3 hours/week)'), ('moderate', 'Moderate (5-7 hours/week)'), ('intensive', 'Intensive (10+ hours/week)')], default='moderate', max_length=20)),
                ('timezone', models.CharField(default='UTC', max_length=50)),
                ('email_notifications', models.BooleanField(default=True)),
                ('push_notifications', models.BooleanField(default=False)),
                ('weekly_digest', models.BooleanField(default=True)),
                ('bio', models.TextField(blank=True)),
                ('bio_ar', models.TextField(blank=True)),
                ('avatar_url', models.URLField(blank=True)),
                ('linkedin_url', models.URLField(blank=True)),
                ('github_url', models.URLField(blank=True)),
                ('portfolio_url', models.URLField(blank=True)),
                ('is_first_login', models.BooleanField(default=True)),
                ('onboarding_completed', models.BooleanField(default=False)),
                ('onboarding_path_choice', models.CharField(blank=True, choices=[('self_directed', 'Self-Directed'), ('masar_guided', 'Masar-Guided')], max_length=20)),
                ('assessment_completed', models.BooleanField(default=False)),
                ('assessment_date', models.DateTimeField(blank=True, null=True)),
                ('skill_level', models.CharField(blank=True, choices=[('beginner', 'Beginner'), ('intermediate', 'Intermediate'), ('advanced', 'Advanced')], max_length=20)),
                # Masar Personalization fields
                ('learning_style', models.CharField(choices=[('visual', 'Visual'), ('auditory', 'Auditory'), ('reading', 'Reading/Writing'), ('kinesthetic', 'Kinesthetic/Hands-on'), ('mixed', 'Mixed')], default='mixed', help_text="User's preferred learning style", max_length=20)),
                ('motivation_type', models.CharField(choices=[('achievement', 'Achievement-driven'), ('curiosity', 'Curiosity-driven'), ('career', 'Career-focused'), ('social', 'Social learner'), ('practical', 'Practical/Project-based')], default='curiosity', help_text='Primary motivation for learning', max_length=20)),
                ('preferred_difficulty', models.CharField(choices=[('easy', 'Prefer easier content'), ('moderate', 'Balanced difficulty'), ('challenging', 'Prefer challenging content')], default='moderate', help_text='Preferred content difficulty level', max_length=20)),
                ('current_emotion', models.CharField(choices=[('motivated', 'Motivated'), ('neutral', 'Neutral'), ('struggling', 'Struggling'), ('accomplished', 'Accomplished'), ('frustrated', 'Frustrated')], default='neutral', help_text='Current emotional state (updated dynamically)', max_length=20)),
                ('struggle_topics', models.JSONField(blank=True, default=list, help_text='Topics the user is struggling with')),
                ('last_login_reminder', models.DateTimeField(blank=True, help_text='Last time we reminded user about inactivity', null=True)),
                ('user', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='profile', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'verbose_name': 'User Profile',
                'verbose_name_plural': 'User Profiles',
            },
        ),
    ]
