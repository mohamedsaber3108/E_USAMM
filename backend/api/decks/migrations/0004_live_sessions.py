import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    """RQ-065 (P21-A5-T3). Additive: three new tables, nothing existing is changed."""

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('decks', '0003_deck_ai_builder'),
    ]

    operations = [
        migrations.CreateModel(
            name='LiveSession',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('code', models.CharField(max_length=12, unique=True)),
                ('code_rotated_at', models.DateTimeField(blank=True, null=True)),
                ('status', models.CharField(choices=[('open', 'Open'), ('paused', 'Paused'), ('ended', 'Ended')], db_index=True, default='open', max_length=8)),
                ('current_index', models.PositiveIntegerField(default=0)),
                ('version', models.PositiveIntegerField(default=1)),
                ('ended_at', models.DateTimeField(blank=True, null=True)),
                ('deck', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='live_sessions', to='decks.deck')),
                ('presenter', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='presented_live_sessions', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'ordering': ['-created_at', '-id'],
            },
        ),
        migrations.CreateModel(
            name='LiveParticipant',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('number', models.PositiveIntegerField()),
                ('joined_at', models.DateTimeField(auto_now_add=True)),
                ('last_seen', models.DateTimeField(blank=True, null=True)),
                ('session', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='participants', to='decks.livesession')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='live_participations', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'ordering': ['session_id', 'number'],
            },
        ),
        migrations.CreateModel(
            name='LiveResponse',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('card_pk', models.PositiveIntegerField()),
                ('kind', models.CharField(choices=[('choice', 'Choice'), ('text', 'Open text')], max_length=8)),
                ('choice', models.PositiveSmallIntegerField(blank=True, null=True)),
                ('text', models.CharField(blank=True, default='', max_length=280)),
                ('status', models.CharField(choices=[('pending', 'Pending'), ('approved', 'Approved'), ('hidden', 'Hidden')], default='approved', max_length=8)),
                ('moderated_at', models.DateTimeField(blank=True, null=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('moderated_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='+', to=settings.AUTH_USER_MODEL)),
                ('participant', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='responses', to='decks.liveparticipant')),
                ('session', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='responses', to='decks.livesession')),
            ],
            options={
                'ordering': ['id'],
            },
        ),
        migrations.AddConstraint(
            model_name='liveparticipant',
            constraint=models.UniqueConstraint(fields=('session', 'user'), name='decks_liveparticipant_unique_user'),
        ),
        migrations.AddConstraint(
            model_name='liveparticipant',
            constraint=models.UniqueConstraint(fields=('session', 'number'), name='decks_liveparticipant_unique_number'),
        ),
        migrations.AddIndex(
            model_name='liveresponse',
            index=models.Index(fields=['session', 'card_pk', 'kind', 'status'], name='decks_liveresp_lookup'),
        ),
        migrations.AddConstraint(
            model_name='liveresponse',
            constraint=models.UniqueConstraint(condition=models.Q(('kind', 'choice')), fields=('participant', 'card_pk'), name='decks_liveresponse_one_choice'),
        ),
    ]
