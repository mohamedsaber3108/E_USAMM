"""P13B-S2-T05: sandbox execute asks the entitlement seam (labs.code).
Flag off changes nothing; flag on gives 402 and runs nothing when not granted."""

from unittest import mock

from django.contrib.auth import get_user_model
from django.test import override_settings
from rest_framework.test import APITestCase

from api.admin_ai.models import FeatureFlag
from api.billing.models import EntitlementOverride, FeatureDefinition

EXECUTE = "/api/v1/sandbox/execute/"
RUN = "api.sandbox.views.subprocess.run"
KEY = "labs.code"


@override_settings(SANDBOX_STAFF_ONLY=False)
class SandboxEntitlementTests(APITestCase):
    def setUp(self):
        self.learner = get_user_model().objects.create_user(email="l@example.com", password="x-test-pass-1")
        self.feature = FeatureDefinition.objects.create(
            key=KEY, name="Code labs", value_type="bool", period="none", default_value=False
        )
        self.client.force_authenticate(self.learner)
        self.payload = {"code": "print('hi')", "language": "python"}

    def _run(self):
        with mock.patch(RUN, return_value=mock.Mock(stdout="hi\n", stderr="", returncode=0)) as run:
            resp = self.client.post(EXECUTE, self.payload, format="json")
        return resp, run

    def _flag_on(self):
        FeatureFlag.objects.update_or_create(key="entitlements.enforce", defaults={"enabled": True})

    def test_flag_off_no_grant_still_runs(self):
        resp, run = self._run()
        self.assertEqual(resp.status_code, 200)
        run.assert_called_once()

    def test_flag_on_no_grant_gives_402_and_nothing_runs(self):
        self._flag_on()
        resp, run = self._run()
        self.assertEqual(resp.status_code, 402)
        self.assertEqual(resp.json()["code"], "feature_locked")
        self.assertEqual(resp.json()["feature"], KEY)
        run.assert_not_called()

    def test_flag_on_with_grant_runs(self):
        EntitlementOverride.objects.create(user=self.learner, feature=self.feature, value=True)
        self._flag_on()
        resp, run = self._run()
        self.assertEqual(resp.status_code, 200)
        run.assert_called_once()
