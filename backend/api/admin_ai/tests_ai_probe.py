"""AI health probe: daily cap, dry run, and the admin health fields. All AI calls are mocked."""

from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.management import call_command
from django.test import SimpleTestCase, TestCase, override_settings
from rest_framework.test import APIRequestFactory, force_authenticate

from api.admin_ai.views_ops import AdminSystemHealthView
from services import ai_probe

User = get_user_model()
KEY_ENV = {"AWS_ACCESS_KEY_ID": "test-not-a-real-id", "AWS_SECRET_ACCESS_KEY": "test-not-a-secret"}


class ProbeTests(TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)

    def _ai(self, reply="ok"):
        ai = mock.Mock()
        ai.generate_text.return_value = reply
        return ai

    @override_settings(AI_PROBE_DAILY_MAX=2)
    def test_cap_stops_real_calls(self):
        ai = self._ai()
        with mock.patch.dict("os.environ", KEY_ENV), mock.patch("services.ai_service.get_ai_service", return_value=ai):
            results = [ai_probe.run_probe()["status"] for _ in range(4)]
        self.assertEqual(results, ["pass", "pass", "capped", "capped"])
        self.assertEqual(ai.generate_text.call_count, 2)

    @override_settings(AI_PROBE_DAILY_MAX=0)
    def test_cap_zero_never_calls(self):
        ai = self._ai()
        with mock.patch.dict("os.environ", KEY_ENV), mock.patch("services.ai_service.get_ai_service", return_value=ai):
            self.assertEqual(ai_probe.run_probe()["status"], "capped")
        ai.generate_text.assert_not_called()

    @override_settings(AI_PROBE_DAILY_MAX=5)
    def test_no_key_is_a_dry_run(self):
        ai = self._ai()
        env = {k: v for k, v in __import__("os").environ.items()
               if k not in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY")}
        with mock.patch.dict("os.environ", env, clear=True), mock.patch(
            "services.ai_service.get_ai_service", return_value=ai
        ), mock.patch("boto3.Session", return_value=mock.Mock(get_credentials=lambda: None)):
            self.assertEqual(ai_probe.run_probe()["status"], "skipped")
        ai.generate_text.assert_not_called()

    def test_ai_configured_env_keys(self):
        with mock.patch.dict("os.environ", KEY_ENV), mock.patch("boto3.Session") as sess:
            self.assertTrue(ai_probe.ai_configured())
        sess.assert_not_called()

    def test_ai_configured_default_chain(self):
        with mock.patch.dict("os.environ", {"AWS_ACCESS_KEY_ID": "", "AWS_SECRET_ACCESS_KEY": ""}), mock.patch(
            "boto3.Session", return_value=mock.Mock(get_credentials=lambda: object())
        ):
            self.assertTrue(ai_probe.ai_configured())

    def test_ai_configured_neither(self):
        with mock.patch.dict("os.environ", {"AWS_ACCESS_KEY_ID": "", "AWS_SECRET_ACCESS_KEY": ""}), mock.patch(
            "boto3.Session", return_value=mock.Mock(get_credentials=lambda: None)
        ):
            self.assertFalse(ai_probe.ai_configured())

    @override_settings(AI_PROBE_DAILY_MAX=5)
    def test_empty_reply_and_exception_are_fail(self):
        with mock.patch.dict("os.environ", KEY_ENV):
            with mock.patch("services.ai_service.get_ai_service", return_value=self._ai("")):
                self.assertEqual(ai_probe.run_probe()["status"], "fail")
            ai = self._ai()
            ai.generate_text.side_effect = RuntimeError("boom")
            with mock.patch("services.ai_service.get_ai_service", return_value=ai):
                result = ai_probe.run_probe()
        self.assertEqual(result["status"], "fail")
        self.assertEqual(result["detail"], "RuntimeError")

    @override_settings(AI_PROBE_DAILY_MAX=5)
    def test_skipped_and_capped_runs_keep_last_real_result(self):
        with mock.patch.dict("os.environ", KEY_ENV), mock.patch(
            "services.ai_service.get_ai_service", return_value=self._ai()
        ):
            ai_probe.run_probe()
        real = ai_probe.get_last_probe()
        self.assertEqual(real["status"], "pass")
        with override_settings(AI_PROBE_DAILY_MAX=0), mock.patch.dict("os.environ", KEY_ENV):
            self.assertEqual(ai_probe.run_probe()["status"], "capped")
        env = {k: v for k, v in __import__("os").environ.items()
               if k not in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY")}
        with mock.patch.dict("os.environ", env, clear=True), mock.patch(
            "boto3.Session", return_value=mock.Mock(get_credentials=lambda: None)
        ):
            self.assertEqual(ai_probe.run_probe()["status"], "skipped")
        self.assertEqual(ai_probe.get_last_probe(), real)
        self.assertEqual(ai_probe.get_last_skip()["status"], "skipped")

    @override_settings(AI_PROBE_DAILY_MAX=2)
    def test_cap_survives_cache_flush(self):
        ai = self._ai()
        with mock.patch.dict("os.environ", KEY_ENV), mock.patch("services.ai_service.get_ai_service", return_value=ai):
            ai_probe.run_probe()
            ai_probe.run_probe()
            cache.clear()
            self.assertEqual(ai_probe.run_probe()["status"], "capped")
        self.assertEqual(ai.generate_text.call_count, 2)

    @override_settings(AI_PROBE_DAILY_MAX=5)
    def test_unknown_count_fails_closed(self):
        ai = self._ai()
        with mock.patch.dict("os.environ", KEY_ENV), mock.patch(
            "services.ai_service.get_ai_service", return_value=ai
        ), mock.patch("api.admin_ai.models.AIProbeDay.objects.get_or_create", side_effect=RuntimeError("db down")):
            self.assertEqual(ai_probe.run_probe()["status"], "capped")
        ai.generate_text.assert_not_called()

    @override_settings(AI_PROBE_DAILY_MAX=5)
    def test_call_matches_real_generate_text_signature(self):
        from services.ai_service import AIService

        with mock.patch.dict("os.environ", KEY_ENV), mock.patch.object(
            AIService, "generate_text", autospec=True, return_value="ok"
        ) as gen, mock.patch("services.ai_service.get_ai_service", return_value=AIService()):
            self.assertEqual(ai_probe.run_probe()["status"], "pass")
        gen.assert_called_once()

    @override_settings(AI_PROBE_DAILY_MAX=5)
    def test_management_command_records_result(self):
        with mock.patch.dict("os.environ", KEY_ENV), mock.patch(
            "services.ai_service.get_ai_service", return_value=self._ai()
        ):
            call_command("ai_probe", stdout=mock.Mock())
        self.assertEqual(ai_probe.get_last_probe()["status"], "pass")


class AdminHealthProbeFieldsTests(TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.staff = User.objects.create_user(email="s@t.com", password="pw12345!", is_staff=True)
        self.learner = User.objects.create_user(email="l@t.com", password="pw12345!")

    def _get(self, user):
        request = APIRequestFactory().get("/api/v1/admin/system-health/")
        force_authenticate(request, user=user)
        return AdminSystemHealthView.as_view()(request)

    def test_staff_sees_probe_fields(self):
        self.assertEqual(self._get(self.staff).data["ai_probe"], {"status": "never_run"})
        cache.set(ai_probe.LAST_KEY, {"status": "pass", "ok": True, "latency_ms": 321,
                                      "at": "2026-01-01T00:00:00+00:00", "detail": ""})
        probe = self._get(self.staff).data["ai_probe"]
        self.assertEqual(probe["status"], "pass")
        self.assertEqual(probe["latency_ms"], 321)
        self.assertEqual(probe["last_run_at"], "2026-01-01T00:00:00+00:00")

    def test_learner_is_refused(self):
        response = self._get(self.learner)
        self.assertEqual(response.status_code, 403)
        self.assertNotIn("ai_probe", response.data)
