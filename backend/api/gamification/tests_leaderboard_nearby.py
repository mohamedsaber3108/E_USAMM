"""P03 T9: GET /gamification/leaderboard/nearby/ (5 above, 5 below the caller)."""

import json
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import override_settings
from rest_framework.test import APIClient, APITestCase

from api.gamification.models import XPTransaction

User = get_user_model()
URL = "/api/v1/gamification/leaderboard/nearby/"


def make_user(n, xp, first_name=None):
    user = User.objects.create_user(
        email=f"nb{n}.private@example.test",
        password="pw-not-secret-1",
        first_name=first_name if first_name is not None else f"U{n}",
        last_name="Zed",
    )
    if xp:
        XPTransaction.objects.create(user=user, amount=xp, source="test", source_type="t", source_id=1)
    return user


@override_settings(LEADERBOARD_NEARBY_ENABLED=True)
class NearbyLeaderboardTests(APITestCase):
    def test_flag_off_gives_404(self):
        user = make_user(1, 10)
        with override_settings(LEADERBOARD_NEARBY_ENABLED=False):
            self.assertEqual(self.get(user).status_code, 404)

    def test_invalid_period_gives_400(self):
        user = make_user(1, 10)
        self.assertEqual(self.get(user, period="<script>").status_code, 400)
        for ok in ("all_time", "daily", "weekly", "monthly"):
            self.assertEqual(self.get(user, period=ok).status_code, 200)

    def test_opted_out_caller_gets_hidden_true(self):
        user = make_user(1, 10)
        user.profile.leaderboard_opt_out = True
        user.profile.save()
        self.assertTrue(self.get(user).json()["hidden"])
        other = make_user(2, 5)
        self.assertNotIn("hidden", self.get(other).json())

    def test_throttle_scope_limits_calls(self):
        from api.gamification.leaderboard_view import NearbyLeaderboardView
        from api.core.throttles import LeaderboardNearbyThrottle

        self.assertEqual(NearbyLeaderboardView.throttle_classes, [LeaderboardNearbyThrottle])
        user = make_user(1, 10)
        with patch.object(LeaderboardNearbyThrottle, "get_rate", return_value="2/min"):
            codes = [self.get(user).status_code for _ in range(3)]
        self.assertEqual(codes, [200, 200, 429])

    def setUp(self):
        cache.clear()

    def get(self, user=None, **params):
        client = APIClient()
        if user:
            client.force_authenticate(user)
        return client.get(URL, params)

    def ladder(self, count):
        """Users with 1000, 990, ... XP; index 0 is rank 1."""
        return [make_user(i, 1000 - i * 10) for i in range(count)]

    def names(self, resp):
        return [r["user"]["display_name"] for r in resp.json()["leaderboard"]]

    def test_anonymous_gets_401(self):
        self.assertEqual(self.get().status_code, 401)

    def test_window_in_the_middle_is_5_above_5_below(self):
        users = self.ladder(20)
        resp = self.get(users[10])
        self.assertEqual(resp.status_code, 200)
        self.assertEqual([r["rank"] for r in resp.json()["leaderboard"]], list(range(6, 17)))
        selfs = [r for r in resp.json()["leaderboard"] if r["is_self"]]
        self.assertEqual([r["rank"] for r in selfs], [11])
        self.assertEqual(resp.json()["user_rank"]["rank"], 11)

    def test_window_at_rank_1(self):
        users = self.ladder(20)
        resp = self.get(users[0])
        self.assertEqual([r["rank"] for r in resp.json()["leaderboard"]], list(range(1, 7)))
        self.assertEqual(resp.json()["user_rank"]["rank"], 1)

    def test_window_at_last_rank(self):
        users = self.ladder(20)
        resp = self.get(users[19])
        self.assertEqual([r["rank"] for r in resp.json()["leaderboard"]], list(range(15, 21)))
        self.assertEqual(resp.json()["user_rank"]["rank"], 20)

    def test_fewer_than_5_neighbours(self):
        users = self.ladder(3)
        resp = self.get(users[1])
        self.assertEqual([r["rank"] for r in resp.json()["leaderboard"]], [1, 2, 3])

    def test_caller_without_xp_is_ranked_last(self):
        users = self.ladder(3)
        newcomer = make_user(99, 0)
        resp = self.get(newcomer)
        self.assertEqual([r["rank"] for r in resp.json()["leaderboard"]], [1, 2, 3, 4])
        self.assertEqual(resp.json()["user_rank"]["rank"], 4)

    def test_equal_xp_shares_a_rank_like_the_main_board(self):
        top = make_user(10, 900)
        users = [make_user(i, 500) for i in range(3)]
        last = make_user(20, 100)
        resp = self.get(users[1]).json()
        # order is stable (user id), rank is shared: 1 + learners with more XP
        self.assertEqual([r["user"]["display_name"] for r in resp["leaderboard"]], ["U10", "U0", "U1", "U2", "U20"])
        self.assertEqual([r["rank"] for r in resp["leaderboard"]], [1, 2, 2, 2, 5])
        self.assertEqual(resp["user_rank"]["rank"], 2)
        main = self.get_main(users[1])
        self.assertEqual(main["user_rank"]["rank"], resp["user_rank"]["rank"])

    def get_main(self, user):
        client = APIClient()
        client.force_authenticate(user)
        return client.get("/api/v1/gamification/leaderboard/").json()

    def test_opted_out_users_are_excluded(self):
        users = self.ladder(5)
        hidden = users[2]
        hidden.profile.leaderboard_opt_out = True
        hidden.profile.save()
        resp = self.get(users[0])
        self.assertNotIn("U2", self.names(resp))
        self.assertEqual(len(resp.json()["leaderboard"]), 4)

    def test_opted_out_caller_gets_empty_window_and_own_rank(self):
        users = self.ladder(5)
        users[2].profile.leaderboard_opt_out = True
        users[2].profile.save()
        resp = self.get(users[2])
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["leaderboard"], [])
        self.assertIsNotNone(resp.json()["user_rank"])

    def test_period_filters_old_xp(self):
        from datetime import timedelta
        from django.utils import timezone

        users = self.ladder(3)
        XPTransaction.objects.filter(user=users[0]).update(created_at=timezone.now() - timedelta(days=30))
        resp = self.get(users[1], period="weekly")
        self.assertEqual(resp.json()["period"], "weekly")
        self.assertEqual(resp.json()["user_rank"]["rank"], 1)

    def test_no_id_or_email_in_response(self):
        users = self.ladder(6)
        staff = make_user(50, 1005, first_name="")
        staff.is_staff = True
        staff.save()
        for viewer in (users[2], staff):
            resp = self.get(viewer)
            text = json.dumps(resp.json())
            for u in users + [staff]:
                local, domain = u.email.split("@")
                self.assertNotIn(local, text)
                self.assertNotIn(domain, text)
            for row in resp.json()["leaderboard"]:
                self.assertEqual(set(row["user"]), {"display_name", "username"})
                self.assertNotIn("id", row)
                self.assertNotIn("_uid", row)
