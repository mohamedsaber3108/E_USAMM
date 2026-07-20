# Generated manually for Masar personalization fields

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('users', '0003_useraddress'),
    ]

    operations = [
        migrations.AddField(
            model_name='userprofile',
            name='learning_style',
            field=models.CharField(
                choices=[
                    ('visual', 'Visual'),
                    ('auditory', 'Auditory'),
                    ('reading', 'Reading/Writing'),
                    ('kinesthetic', 'Kinesthetic/Hands-on'),
                    ('mixed', 'Mixed')
                ],
                default='mixed',
                help_text="User's preferred learning style",
                max_length=20
            ),
        ),
        migrations.AddField(
            model_name='userprofile',
            name='motivation_type',
            field=models.CharField(
                choices=[
                    ('achievement', 'Achievement-driven'),
                    ('curiosity', 'Curiosity-driven'),
                    ('career', 'Career-focused'),
                    ('social', 'Social learner'),
                    ('practical', 'Practical/Project-based')
                ],
                default='curiosity',
                help_text='Primary motivation for learning',
                max_length=20
            ),
        ),
        migrations.AddField(
            model_name='userprofile',
            name='preferred_difficulty',
            field=models.CharField(
                choices=[
                    ('easy', 'Prefer easier content'),
                    ('moderate', 'Balanced difficulty'),
                    ('challenging', 'Prefer challenging content')
                ],
                default='moderate',
                help_text='Preferred content difficulty level',
                max_length=20
            ),
        ),
        migrations.AddField(
            model_name='userprofile',
            name='current_emotion',
            field=models.CharField(
                choices=[
                    ('motivated', 'Motivated'),
                    ('neutral', 'Neutral'),
                    ('struggling', 'Struggling'),
                    ('accomplished', 'Accomplished'),
                    ('frustrated', 'Frustrated')
                ],
                default='neutral',
                help_text='Current emotional state (updated dynamically)',
                max_length=20
            ),
        ),
        migrations.AddField(
            model_name='userprofile',
            name='struggle_topics',
            field=models.JSONField(
                blank=True,
                default=list,
                help_text='Topics the user is struggling with'
            ),
        ),
        migrations.AddField(
            model_name='userprofile',
            name='last_login_reminder',
            field=models.DateTimeField(
                blank=True,
                help_text='Last time we reminded user about inactivity',
                null=True
            ),
        ),
    ]
