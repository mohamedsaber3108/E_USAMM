"""
Add learning_objectives and target_skills JSONFields to SimulationTemplate.
"""

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("simulations", "0008_cleanup_orphaned_records"),
    ]

    operations = [
        migrations.AddField(
            model_name="simulationtemplate",
            name="learning_objectives",
            field=models.JSONField(
                blank=True,
                default=list,
                help_text='["Objective 1", "Objective 2", ...] — What the learner will achieve',
            ),
        ),
        migrations.AddField(
            model_name="simulationtemplate",
            name="target_skills",
            field=models.JSONField(
                blank=True,
                default=list,
                help_text='["Skill 1", "Skill 2", ...] — Skills practiced in this simulation',
            ),
        ),
    ]
