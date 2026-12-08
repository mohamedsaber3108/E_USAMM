"""Read-only: how many active staff have a confirmed TOTP device.

The owner turns ADMIN_MFA_REQUIRED on only when this prints READY. It changes nothing.
"""
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db.models import Q

from api.users import staff_mfa


class Command(BaseCommand):
    help = "Print staff MFA enrolment counts (read-only)."

    def handle(self, *args, **opts):
        User = get_user_model()
        staff = User.objects.filter(is_active=True).filter(Q(is_staff=True) | Q(is_superuser=True))
        enrolled, missing = 0, []
        for user in staff.order_by("id"):
            if staff_mfa.has_confirmed_device(user):
                enrolled += 1
            else:
                missing.append(user.email or f"id={user.pk}")
        total = enrolled + len(missing)
        superusers = staff.filter(is_superuser=True).count()
        self.stdout.write(f"Active staff or superusers: {total} (superusers: {superusers})")
        self.stdout.write(f"Enrolled: {enrolled}")
        self.stdout.write(f"Not enrolled: {len(missing)}")
        for email in missing:
            self.stdout.write(f"  - {email}")
        self.stdout.write(f"ADMIN_MFA_REQUIRED is {'ON' if staff_mfa.mfa_required() else 'OFF'}")
        if total and not missing:
            self.stdout.write("READY: 100% enrolled.")
        else:
            self.stdout.write("NOT READY: " + ("no staff found." if not total else "enrol the people above first."))
