import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('notifications', '0010_mail_pause_digest'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='TimelineEntry',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('kind', models.CharField(choices=[('mail_sent', 'Mail sent'), ('mail_held', 'Mail held by a pause'), ('inbox_message', 'Message received')], max_length=20)),
                ('source_type', models.CharField(choices=[('outbox', 'Outbox'), ('inbox', 'Inbox')], max_length=10)),
                ('source_id', models.PositiveBigIntegerField()),
                ('summary', models.CharField(blank=True, db_default='', default='', max_length=300)),
                ('category', models.CharField(blank=True, db_default='', default='', max_length=60)),
                ('occurred_at', models.DateTimeField()),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='timeline_entries', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'ordering': ['-occurred_at', '-id'],
                'indexes': [
                    models.Index(fields=['user', 'created_at'], name='timeline_user_created_idx'),
                    models.Index(fields=['user', '-occurred_at'], name='timeline_user_occurred_idx'),
                ],
                'constraints': [models.UniqueConstraint(fields=('kind', 'source_type', 'source_id'), name='uniq_timeline_source')],
            },
        ),
    ]
