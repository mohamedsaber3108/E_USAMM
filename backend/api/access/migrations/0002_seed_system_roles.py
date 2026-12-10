"""P06-S2-T01: seed the system roles and their catalogue codes (additive, idempotent).

Roles are created or refreshed and role permissions are added. No UserRole or Grant row is
written, so no existing user gains a right. The reverse does nothing (extend, never delete).
"""

from django.db import migrations


def seed(apps, schema_editor):
    from api.access.seed import STARTER_ROLES
    from api.core.permission_catalogue import CATALOGUE

    Role = apps.get_model("access", "Role")
    RolePermission = apps.get_model("access", "RolePermission")
    for code, (name, name_ar, codes) in STARTER_ROLES.items():
        role, _ = Role.objects.update_or_create(
            code=code, defaults={"name": name, "name_ar": name_ar, "is_system": True}
        )
        for perm in codes:
            if perm in CATALOGUE:
                RolePermission.objects.get_or_create(role=role, code=perm)


class Migration(migrations.Migration):
    dependencies = [("access", "0001_initial")]

    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
