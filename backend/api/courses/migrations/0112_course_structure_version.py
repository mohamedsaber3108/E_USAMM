from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('courses', '0111_course_learning_mode'),
    ]

    operations = [
        migrations.AddField(
            model_name='course',
            name='structure_version',
            field=models.PositiveSmallIntegerField(default=1, verbose_name='Structure version'),
        ),
    ]
