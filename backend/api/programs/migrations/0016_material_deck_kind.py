# P19-A2-T5: deck kind of program material. Additive: one nullable FK, a blank-able url, one more choice.
# NOTE for the Lead: depends on 0014_cohort_automations for now. PR 384 (0014) is merged. Another worker adds 0015: the Lead re-points the
# dependency (and the number if needed) when it lands.
import django.db.models.deletion
from django.db import migrations, models

import api.programs.sessions


class Migration(migrations.Migration):

    dependencies = [
        ('programs', '0014_cohort_automations'),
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
