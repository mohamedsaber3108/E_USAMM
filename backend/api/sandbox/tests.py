from unittest import mock

from django.contrib.auth import get_user_model
from django.test import override_settings
from rest_framework.test import APITestCase

from api.sandbox.flags import staff_only_enabled

EXECUTE = "/api/v1/sandbox/execute/"
LANGUAGES = "/api/v1/sandbox/languages/"
RUN = "api.sandbox.views.subprocess.run"


def _fake_result():
    return mock.Mock(stdout="hi\n", stderr="", returncode=0)


class SandboxStaffOnlyTests(APITestCase):
    def setUp(self):
        User = get_user_model()
        self.learner = User.objects.create_user(
            email="learner@example.com", password="x-test-pass-1"
        )
        self.staff = User.objects.create_user(
            email="staff@example.com", password="x-test-pass-1", is_staff=True
        )
        self.payload = {"code": "print('hi')", "language": "python"}

    def test_anonymous_gets_401(self):
        with mock.patch(RUN) as run:
            resp = self.client.post(EXECUTE, self.payload, format="json")
        self.assertEqual(resp.status_code, 401)
        run.assert_not_called()

    def test_learner_gets_403_and_nothing_runs(self):
        self.client.force_authenticate(self.learner)
        with mock.patch(RUN) as run:
            resp = self.client.post(EXECUTE, self.payload, format="json")
            langs = self.client.get(LANGUAGES)
        self.assertEqual(resp.status_code, 403)
        self.assertEqual(langs.status_code, 403)
        self.assertIn("error", resp.json())
        run.assert_not_called()

    def test_staff_gets_200(self):
        self.client.force_authenticate(self.staff)
        with mock.patch(RUN, return_value=_fake_result()) as run:
            resp = self.client.post(EXECUTE, self.payload, format="json")
        self.assertEqual(resp.status_code, 200)
        run.assert_called_once()
        self.assertEqual(self.client.get(LANGUAGES).status_code, 200)

    @override_settings(SANDBOX_STAFF_ONLY=False)
    def test_learner_allowed_when_flag_off(self):
        self.client.force_authenticate(self.learner)
        with mock.patch(RUN, return_value=_fake_result()):
            resp = self.client.post(EXECUTE, self.payload, format="json")
        self.assertEqual(resp.status_code, 200)

    def test_superuser_without_staff_flag_gets_200(self):
        User = get_user_model()
        su = User.objects.create_user(
            email="su@example.com", password="x-test-pass-1",
            is_staff=False, is_superuser=True,
        )
        self.client.force_authenticate(su)
        with mock.patch(RUN, return_value=_fake_result()):
            resp = self.client.post(EXECUTE, self.payload, format="json")
        self.assertEqual(resp.status_code, 200)


class StaffOnlyParseTests(APITestCase):
    def test_on_values(self):
        for raw in (None, "", "ture", "True ", "on", "TRUE;", "true", "1"):
            self.assertTrue(staff_only_enabled(raw), repr(raw))

    def test_off_values(self):
        for raw in ("false", "0", "no", "off", " OFF "):
            self.assertFalse(staff_only_enabled(raw), repr(raw))
