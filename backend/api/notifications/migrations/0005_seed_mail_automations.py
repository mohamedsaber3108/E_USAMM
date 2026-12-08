from django.db import migrations


def seed(apps, schema_editor):
    from api.notifications import mail_templates

    mail_templates.seed(apps.get_model("notifications", "EmailTemplate"), apps.get_model("notifications", "EmailAutomation"))


class Migration(migrations.Migration):
    """Adds the 6 seed automations, every one OFF. Reverse keeps the rows (extend, never delete)."""

    dependencies = [("notifications", "0004_mail_templates_automations_suppression")]
    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
