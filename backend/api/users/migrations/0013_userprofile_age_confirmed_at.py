from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('users', '0012_userprofile_leaderboard_opt_out'),
    ]

    operations = [
        migrations.AddField(
            model_name='userprofile',
            name='age_confirmed_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]
