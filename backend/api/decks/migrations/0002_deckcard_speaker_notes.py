from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('decks', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='deckcard',
            name='speaker_notes',
            field=models.TextField(blank=True, default=''),
        ),
        migrations.AddField(
            model_name='deckcard',
            name='speaker_notes_ar',
            field=models.TextField(blank=True, default=''),
        ),
    ]
