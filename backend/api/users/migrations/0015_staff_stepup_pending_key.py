import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('users', '0014_staffmfastate_encrypted_totp_key'),
    ]

    operations = [
        migrations.AddField(
            model_name='staffmfastate',
            name='encrypted_pending_key',
            field=models.TextField(blank=True, default=''),
        ),
        migrations.CreateModel(
            name='StaffStepUp',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('session_key', models.CharField(blank=True, default='', max_length=64)),
                ('verified_at', models.DateTimeField()),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='mfa_step_ups', to=settings.AUTH_USER_MODEL)),
            ],
        ),
        migrations.AddConstraint(
            model_name='staffstepup',
            constraint=models.UniqueConstraint(fields=('user', 'session_key'), name='uniq_staff_stepup_user_session'),
        ),
    ]
