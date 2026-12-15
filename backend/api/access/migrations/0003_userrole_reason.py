from django.db import migrations, models


class Migration(migrations.Migration):
    """P06-S2-T02: additive. One new column with a default, no data change."""

    dependencies = [("access", "0002_seed_system_roles")]

    operations = [
        migrations.AddField(
            model_name="userrole",
            name="reason",
            field=models.CharField(blank=True, default="", max_length=300),
        ),
    ]
