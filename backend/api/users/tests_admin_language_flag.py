"""AR3 wiring: ADMIN_LANGUAGE_ENABLED decides whether staff see the admin language switch."""
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

USER_URL = "/api/v1/auth/user/"


def _get(user):
    c = APIClient()
    c.force_authenticate(user=user)
    return c.get(USER_URL).data


class AdminLanguageFlagTests(TestCase):
    def setUp(self):
        U = get_user_model()
        self.staff = U.objects.create_user(email="staff-al@example.test", password="x", is_staff=True)
        self.learner = U.objects.create_user(email="learner-al@example.test", password="x")

    @override_settings(ADMIN_LANGUAGE_ENABLED=True)
    def test_on_exposed_to_staff_only(self):
        self.assertIs(_get(self.staff)["admin_language_enabled"], True)
        self.assertIs(_get(self.learner)["admin_language_enabled"], False)

    @override_settings(ADMIN_LANGUAGE_ENABLED=False)
    def test_off_hidden(self):
        self.assertIs(_get(self.staff)["admin_language_enabled"], False)

    @override_settings(ADMIN_LANGUAGE_ENABLED="true")
    def test_only_exact_true_counts(self):
        self.assertIs(_get(self.staff)["admin_language_enabled"], False)
