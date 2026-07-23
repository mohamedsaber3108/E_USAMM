# Generated manually for badge rarity field

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('gamification', '0004_weeklygoal'),
    ]

    operations = [
        migrations.AddField(
            model_name='badge',
            name='rarity',
            field=models.CharField(
                choices=[
                    ('common', 'Common'),
                    ('rare', 'Rare'),
                    ('epic', 'Epic'),
                    ('legendary', 'Legendary')
                ],
                default='common',
                help_text='Badge rarity affects visual style and prestige',
                max_length=20
            ),
        ),
    ]
