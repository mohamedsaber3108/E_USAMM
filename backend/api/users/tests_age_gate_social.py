"""18+ gate on social login (Google): new accounts need age_confirmed=true."""
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import override_settings
from rest_framework.test import APITestCase

User = get_user_model()
URL = "/api/v1/auth/social/google/"
IDINFO = {"email": "kid@example.com", "given_name": "Kid", "family_name": "Test"}


@override_settings(GOOGLE_OAUTH_CLIENT_ID="test-client")
@mock.patch("api.users.social_views.id_token.verify_oauth2_token", return_value=IDINFO)
class SocialAgeGateTests(APITestCase):
    def test_new_user_without_flag_is_blocked(self, _v):
        r = self.client.post(URL, {"credential": "x"}, format="json")
        self.assertEqual(r.status_code, 400, r.content)
        self.assertEqual(r.json()["code"], "age_confirmation_required")
        self.assertFalse(User.objects.filter(email="kid@example.com").exists())

    def test_new_user_with_false_is_blocked(self, _v):
        r = self.client.post(URL, {"credential": "x", "age_confirmed": False}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertFalse(User.objects.filter(email="kid@example.com").exists())

    def test_new_user_with_true_is_created_and_stamped(self, _v):
        r = self.client.post(URL, {"credential": "x", "age_confirmed": True}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        u = User.objects.get(email="kid@example.com")
        self.assertIsNotNone(u.profile.age_confirmed_at)

    def test_existing_user_logs_in_without_flag(self, _v):
        User.objects.create_user(email="kid@example.com", password=None, first_name="K", last_name="T")
        r = self.client.post(URL, {"credential": "x"}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertIsNone(User.objects.get(email="kid@example.com").profile.age_confirmed_at)
