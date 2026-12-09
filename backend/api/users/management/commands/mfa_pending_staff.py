"""Read-only: one line per active staff or superuser with no confirmed TOTP device.

Output is only "MFA_PENDING|<email>|<role>" lines and a final "MFA_PENDING_COUNT|<n>" line.
No keys, no secrets. It changes nothing.
"""
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db.models import Q

from api.users import staff_mfa


class Command(BaseCommand):
    help = "List staff who have not finished MFA enrolment (read-only)."

    def handle(self, *args, **opts):
        User = get_user_model()
        staff = User.objects.filter(is_active=True).filter(Q(is_staff=True) | Q(is_superuser=True))
        count = 0
        for user in staff.order_by("id"):
            if staff_mfa.has_confirmed_device(user):
                continue
            count += 1
            role = "superuser" if user.is_superuser else "staff"
            self.stdout.write(f"MFA_PENDING|{user.email or 'id=' + str(user.pk)}|{role}")
        self.stdout.write(f"MFA_PENDING_COUNT|{count}")
