import django.core.validators
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('practice', '0005_item_instance'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='PracticeAttemptV2',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('submission', models.JSONField(blank=True, default=dict)),
                ('results', models.JSONField(blank=True, default=dict)),
                ('score', models.PositiveSmallIntegerField(default=0, help_text='0-100')),
                ('correct', models.BooleanField(default=False)),
                ('hints_used', models.PositiveSmallIntegerField(default=0)),
                ('time_spent_ms', models.PositiveIntegerField(default=0)),
                ('confidence', models.PositiveSmallIntegerField(blank=True, null=True, validators=[django.core.validators.MinValueValidator(1), django.core.validators.MaxValueValidator(4)])),
                ('idempotency_key', models.CharField(max_length=80)),
                ('revealed_solution', models.BooleanField(default=False)),
                ('xp_awarded', models.PositiveIntegerField(default=0)),
                ('instance', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='attempts', to='practice.iteminstance')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='practice_attempts_v2', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'verbose_name': 'Practice Attempt (v2)',
                'verbose_name_plural': 'Practice Attempts (v2)',
                'ordering': ['-created_at'],
                'indexes': [models.Index(fields=['user', '-created_at'], name='practice_pa2_user_created')],
                'constraints': [models.UniqueConstraint(fields=('user', 'idempotency_key'), name='uniq_practice_attempt_v2_user_key')],
            },
        ),
    ]
