from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('users', '0013_userprofile_age_confirmed_at'),
    ]

    operations = [
        migrations.AddField(
            model_name='staffmfastate',
            name='encrypted_totp_key',
            field=models.TextField(blank=True, default=''),
        ),
    ]
