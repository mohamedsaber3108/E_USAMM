"""P09 T8: model_gaps in the admin health response. Informational, cached, no network when off."""

import os
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import Client, TestCase, override_settings
from rest_framework.test import APIRequestFactory, force_authenticate

from api.admin_ai.views_ops import MODEL_GAPS_CACHE_KEY, AdminSystemHealthView
from services.ai_service import ModelRouter

User = get_user_model()
CREDS = {"AWS_ACCESS_KEY_ID": "x", "AWS_SECRET_ACCESS_KEY": "y"}
VALIDATE = "services.ai_service.ModelRouter.validate_chains"


class ModelGapsHealth(TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.staff = User.objects.create_user(email="s@t.com", password="pw12345!", is_staff=True)
        env = mock.patch.dict(os.environ, CREDS)
        env.start()
        self.addCleanup(env.stop)
        avail = mock.patch.object(ModelRouter, "_available_model_ids", {"some.model"})
        avail.start()
        self.addCleanup(avail.stop)

    def _get(self):
        request = APIRequestFactory().get("/api/v1/admin/health/")
        force_authenticate(request, user=self.staff)
        return AdminSystemHealthView.as_view()(request)

    @override_settings(AI_VAULT_ENABLED=True)
    def test_field_present_with_gaps_and_status_unchanged(self):
        with mock.patch(VALIDATE, return_value={"chat": ["anthropic.old-model-v1:0"]}):
            response = self._get()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data["model_gaps"],
            {"status": "gaps", "gaps": {"chat": ["anthropic.old-model-v1:0"]}},
        )
        with override_settings(AI_VAULT_ENABLED=False):
            baseline = self._get().data["status"]
        self.assertEqual(response.data["status"], baseline)

    @override_settings(AI_VAULT_ENABLED=True)
    def test_no_gaps_is_ok(self):
        with mock.patch(VALIDATE, return_value={}):
            self.assertEqual(self._get().data["model_gaps"], {"status": "ok", "gaps": {}})

    @override_settings(AI_VAULT_ENABLED=True)
    def test_account_id_is_masked(self):
        arn = "arn:aws:bedrock:us-east-1:123456789012:inference-profile/m"
        with mock.patch(VALIDATE, return_value={"chat": [arn]}):
            gaps = self._get().data["model_gaps"]["gaps"]["chat"][0]
        self.assertNotIn("123456789012", gaps)
        self.assertIn("************", gaps)

    @override_settings(AI_VAULT_ENABLED=True)
    def test_second_call_uses_cache(self):
        with mock.patch(VALIDATE, return_value={}) as validate:
            self._get()
            self._get()
        self.assertEqual(validate.call_count, 1)
        self.assertIsNotNone(cache.get(MODEL_GAPS_CACHE_KEY))

    @override_settings(AI_VAULT_ENABLED=True)
    def test_validate_raising_is_not_checked_and_200(self):
        with mock.patch(VALIDATE, side_effect=RuntimeError("boom")):
            response = self._get()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["model_gaps"]["status"], "not_checked")

    @override_settings(AI_VAULT_ENABLED=True)
    def test_discovery_failure_is_not_checked_not_ok(self):
        with mock.patch.object(ModelRouter, "_available_model_ids", set()), \
                mock.patch(VALIDATE, return_value={}):
            self.assertEqual(self._get().data["model_gaps"]["status"], "not_checked")

    @override_settings(AI_VAULT_ENABLED=False)
    def test_vault_off_makes_no_call(self):
        with mock.patch(VALIDATE) as validate, mock.patch("boto3.client") as boto:
            response = self._get()
        validate.assert_not_called()
        boto.assert_not_called()
        self.assertEqual(response.data["model_gaps"]["status"], "not_checked")

    @override_settings(AI_VAULT_ENABLED=True)
    def test_no_credentials_makes_no_call(self):
        with mock.patch.dict(os.environ, {"AWS_ACCESS_KEY_ID": ""}), \
                mock.patch("boto3.Session.get_credentials", return_value=None), \
                mock.patch(VALIDATE) as validate, mock.patch("boto3.client") as boto:
            response = self._get()
        validate.assert_not_called()
        boto.assert_not_called()
        self.assertEqual(response.data["model_gaps"]["status"], "not_checked")

    def test_public_health_has_no_model_gaps(self):
        response = Client().get("/api/v1/health/")
        self.assertNotIn("model_gaps", response.json())
