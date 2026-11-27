from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('admin_ai', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='AIUsageDay',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('day', models.DateField()),
                ('user_id', models.PositiveBigIntegerField(default=0)),
                ('calls', models.PositiveIntegerField(default=0)),
            ],
            options={
                'constraints': [models.UniqueConstraint(fields=('day', 'user_id'), name='ai_usage_day_user_uniq')],
            },
        ),
    ]
