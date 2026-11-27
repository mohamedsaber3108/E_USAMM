"""AI cost cap (T-05c): global and per-user daily caps on real model calls. No live AI call."""

from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIRequestFactory, force_authenticate

from api.admin_ai.models import AIUsageDay
from api.admin_ai.views_ops import AdminSystemHealthView
from services import ai_budget
from services.ai_service import BedrockClient

User = get_user_model()
PASSWORD = "Str0ng-Test-Pass!42"
REPLY = {"output": {"message": {"content": [{"text": "hi"}]}}}


class CapTests(TestCase):
    def setUp(self):
        self.fake = mock.Mock()
        self.fake.converse.return_value = REPLY
        patcher = mock.patch.object(BedrockClient, "client", new_callable=mock.PropertyMock, return_value=self.fake)
        patcher.start()
        self.addCleanup(patcher.stop)

    def _call(self):
        return BedrockClient().invoke_model("m", "prompt")

    def _env(self, daily="100", user="100"):
        return mock.patch.dict("os.environ", {"AI_DAILY_CALL_MAX": daily, "AI_USER_DAILY_CALL_MAX": user})

    def test_daily_cap_stops_real_calls(self):
        with self._env(daily="2"):
            results = [self._call() for _ in range(4)]
        self.assertEqual(results, ["hi", "hi", "", ""])
        self.assertEqual(self.fake.converse.call_count, 2)

    def test_cap_zero_blocks_all(self):
        with self._env(daily="0"):
            self.assertEqual(self._call(), "")
        self.fake.converse.assert_not_called()

    def test_user_cap_is_per_user_and_does_not_use_up_the_daily_count(self):
        with self._env(user="1"):
            with ai_budget.for_user(7):
                self.assertEqual(self._call(), "hi")
                self.assertEqual(self._call(), "")
            with ai_budget.for_user(8):
                self.assertEqual(self._call(), "hi")
            self.assertEqual(self._call(), "hi")  # no user set: only the daily cap applies
        self.assertEqual(AIUsageDay.objects.get(user_id=ai_budget.ALL_USERS).calls, 3)
        self.assertEqual(AIUsageDay.objects.get(user_id=7).calls, 1)
        self.assertEqual(self.fake.converse.call_count, 3)

    def test_user_context_is_reset_after_the_block(self):
        with self._env(user="1"):
            with ai_budget.for_user(7):
                self._call()
            self._call()
            self._call()
        self.assertEqual(self.fake.converse.call_count, 3)

    def test_unknown_count_fails_closed(self):
        with self._env(), mock.patch(
            "api.admin_ai.models.AIUsageDay.objects.get_or_create", side_effect=RuntimeError("db down")
        ):
            self.assertEqual(self._call(), "")
        self.fake.converse.assert_not_called()

    def test_bad_env_value_fails_closed(self):
        with self._env(daily="abc"):
            self.assertEqual(self._call(), "")
        self.fake.converse.assert_not_called()


class AdminUsageViewTests(TestCase):
    def setUp(self):
        self.staff = User.objects.create_user(email="s@t.com", password=PASSWORD, is_staff=True)
        self.learner = User.objects.create_user(email="l@t.com", password=PASSWORD)

    def _get(self, user):
        request = APIRequestFactory().get("/api/v1/admin/system-health/")
        force_authenticate(request, user=user)
        return AdminSystemHealthView.as_view()(request)

    def test_staff_sees_todays_count_and_caps(self):
        with mock.patch.dict("os.environ", {"AI_DAILY_CALL_MAX": "10", "AI_USER_DAILY_CALL_MAX": "3"}):
            self.assertEqual(self._get(self.staff).data["ai_usage"]["calls"], 0)
            with ai_budget.for_user(self.learner.id):
                ai_budget.reserve_call()
            usage = self._get(self.staff).data["ai_usage"]
        self.assertEqual(usage["calls"], 1)
        self.assertEqual(usage["daily_cap"], 10)
        self.assertEqual(usage["user_cap"], 3)
        self.assertEqual(usage["top_users"], [{"user_id": self.learner.id, "calls": 1}])

    def test_learner_is_refused(self):
        response = self._get(self.learner)
        self.assertEqual(response.status_code, 403)
        self.assertNotIn("ai_usage", response.data)
