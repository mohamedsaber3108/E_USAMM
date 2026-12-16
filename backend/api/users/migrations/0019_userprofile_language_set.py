from django.db import migrations, models


class Migration(migrations.Migration):
    """AR3: additive. One new boolean column with a default; reverse removes only that column."""

    dependencies = [
        ('users', '0018_staffsession'),
    ]

    operations = [
        migrations.AddField(
            model_name='userprofile',
            name='language_set',
            field=models.BooleanField(default=False, db_default=False),
        ),
    ]
