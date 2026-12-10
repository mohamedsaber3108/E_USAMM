"""P20-A1: heartbeat, presence TTL, daily row, online-now, summary command."""

from datetime import datetime, timedelta, timezone as dt_tz
from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.management import call_command
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from api.analytics.models import LearnerDailyPresence
from api.analytics.views_presence import HeartbeatThrottle
from services import presence

User = get_user_model()
HB = "/api/v1/analytics/heartbeat/"
ON = "/api/v1/analytics/online-now/"
T0 = datetime(2026, 12, 8, 10, 0, 0, tzinfo=dt_tz.utc)


def mk(n, staff=False):
    return User.objects.create_user(
        email=f"pr{n}@example.test", password="pw-not-secret-1", is_staff=staff
    )


@override_settings(OPS_LIVE_TRACKING_ENABLED=True)
class PresenceServiceTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_first_beat_creates_row_and_ttl_expires(self):
        u = mk(1)
        presence.record_heartbeat(u, T0)
        self.assertEqual(presence.online_now(T0 + timedelta(seconds=119)).count(), 1)
        self.assertEqual(presence.online_now(T0 + timedelta(seconds=121)).count(), 0)
        self.assertIsNotNone(presence.last_beat(u.pk, T0 + timedelta(seconds=100)))
        self.assertIsNone(presence.last_beat(u.pk, T0 + timedelta(seconds=121)))

    def test_minutes_and_sessions(self):
        u = mk(1)
        presence.record_heartbeat(u, T0)
        presence.record_heartbeat(u, T0 + timedelta(seconds=60))
        presence.record_heartbeat(u, T0 + timedelta(seconds=120))
        row = LearnerDailyPresence.objects.get(user=u)
        self.assertEqual((row.minutes, row.sessions), (2, 1))
        presence.record_heartbeat(u, T0 + timedelta(seconds=600))  # gap over TTL
        row.refresh_from_db()
        self.assertEqual((row.minutes, row.sessions), (2, 2))

    def test_quick_beats_are_ignored(self):
        u = mk(1)
        presence.record_heartbeat(u, T0)
        self.assertIsNone(presence.record_heartbeat(u, T0 + timedelta(seconds=5)))
        self.assertEqual(LearnerDailyPresence.objects.get(user=u).minutes, 0)

    def test_cache_down_still_records(self):
        u = mk(1)
        with patch("services.presence.cache") as c:
            c.get.side_effect = RuntimeError("redis down")
            c.set.side_effect = RuntimeError("redis down")
            presence.record_heartbeat(u, T0)
            presence.record_heartbeat(u, T0 + timedelta(seconds=60))
        self.assertEqual(LearnerDailyPresence.objects.get(user=u).minutes, 1)


class HeartbeatApiTests(TestCase):
    def setUp(self):
        cache.clear()

    def post(self, user=None):
        c = APIClient()
        if user:
            c.force_authenticate(user)
        return c.post(HB)

    @override_settings(OPS_LIVE_TRACKING_ENABLED=False)
    def test_flag_off_refused_for_both_routes(self):
        self.assertEqual(self.post(mk(1)).status_code, 404)
        c = APIClient()
        c.force_authenticate(mk(2, staff=True))
        self.assertEqual(c.get(ON).status_code, 404)
        self.assertEqual(LearnerDailyPresence.objects.count(), 0)

    @override_settings(OPS_LIVE_TRACKING_ENABLED=False)
    def test_flag_off_anonymous_is_401_before_404(self):
        self.assertEqual(self.post().status_code, 401)
        self.assertEqual(APIClient().get(ON).status_code, 401)

    @override_settings(OPS_LIVE_TRACKING_ENABLED=True)
    def test_auth_required(self):
        self.assertEqual(self.post().status_code, 401)

    @override_settings(OPS_LIVE_TRACKING_ENABLED=True)
    def test_beat_returns_204_and_writes_a_row(self):
        u = mk(1)
        self.assertEqual(self.post(u).status_code, 204)
        self.assertEqual(LearnerDailyPresence.objects.filter(user=u).count(), 1)

    @override_settings(OPS_LIVE_TRACKING_ENABLED=True)
    def test_throttle(self):
        u = mk(1)
        with patch.object(HeartbeatThrottle, "get_rate", return_value="2/min"):
            codes = [self.post(u).status_code for _ in range(3)]
        self.assertEqual(codes, [204, 204, 429])


@override_settings(OPS_LIVE_TRACKING_ENABLED=True)
class OnlineNowApiTests(TestCase):
    def setUp(self):
        cache.clear()

    def get(self, user, **params):
        c = APIClient()
        c.force_authenticate(user)
        return c.get(ON, params)

    def test_non_staff_refused_and_anonymous_401(self):
        self.assertEqual(self.get(mk(1)).status_code, 403)
        self.assertEqual(APIClient().get(ON).status_code, 401)

    def test_staff_sees_count_list_and_filter(self):
        staff = mk(9, staff=True)
        a, b = mk(1), mk(2)
        presence.record_heartbeat(a)
        presence.record_heartbeat(b)
        body = self.get(staff).json()
        self.assertEqual(body["count"], 2)
        self.assertEqual(
            self.get(staff, q="pr1@").json()["count"], 2
        )
        self.assertEqual(self.get(staff, limit=1).json()["results"].__len__(), 1)

    def test_staff_gets_no_email_and_cannot_search_by_email(self):
        staff = mk(9, staff=True)
        a = mk(1)
        a.first_name, a.last_name = "Ada", "Lovelace"
        a.save()
        presence.record_heartbeat(a)
        presence.record_heartbeat(mk(2))
        body = self.get(staff, q="pr1@").json()
        self.assertEqual(body["count"], 2)  # q ignored
        for row in body["results"]:
            self.assertNotIn("email", row)
            self.assertNotIn("example.test", str(row))
        self.assertIn("AL", [r["initials"] for r in body["results"]])

    def test_super_admin_gets_email_and_search(self):
        boss = User.objects.create_superuser(email="boss@example.test", password="pw-not-secret-1")
        presence.record_heartbeat(mk(1))
        presence.record_heartbeat(mk(2))
        body = self.get(boss, q="pr1@").json()
        self.assertEqual(body["count"], 1)
        self.assertEqual(body["results"][0]["email"], "pr1@example.test")

    def test_offline_learner_not_listed(self):
        staff = mk(9, staff=True)
        presence.record_heartbeat(mk(1), datetime.now(dt_tz.utc) - timedelta(minutes=10))
        self.assertEqual(self.get(staff).json()["count"], 0)


class SummaryCommandTests(TestCase):
    def test_prints_totals(self):
        u = mk(1)
        LearnerDailyPresence.objects.create(
            user=u, date=T0.date(), minutes=7, first_seen=T0, last_seen=T0, sessions=2
        )
        out = StringIO()
        call_command("summarize_presence", date="2026-12-08", stdout=out)
        self.assertIn("learners=1 minutes=7 sessions=2", out.getvalue())
