"""P03 slice 2: weekly leagues. Flag ON and OFF, opt-out, rollover idempotency."""

from datetime import timedelta
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APIClient, APITestCase

from api.gamification.leagues import roll_week, week_start_of
from api.gamification.models import LeagueResult, XPTransaction

User = get_user_model()
URL = "/api/v1/gamification/leagues/me/"


def make_user(n, xp=0, when=None, first_name=None):
    user = User.objects.create_user(
        email=f"lg{n}.private@example.test", password="pw-not-secret-1",
        first_name=first_name if first_name is not None else f"L{n}", last_name="Zed",
    )
    if xp:
        tx = XPTransaction.objects.create(user=user, amount=xp, source="t", source_type="t", source_id=1)
        if when:
            XPTransaction.objects.filter(pk=tx.pk).update(created_at=when)
    return user


def last_week():
    return week_start_of(timezone.now()) - timedelta(days=7)


def mid_last_week():
    return timezone.now() - timedelta(days=7) - timedelta(days=timezone.now().weekday()) + timedelta(days=2)


class LeagueViewTests(APITestCase):
    def get(self, user):
        client = APIClient()
        client.force_authenticate(user)
        return client.get(URL)

    @override_settings(LEAGUES_ENABLED=False)
    def test_flag_off_gives_404(self):
        self.assertEqual(self.get(make_user(1, 10)).status_code, 404)

    def test_default_in_code_is_off(self):
        self.assertEqual(self.get(make_user(1, 10)).status_code, 404)

    def test_anonymous_is_refused(self):
        with override_settings(LEAGUES_ENABLED=True):
            self.assertIn(APIClient().get(URL).status_code, (401, 403))

    @override_settings(LEAGUES_ENABLED=True)
    def test_flag_on_shows_standings_without_private_data(self):
        a = make_user(1, 50)
        make_user(2, 80)
        make_user(3, 20, first_name="x@evil.test")
        body = self.get(a).json()
        self.assertEqual(body["tier"], 1)
        self.assertEqual([r["xp"] for r in body["standings"]], [80, 50, 20])
        self.assertTrue(body["standings"][1]["is_self"])
        self.assertEqual(body["standings"][2]["display_name"], "Learner #3")
        text = str(body)
        self.assertNotIn("private", text)
        self.assertNotIn("@", text)
        for row in body["standings"]:
            self.assertEqual(set(row), {"rank", "display_name", "xp", "is_self"})

    @override_settings(LEAGUES_ENABLED=True)
    def test_opted_out_is_hidden_and_not_listed(self):
        a = make_user(1, 50)
        b = make_user(2, 80)
        b.profile.leaderboard_opt_out = True
        b.profile.save()
        self.assertEqual([r["xp"] for r in self.get(a).json()["standings"]], [50])
        body = self.get(b).json()
        self.assertTrue(body["hidden"])
        self.assertEqual(body["standings"], [])


class RollWeekTests(APITestCase):
    def test_rollover_promotes_top_and_demotes_bottom_then_is_idempotent(self):
        when = mid_last_week()
        users = [make_user(i, xp=100 - i, when=when) for i in range(10)]
        # Start everyone in tier 2 so both moves are possible.
        week = last_week()
        for u in users:
            LeagueResult.objects.create(
                user=u, week_start=week - timedelta(days=7), tier=1, xp=1, rank=1,
                cohort_size=1, outcome="promoted", new_tier=2,
            )
        self.assertEqual(roll_week(week), 10)
        by = {r.user_id: r for r in LeagueResult.objects.filter(week_start=week)}
        self.assertEqual(by[users[0].id].outcome, "promoted")
        self.assertEqual(by[users[0].id].new_tier, 3)
        self.assertEqual(by[users[1].id].outcome, "promoted")
        self.assertEqual(by[users[5].id].outcome, "stayed")
        self.assertEqual(by[users[9].id].outcome, "demoted")
        self.assertEqual(by[users[9].id].new_tier, 1)
        self.assertEqual(roll_week(week), 0)
        self.assertEqual(LeagueResult.objects.filter(week_start=week).count(), 10)

    def test_opted_out_learner_gets_no_result(self):
        when = mid_last_week()
        a = make_user(1, 10, when)
        b = make_user(2, 99, when)
        b.profile.leaderboard_opt_out = True
        b.profile.save()
        roll_week(last_week())
        self.assertTrue(LeagueResult.objects.filter(user=a).exists())
        self.assertFalse(LeagueResult.objects.filter(user=b).exists())

    def test_tier_one_never_demoted_and_top_tier_never_promoted(self):
        when = mid_last_week()
        for i in range(5):
            make_user(i, 100 - i, when)
        roll_week(last_week())
        self.assertEqual(LeagueResult.objects.filter(outcome="demoted").count(), 0)
        self.assertEqual(LeagueResult.objects.filter(outcome="promoted").count(), 1)


class RollCommandTests(APITestCase):
    def run_cmd(self, *args):
        out = StringIO()
        call_command("roll_leagues", *args, stdout=out)
        return out.getvalue()

    @override_settings(LEAGUES_ENABLED=False)
    def test_flag_off_does_nothing(self):
        make_user(1, 10, mid_last_week())
        self.assertIn("off", self.run_cmd())
        self.assertEqual(LeagueResult.objects.count(), 0)

    @override_settings(LEAGUES_ENABLED=True)
    def test_flag_on_writes_once(self):
        make_user(1, 10, mid_last_week())
        self.assertIn("1 results", self.run_cmd())
        self.assertIn("0 results", self.run_cmd())
        self.assertEqual(LeagueResult.objects.count(), 1)

    @override_settings(LEAGUES_ENABLED=True)
    def test_current_week_is_refused(self):
        from django.core.management.base import CommandError

        with self.assertRaises(CommandError):
            self.run_cmd("--week-start", week_start_of(timezone.now()).isoformat())
