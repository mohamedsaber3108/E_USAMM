from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('courses', '0121_card_objectives_concept'),
    ]

    operations = [
        migrations.AddField(
            model_name='certificatetemplate',
            name='status',
            field=models.CharField(
                choices=[('draft', 'Draft'), ('approved', 'Approved'), ('retired', 'Retired')],
                default='approved',
                max_length=10,
            ),
        ),
        migrations.AddField(
            model_name='certificatetemplate',
            name='version',
            field=models.PositiveIntegerField(default=1),
        ),
        migrations.AddField(
            model_name='certificatetemplate',
            name='title_ar',
            field=models.CharField(blank=True, max_length=200),
        ),
        migrations.AddField(
            model_name='certificatetemplate',
            name='message_ar',
            field=models.TextField(blank=True),
        ),
    ]
