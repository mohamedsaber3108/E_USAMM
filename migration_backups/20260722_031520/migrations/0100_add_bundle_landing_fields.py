# Generated manually for bundle landing page fields

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('courses', '0099_add_bundle_pricing'),
    ]

    operations = [
        migrations.AddField(
            model_name='coursebundle',
            name='is_official',
            field=models.BooleanField(default=False, help_text='Official bundle visible to everyone (not user-specific)'),
        ),
        migrations.AddField(
            model_name='coursebundle',
            name='show_on_landing',
            field=models.BooleanField(default=False, help_text='Display this bundle on the landing page'),
        ),
    ]
