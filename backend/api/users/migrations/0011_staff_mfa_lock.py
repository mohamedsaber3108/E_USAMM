from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('users', '0010_staff_mfa'),
    ]

    operations = [
        migrations.AddField(
            model_name='staffmfastate',
            name='failed_count',
            field=models.PositiveSmallIntegerField(default=0),
        ),
        migrations.AddField(
            model_name='staffmfastate',
            name='failed_window_start',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='staffmfastate',
            name='locked_until',
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]
