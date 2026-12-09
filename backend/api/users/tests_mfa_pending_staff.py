"""mfa_pending_staff prints one MFA_PENDING line per unenrolled staff user, then a count."""

from io import StringIO
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase

User = get_user_model()


class MfaPendingStaffTests(TestCase):
    def run_cmd(self):
        out = StringIO()
        call_command("mfa_pending_staff", stdout=out)
        return out.getvalue().splitlines()

    def test_lists_only_unenrolled_staff_and_counts(self):
        User.objects.create_user(email="learner@example.com", password="x1y2z3-Pass!")
        User.objects.create_user(email="staff@example.com", password="x1y2z3-Pass!", is_staff=True)
        User.objects.create_superuser(email="root@example.com", password="x1y2z3-Pass!")
        done = User.objects.create_user(email="done@example.com", password="x1y2z3-Pass!", is_staff=True)
        with mock.patch(
            "api.users.staff_mfa.has_confirmed_device", side_effect=lambda u: u.pk == done.pk
        ):
            lines = self.run_cmd()
        self.assertEqual(
            lines,
            [
                "MFA_PENDING|staff@example.com|staff",
                "MFA_PENDING|root@example.com|superuser",
                "MFA_PENDING_COUNT|2",
            ],
        )

    def test_no_staff_prints_only_count(self):
        self.assertEqual(self.run_cmd(), ["MFA_PENDING_COUNT|0"])
