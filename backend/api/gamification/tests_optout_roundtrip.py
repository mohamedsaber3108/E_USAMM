"""P03 T18: the learner switch writes UserProfile.leaderboard_opt_out through PATCH /auth/user/."""

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import override_settings
from rest_framework.test import APIClient, APITestCase

User = get_user_model()
ME = "/api/v1/auth/user/"
NEARBY = "/api/v1/gamification/leaderboard/nearby/"


@override_settings(LEADERBOARD_NEARBY_ENABLED=True)
class OptOutRoundTripTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.me = User.objects.create_user(email="me.optout@example.test", password="pw-not-secret-1", first_name="Me")
        self.other = User.objects.create_user(email="other.optout@example.test", password="pw-not-secret-1", first_name="Ot")
        self.client = APIClient()
        self.client.force_authenticate(self.me)

    def test_patch_sets_and_clears_the_flag_and_get_returns_it(self):
        self.assertFalse(self.client.get(ME).json()["profile"]["leaderboard_opt_out"])
        r = self.client.patch(ME, {"profile": {"leaderboard_opt_out": True}}, format="json")
        self.assertEqual(r.status_code, 200)
        self.me.profile.refresh_from_db()
        self.assertTrue(self.me.profile.leaderboard_opt_out)
        self.assertTrue(self.client.get(ME).json()["profile"]["leaderboard_opt_out"])
        self.client.patch(ME, {"profile": {"leaderboard_opt_out": False}}, format="json")
        self.me.profile.refresh_from_db()
        self.assertFalse(self.me.profile.leaderboard_opt_out)

    def test_nearby_shows_hidden_after_the_toggle(self):
        self.assertNotIn("hidden", self.client.get(NEARBY).json())
        self.client.patch(ME, {"profile": {"leaderboard_opt_out": True}}, format="json")
        self.assertTrue(self.client.get(NEARBY).json()["hidden"])

    def test_only_the_owner_can_change_it(self):
        # The endpoint always acts on request.user: another learner's row is untouched.
        self.client.patch(ME, {"profile": {"leaderboard_opt_out": True}}, format="json")
        self.other.profile.refresh_from_db()
        self.assertFalse(self.other.profile.leaderboard_opt_out)
        self.assertEqual(APIClient().patch(ME, {"profile": {"leaderboard_opt_out": True}}, format="json").status_code, 401)

    def test_non_boolean_value_is_rejected(self):
        r = self.client.patch(ME, {"profile": {"leaderboard_opt_out": "maybe"}}, format="json")
        self.assertEqual(r.status_code, 400)
        self.me.profile.refresh_from_db()
        self.assertFalse(self.me.profile.leaderboard_opt_out)
