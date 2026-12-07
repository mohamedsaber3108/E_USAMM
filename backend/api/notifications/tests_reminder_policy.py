"""P03-S2-T12: reminder policy (caps, quiet hours, pause, kill switch)."""

from datetime import datetime, time, timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from api.admin_ai.models import FeatureFlag
from api.analytics.models import UserActivity
from api.notifications.models import EmailLog, NotificationPreference
from services import reminder_policy as rp

User = get_user_model()


def flag(on):
    FeatureFlag.objects.update_or_create(key="reminder_policy", defaults={"enabled": on})


class PolicyBase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="rp@t.com", password="pw-Strong-123!")
        self.now = timezone.make_aware(datetime(2026, 12, 7, 12, 0))
        flag(True)

    def log(self, days_ago, opened=False, email_type="notification", status="sent"):
        when = self.now - timedelta(days=days_ago)
        return EmailLog.objects.create(
            user=self.user, email_type=email_type, subject="s", recipient_email="rp@t.com",
            status=status, sent_at=when, opened_at=when if opened else None,
        )

    def can(self, **kw):
        return rp.can_send(self.user, now=self.now, **kw)


class KillSwitchTests(PolicyBase):
    def test_off_refuses_everything(self):
        flag(False)
        self.assertEqual(self.can(), rp.Decision(False, "disabled"))

    def test_no_row_means_off(self):
        FeatureFlag.objects.all().delete()
        self.assertEqual(self.can().reason, "disabled")

    def test_on_allows_clean_learner(self):
        self.assertEqual(self.can(), rp.Decision(True, "ok"))


class RuleTests(PolicyBase):
    def test_opt_out(self):
        NotificationPreference.objects.create(user=self.user, email_reminders=False)
        self.assertEqual(self.can().reason, "learner_opted_out")
        self.assertTrue(self.can(channel="in_app").allowed)

    def test_quiet_hours_same_day_window(self):
        NotificationPreference.objects.create(
            user=self.user, quiet_hours_start=time(9), quiet_hours_end=time(13))
        self.assertEqual(self.can().reason, "quiet_hours")

    def test_quiet_hours_across_midnight(self):
        prefs = NotificationPreference.objects.create(
            user=self.user, quiet_hours_start=time(22), quiet_hours_end=time(7))
        late = timezone.make_aware(datetime(2026, 12, 7, 23, 30))
        early = timezone.make_aware(datetime(2026, 12, 7, 6, 0))
        self.assertTrue(rp.in_quiet_hours(prefs, late))
        self.assertTrue(rp.in_quiet_hours(prefs, early))
        self.assertFalse(rp.in_quiet_hours(prefs, self.now))

    def test_no_quiet_hours_set(self):
        prefs = NotificationPreference.objects.create(user=self.user)
        self.assertFalse(rp.in_quiet_hours(prefs, self.now))

    def test_nothing_due(self):
        self.assertEqual(self.can(due_count=0).reason, "nothing_due")
        self.assertTrue(self.can(due_count=4).allowed)

    def test_recently_active(self):
        act = UserActivity.objects.create(user=self.user, activity_type="login")
        UserActivity.objects.filter(pk=act.pk).update(created_at=self.now - timedelta(hours=3))
        self.assertEqual(self.can().reason, "recently_active")
        UserActivity.objects.filter(pk=act.pk).update(created_at=self.now - timedelta(hours=13))
        self.assertTrue(self.can().allowed)


class CapTests(PolicyBase):
    def test_daily_cap(self):
        self.log(0.5, opened=True)
        self.assertEqual(self.can().reason, "daily_cap")

    def test_weekly_cap(self):
        for d in (2, 4, 6):
            self.log(d, opened=True)
        self.assertEqual(self.can().reason, "weekly_cap")

    def test_two_in_a_week_still_allowed(self):
        self.log(2, opened=True)
        self.log(5, opened=True)
        self.assertTrue(self.can().allowed)

    def test_types_are_counted_together(self):
        self.log(0.5, opened=True, email_type="digest")
        self.assertEqual(self.can().reason, "daily_cap")

    def test_transactional_and_failed_are_not_counted(self):
        self.log(0.5, opened=True, email_type="transactional")
        self.log(0.5, opened=True, email_type="promotional")
        self.log(0.5, opened=True, status="failed")
        self.assertTrue(self.can().allowed)

    def test_other_learner_does_not_count(self):
        other = User.objects.create_user(email="o@t.com", password="pw-Strong-123!")
        EmailLog.objects.create(
            user=other, email_type="notification", subject="s", recipient_email="o@t.com",
            status="sent", sent_at=self.now - timedelta(hours=2))
        self.assertTrue(self.can().allowed)

    def test_in_app_channel_ignores_email_caps(self):
        self.log(0.5, opened=True)
        self.assertTrue(self.can(channel="in_app").allowed)


class PauseTests(PolicyBase):
    def test_three_unopened_pause_for_14_days(self):
        for d in (9, 10, 11):
            self.log(d)
        self.assertEqual(self.can().reason, "paused_unopened")

    def test_pause_ends_after_14_days(self):
        for d in (15, 16, 17):
            self.log(d)
        self.assertTrue(self.can().allowed)

    def test_one_opened_in_last_three_breaks_pause(self):
        self.log(9)
        self.log(10, opened=True)
        self.log(11)
        self.assertTrue(self.can().allowed)

    def test_two_unopened_do_not_pause(self):
        self.log(9)
        self.log(10)
        self.assertTrue(self.can().allowed)
