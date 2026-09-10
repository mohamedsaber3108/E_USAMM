"""
Add Arabic fields to Notification model:
  title_ar, body_ar, action_text_ar
"""
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("notifications", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="notification",
            name="title_ar",
            field=models.CharField(
                blank=True, max_length=200, verbose_name="Title (Arabic)"
            ),
        ),
        migrations.AddField(
            model_name="notification",
            name="body_ar",
            field=models.TextField(blank=True, verbose_name="Body (Arabic)"),
        ),
        migrations.AddField(
            model_name="notification",
            name="action_text_ar",
            field=models.CharField(
                blank=True, max_length=50, verbose_name="Action Text (Arabic)"
            ),
        ),
    ]
