import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('decks', '0002_deckcard_speaker_notes'),
    ]

    operations = [
        migrations.AddField(
            model_name='deck',
            name='ai_generated',
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name='deck',
            name='ai_report',
            field=models.JSONField(blank=True, default=dict),
        ),
        migrations.AddField(
            model_name='deck',
            name='approved_by',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='approved_decks', to=settings.AUTH_USER_MODEL),
        ),
        migrations.AddField(
            model_name='deck',
            name='approved_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]
