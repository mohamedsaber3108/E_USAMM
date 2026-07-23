# Generated manually to make user field optional for official bundles

from django.db import migrations, models
import django.db.models.deletion
from django.conf import settings


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('courses', '0100_add_bundle_landing_fields'),
    ]

    operations = [
        migrations.AlterField(
            model_name='coursebundle',
            name='user',
            field=models.ForeignKey(
                blank=True,
                help_text='NULL for official/curated bundles, set for personalized bundles',
                null=True,
                on_delete=django.db.models.deletion.CASCADE,
                related_name='course_bundles',
                to=settings.AUTH_USER_MODEL,
                verbose_name='User'
            ),
        ),
    ]
