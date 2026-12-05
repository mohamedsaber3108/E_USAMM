"""P06 task 5: flag evaluator matrix and GET /api/v1/flags/."""

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from api.admin_ai.flags import evaluate_all, is_enabled
from api.admin_ai.models import FeatureFlag

User = get_user_model()
URL = "/api/v1/flags/"
PASSWORD = "Str0ng-Test-Pass!42"


class EvaluatorTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="u@t.com", password=PASSWORD)

    def _flag(self, **kw):
        return FeatureFlag.objects.create(key="courses", **kw)

    def test_no_row_uses_default_and_unknown_is_off(self):
        self.assertTrue(is_enabled("courses"))
        self.assertTrue(is_enabled("courses", self.user))
        self.assertFalse(is_enabled("nope", self.user))

    def test_old_style_row_unchanged(self):
        self._flag(enabled=False)
        self.assertFalse(is_enabled("courses"))
        FeatureFlag.objects.update(enabled=True)
        self.assertTrue(is_enabled("courses"))

    def test_kill_switch_wins(self):
        self._flag(enabled=True, kill_switch=True, rollout_pct=100)
        self.assertFalse(is_enabled("courses", self.user))

    def test_expired_is_off_future_is_on(self):
        flag = self._flag(expires_at=timezone.now() - timedelta(seconds=1))
        self.assertFalse(is_enabled("courses"))
        flag.expires_at = timezone.now() + timedelta(days=1)
        flag.save()
        self.assertTrue(is_enabled("courses"))

    @override_settings(ENVIRONMENT="staging")
    def test_environment_match_and_mismatch(self):
        flag = self._flag(environment="production")
        self.assertFalse(is_enabled("courses"))
        flag.environment = "staging"
        flag.save()
        self.assertTrue(is_enabled("courses"))
        flag.environment = ""
        flag.save()
        self.assertTrue(is_enabled("courses"))

    def test_rollout_edges_and_anonymous(self):
        flag = self._flag(rollout_pct=0)
        self.assertFalse(is_enabled("courses", self.user))
        flag.rollout_pct = 50
        flag.save()
        self.assertFalse(is_enabled("courses"))  # no user
        flag.rollout_pct = 100
        flag.save()
        self.assertTrue(is_enabled("courses"))

    def test_rollout_is_stable_and_roughly_even(self):
        self._flag(rollout_pct=50)
        first = is_enabled("courses", self.user)
        self.assertEqual(first, is_enabled("courses", self.user))
        users = [User.objects.create_user(email=f"x{i}@t.com", password=PASSWORD) for i in range(60)]
        on = sum(is_enabled("courses", u) for u in users)
        self.assertTrue(10 < on < 50, on)

    def test_rollout_monotonic(self):
        flag = self._flag(rollout_pct=30)
        users = [User.objects.create_user(email=f"y{i}@t.com", password=PASSWORD) for i in range(30)]
        low = {u.pk for u in users if is_enabled("courses", u)}
        flag.rollout_pct = 70
        flag.save()
        high = {u.pk for u in users if is_enabled("courses", u)}
        self.assertTrue(low <= high)

    def test_evaluate_all_matches_is_enabled(self):
        self._flag(rollout_pct=50)
        result = evaluate_all(self.user)
        for key, value in result.items():
            self.assertEqual(value, is_enabled(key, self.user))


class MyFlagsEndpointTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="u@t.com", password=PASSWORD)
        self.client = APIClient()

    def test_anonymous_refused(self):
        self.assertIn(self.client.get(URL).status_code, (401, 403))

    def test_user_gets_plain_bool_dict(self):
        FeatureFlag.objects.create(
            key="courses", enabled=False, reason="secret reason", client_visible=True
        )
        FeatureFlag.objects.create(key="bundles", enabled=True, client_visible=True)
        self.client.force_authenticate(self.user)
        resp = self.client.get(URL)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertFalse(data["courses"])
        self.assertTrue(data["bundles"])
        self.assertTrue(all(isinstance(v, bool) for v in data.values()))
        self.assertNotIn("secret reason", resp.content.decode())

    def test_non_visible_flag_is_absent(self):
        FeatureFlag.objects.create(key="practice", enabled=True)  # client_visible False
        FeatureFlag.objects.create(key="simulations", enabled=True, client_visible=True)
        self.client.force_authenticate(self.user)
        data = self.client.get(URL).json()
        self.assertNotIn("practice", data)
        self.assertNotIn("roadmaps", data)  # no row at all
        self.assertTrue(data["simulations"])

    def test_write_methods_refused(self):
        self.client.force_authenticate(self.user)
        self.assertEqual(self.client.post(URL, {}, format="json").status_code, 405)
