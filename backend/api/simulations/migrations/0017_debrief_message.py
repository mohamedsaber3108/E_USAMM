"""P05 T13: grounded debrief chat messages. Additive: one new table."""
import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('simulations', '0016_session_branch'),
    ]

    operations = [
        migrations.CreateModel(
            name='DebriefMessage',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('role', models.CharField(choices=[('user', 'Learner'), ('assistant', 'Coach')], max_length=10)),
                ('text', models.TextField()),
                ('cited_ticks', models.JSONField(blank=True, default=list)),
                ('source', models.CharField(blank=True, default='', max_length=10)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('session', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE, related_name='debrief_messages',
                    to='simulations.simulationsession')),
            ],
            options={'ordering': ['session_id', 'id']},
        ),
    ]
