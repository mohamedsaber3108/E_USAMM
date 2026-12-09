# P19-A2-T5: deck kind of program material. Additive: one nullable FK, a blank-able url, one more choice.
# NOTE for the Lead: depends on 0013 only. Open PR 384 adds 0014 and another worker 0015. Fix the dependency
# (and the number if needed) when those land.
import django.db.models.deletion
from django.db import migrations, models

import api.programs.sessions


class Migration(migrations.Migration):

    dependencies = [
        ('programs', '0013_learner_state_tracking'),
        ('decks', '0003_deck_ai_builder'),
    ]

    operations = [
        migrations.AddField(
            model_name='programmaterial',
            name='deck',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='program_materials', to='decks.deck'),
        ),
        migrations.AlterField(
            model_name='programmaterial',
            name='kind',
            field=models.CharField(choices=[('slides', 'Slides'), ('reading', 'Reading'), ('video', 'Video'), ('link', 'Link'), ('file', 'File'), ('deck', 'Deck')], default='link', max_length=12),
        ),
        migrations.AlterField(
            model_name='programmaterial',
            name='url',
            field=models.URLField(blank=True, default='', max_length=500, validators=[api.programs.sessions.validate_http_url]),
        ),
    ]
