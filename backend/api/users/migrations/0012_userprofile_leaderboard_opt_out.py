from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('users', '0011_staff_mfa_lock'),
    ]

    operations = [
        migrations.AddField(
            model_name='userprofile',
            name='leaderboard_opt_out',
            field=models.BooleanField(default=False),
        ),
    ]
