from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("programs", "0010_program_version")]

    operations = [
        migrations.AddField(
            model_name="programsession",
            name="is_cancelled",
            field=models.BooleanField(default=False),
        ),
    ]
