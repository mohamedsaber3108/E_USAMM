import django.db.models.deletion
import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('courses', '0123_card_experience'),
    ]

    operations = [
        migrations.CreateModel(
            name='CardBeatProgress',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('beat_index', models.PositiveIntegerField()),
                ('completed_at', models.DateTimeField(default=django.utils.timezone.now)),
                ('interactions', models.JSONField(blank=True, default=dict)),
                ('card', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='beat_progress', to='courses.card')),
                ('enrollment', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='beat_progress', to='courses.courseenrollment')),
            ],
            options={
                'indexes': [models.Index(fields=['card', 'beat_index'], name='courses_beat_card_idx')],
                'constraints': [models.UniqueConstraint(fields=('enrollment', 'card', 'beat_index'), name='uniq_beat_progress')],
            },
        ),
    ]
