"""T-11b integrations: staff only, set / partial / not_set, and no secret value in any response."""

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from api.admin_ai.integrations import INTEGRATIONS

User = get_user_model()
URL = "/api/v1/admin/integrations/"
PASSWORD = "Str0ng-Test-Pass!42"
SECRET = "test-value-not-a-real-secret"

ALL_NAMES = [n for _key, _group, names in INTEGRATIONS for n in names]
ALL_EMPTY = {n: "" for n in ALL_NAMES}


def _by_key(data):
    return {row["key"]: row for row in data["integrations"]}


class IntegrationsTests(TestCase):
    def setUp(self):
        self.staff = User.objects.create_user(email="staff@t.com", password=PASSWORD, is_staff=True)
        self.learner = User.objects.create_user(email="l@t.com", password=PASSWORD)
        self.client = APIClient()

    def test_anonymous_and_learner_refused(self):
        self.assertIn(self.client.get(URL).status_code, (401, 403))
        self.client.force_authenticate(self.learner)
        self.assertEqual(self.client.get(URL).status_code, 403)

    def test_staff_cannot_write(self):
        self.client.force_authenticate(self.staff)
        for method in (self.client.post, self.client.put, self.client.patch, self.client.delete):
            self.assertEqual(method(URL, {}, format="json").status_code, 405)

    @override_settings(**ALL_EMPTY)
    def test_all_not_set(self):
        self.client.force_authenticate(self.staff)
        rows = _by_key(self.client.get(URL).json())
        self.assertEqual(len(rows), len(INTEGRATIONS))
        for row in rows.values():
            self.assertEqual(row["state"], "not_set")
            self.assertTrue(all(v["set"] is False for v in row["vars"]))

    @override_settings(**{**ALL_EMPTY, "STRIPE_SECRET_KEY": SECRET, "STRIPE_WEBHOOK_SECRET": SECRET})
    def test_set_state(self):
        self.client.force_authenticate(self.staff)
        self.assertEqual(_by_key(self.client.get(URL).json())["stripe"]["state"], "set")

    @override_settings(**{**ALL_EMPTY, "PAYMOB_API_KEY": SECRET, "PAYMOB_HMAC_SECRET": "   "})
    def test_partial_state_and_blank_counts_as_not_set(self):
        self.client.force_authenticate(self.staff)
        row = _by_key(self.client.get(URL).json())["paymob"]
        self.assertEqual(row["state"], "partial")
        flags = {v["name"]: v["set"] for v in row["vars"]}
        self.assertTrue(flags["PAYMOB_API_KEY"])
        self.assertFalse(flags["PAYMOB_HMAC_SECRET"])

    def test_no_secret_value_in_any_response(self):
        values = {n: f"{SECRET}-{i}" for i, n in enumerate(ALL_NAMES)}
        with override_settings(**values):
            self.client.force_authenticate(self.staff)
            r = self.client.get(URL)
        self.assertEqual(r.status_code, 200)
        body = r.content.decode()
        self.assertNotIn(SECRET, body)
        for row in r.json()["integrations"]:
            self.assertEqual(row["state"], "set")
            for v in row["vars"]:
                self.assertEqual(set(v.keys()), {"name", "set"})
