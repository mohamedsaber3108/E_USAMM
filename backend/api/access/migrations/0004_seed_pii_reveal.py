from django.db import migrations

CODE = "users.pii.reveal"


def seed(apps, schema_editor):
    """Additive and idempotent: the new code goes to Super Admin only. No user, grant or other role changes."""
    Role = apps.get_model("access", "Role")
    RolePermission = apps.get_model("access", "RolePermission")
    role = Role.objects.filter(code="super_admin").first()
    if role is not None:
        RolePermission.objects.get_or_create(role=role, code=CODE)


class Migration(migrations.Migration):
    dependencies = [("access", "0003_userrole_reason")]

    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
