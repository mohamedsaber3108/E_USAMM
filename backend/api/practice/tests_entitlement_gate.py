"""P13B-S2-T04: practice submit asks the entitlement seam (practice.items_per_day).
Flag off changes nothing; flag on gives 402 when not granted or the daily limit is used up."""

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from api.admin_ai.models import FeatureFlag
from api.billing.models import EntitlementOverride, FeatureDefinition, UsageCounter

from .models import PracticeAttempt, PracticeProblem

User = get_user_model()
PASSWORD = "Str0ng-Test-Pass!42"
KEY = "practice.items_per_day"


class PracticeSubmitEntitlementTests(TestCase):
    def setUp(self):
        self.problem = PracticeProblem.objects.create(
            title="P", prompt="2+2", problem_type="written", expected_output="4", xp_reward=5
        )
        self.learner = User.objects.create_user(email="l@t.com", password=PASSWORD)
        self.feature = FeatureDefinition.objects.create(
            key=KEY, name="Items", value_type="int", period="day", default_value=0
        )
        self.client = APIClient()
        self.client.force_authenticate(self.learner)

    def _submit(self):
        return self.client.post(f"/api/v1/practice/problems/{self.problem.id}/submit/", {"submission": "4"}, format="json")

    def _flag_on(self):
        FeatureFlag.objects.update_or_create(key="entitlements.enforce", defaults={"enabled": True})

    def test_flag_off_no_grant_still_200_and_nothing_counted(self):
        self.assertEqual(self._submit().status_code, 201)
        self.assertEqual(UsageCounter.objects.count(), 0)

    def test_flag_on_no_grant_gives_402_and_saves_no_attempt(self):
        self._flag_on()
        response = self._submit()
        self.assertEqual(response.status_code, 402)
        self.assertEqual(response.json()["code"], "feature_locked")
        self.assertEqual(response.json()["feature"], KEY)
        self.assertEqual(PracticeAttempt.objects.count(), 0)

    def test_flag_on_limit_of_two_a_day(self):
        EntitlementOverride.objects.create(user=self.learner, feature=self.feature, value=2)
        self._flag_on()
        self.assertEqual(self._submit().status_code, 201)
        self.assertEqual(self._submit().status_code, 201)
        response = self._submit()
        self.assertEqual(response.status_code, 402)
        self.assertEqual(response.json()["code"], "entitlement_exceeded")
        self.assertEqual(response.json()["limit"], 2)
        self.assertEqual(UsageCounter.objects.get().used, 2)
