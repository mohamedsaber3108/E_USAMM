import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


def _user_fk(**kw):
    return models.ForeignKey(
        blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='+',
        to=settings.AUTH_USER_MODEL, **kw,
    )


class Migration(migrations.Migration):
    """C6: review state for inbox drafts. Additive only: new columns with defaults or NULL."""

    dependencies = [
        ('notifications', '0011_timeline_entries'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name='inboxmessage', name='review_state',
            field=models.CharField(
                choices=[('new', 'New'), ('drafted', 'Drafted'), ('approved', 'Approved'),
                         ('rejected', 'Rejected'), ('sent', 'Sent')],
                db_default='new', default='new', max_length=10),
        ),
        migrations.AddField(model_name='inboxmessage', name='assigned_to', field=_user_fk()),
        migrations.AddField(model_name='inboxmessage', name='approved_by', field=_user_fk()),
        migrations.AddField(model_name='inboxmessage', name='approved_at',
                            field=models.DateTimeField(blank=True, null=True)),
        migrations.AddField(model_name='inboxmessage', name='rejected_by', field=_user_fk()),
        migrations.AddField(model_name='inboxmessage', name='rejected_at',
                            field=models.DateTimeField(blank=True, null=True)),
        migrations.AddField(
            model_name='inboxmessage', name='reject_reason',
            field=models.CharField(blank=True, db_default='', default='', max_length=300),
        ),
        migrations.AddField(model_name='inboxmessage', name='sla_due_at',
                            field=models.DateTimeField(blank=True, null=True)),
    ]
