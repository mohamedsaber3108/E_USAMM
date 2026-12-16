import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    """J02 / P27-02: two new learner tables for the spaced review queue. Additive only."""

    dependencies = [
        ('courses', '0128_certificatetemplate_layout_kind'),
        ('learning', '0002_hintuse_conceptmasteryshadow'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='ReviewItem',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('source_type', models.CharField(default='card', max_length=20)),
                ('source_id', models.PositiveIntegerField()),
                ('state', models.PositiveSmallIntegerField(default=1)),
                ('step', models.PositiveSmallIntegerField(blank=True, null=True)),
                ('stability', models.FloatField(blank=True, null=True)),
                ('difficulty', models.FloatField(blank=True, null=True)),
                ('due_at', models.DateTimeField()),
                ('last_review_at', models.DateTimeField(blank=True, null=True)),
                ('reps', models.PositiveIntegerField(default=0)),
                ('lapses', models.PositiveIntegerField(default=0)),
                ('suspended', models.BooleanField(default=False)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('course', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='review_items', to='courses.course')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='review_items', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'indexes': [models.Index(fields=['user', 'due_at'], name='reviewitem_user_due')],
                'constraints': [models.UniqueConstraint(fields=('user', 'source_type', 'source_id'), name='uniq_reviewitem_user_source')],
            },
        ),
        migrations.CreateModel(
            name='ReviewLog',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('rating', models.PositiveSmallIntegerField()),
                ('state_before', models.PositiveSmallIntegerField()),
                ('due_before', models.DateTimeField()),
                ('due_after', models.DateTimeField()),
                ('stability_after', models.FloatField(blank=True, null=True)),
                ('difficulty_after', models.FloatField(blank=True, null=True)),
                ('reviewed_at', models.DateTimeField()),
                ('was_new', models.BooleanField(default=False)),
                ('state_after', models.PositiveSmallIntegerField(default=1)),
                ('reps_after', models.PositiveIntegerField(default=0)),
                ('idempotency_key', models.CharField(blank=True, default='', max_length=64)),
                ('item', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='logs', to='learning.reviewitem')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='review_logs', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'indexes': [models.Index(fields=['user', 'reviewed_at'], name='reviewlog_user_reviewed')],
                'constraints': [models.UniqueConstraint(condition=models.Q(('idempotency_key', ''), _negated=True), fields=('user', 'item', 'idempotency_key'), name='uniq_reviewlog_user_item_key')],
            },
        ),
    ]
