from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    """E4: one new table, nothing else. Additive: no column is added to an existing table, so there is no
    NOT NULL column and no backfill. Rollback is migrating back to 0011, which drops only this table."""

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('gamification', '0011_achievementrule'),
    ]

    operations = [
        migrations.CreateModel(
            name='RoomPoint',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('session_id', models.PositiveIntegerField()),
                ('card_pk', models.PositiveIntegerField()),
                ('kind', models.CharField(choices=[('choice', 'choice'), ('text', 'text')], max_length=8)),
                ('points', models.PositiveIntegerField()),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='room_points', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'ordering': ['-id'],
                'indexes': [models.Index(fields=['user', 'created_at'], name='roompoint_user_ts_idx')],
                'constraints': [models.UniqueConstraint(fields=('user', 'session_id', 'card_pk', 'kind'), name='roompoint_unique_action')],
            },
        ),
    ]
