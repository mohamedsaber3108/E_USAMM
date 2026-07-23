from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('courses', '0101_make_bundle_user_optional'),
        ('careers', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='course',
            name='career_goals',
            field=models.ManyToManyField(
                blank=True,
                help_text='Career goals this course supports',
                related_name='courses',
                to='careers.careergoal',
            ),
        ),
    ]
