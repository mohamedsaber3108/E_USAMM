"""P20 A3-T6 (C4b): campaign engine. Fixed clocks, send path mocked."""

from datetime import datetime, timedelta, timezone as dt_tz
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings

from api.analytics.models import Segment
from api.core.models import GmailAccount
from api.notifications import campaign_engine as eng
from api.notifications import outbox, suppression
from api.notifications.models import NotificationPreference, OutboxEmail
from api.notifications.models_campaign import Campaign, CampaignRecipient, CampaignSchedule

User = get_user_model()
PW = "Str0ng-Test-Pass!42"
ON = dict(
    EMAIL_CAMPAIGNS_ENABLED=True,
    EMAIL_REMINDERS_MARKETING_BLOCKED=False,
    EMAIL_UNSUBSCRIBE_LIVE=True,
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    EMAIL_UNSUBSCRIBE_BASE_URL="https://app.test",
)
DAY = datetime(2026, 12, 15, 9, 0, tzinfo=dt_tz.utc)    # 11:00 Cairo, allowed
NIGHT = datetime(2026, 12, 15, 20, 0, tzinfo=dt_tz.utc)  # 22:00 Cairo, quiet
SEND = "services.notification_service.NotificationService.send_email_with_retry"


def make_user(email, promo=True):
    user = User.objects.create_user(email=email, password=PW, first_name="Sam")
    NotificationPreference.objects.update_or_create(user=user, defaults={"email_promotions": promo})
    return user


class Base(TestCase):
    def setUp(self):
        self.seg = Segment.objects.create(name="en-all", definition={"kind": "by_language", "language": "en"})
        self.u1 = make_user("u1@example.com")
        self.u2 = make_user("u2@example.com")
        self.camp = Campaign.objects.create(
            name="c", segment=self.seg, template_key="inactive_7d", category="promotion",
            send_mode="auto", status="approved",
        )


@override_settings(**ON)
class EnqueueTests(Base):
    def test_run_twice_makes_one_row_each(self):
        first = eng.enqueue_campaign(self.camp, DAY)
        second = eng.enqueue_campaign(self.camp, DAY)
        self.assertEqual(first["stored"], 2)
        self.assertEqual(second["stored"], 0)
        self.assertEqual(CampaignRecipient.objects.filter(campaign=self.camp).count(), 2)
        self.assertEqual(OutboxEmail.objects.filter(category="promotion").count(), 2)
        self.assertEqual(
            set(CampaignRecipient.objects.values_list("idempotency_key", flat=True)),
            {f"camp:{self.camp.pk}:{self.u1.pk}", f"camp:{self.camp.pk}:{self.u2.pk}"},
        )

    def test_opted_out_user_is_skipped(self):
        NotificationPreference.objects.filter(user=self.u2).update(email_promotions=False)
        res = eng.enqueue_campaign(self.camp, DAY)
        self.assertEqual(res["stored"], 1)
        self.assertEqual(res["skipped"], {"unsubscribed": 1})
        self.assertEqual(CampaignRecipient.objects.get(user=self.u2).status, "unsubscribed")
        self.assertFalse(OutboxEmail.objects.filter(user=self.u2).exists())

    def test_unsubscribed_through_the_link_is_skipped_next_time(self):
        eng.enqueue_campaign(self.camp, DAY)
        rec = CampaignRecipient.objects.get(user=self.u1)
        _, raw = eng.issue_unsubscribe_link(rec)
        self.assertTrue(eng.apply_unsubscribe(raw))
        camp2 = Campaign.objects.create(
            name="c2", segment=self.seg, template_key="inactive_7d", category="promotion",
            send_mode="auto", status="approved",
        )
        res = eng.enqueue_campaign(camp2, DAY)
        self.assertEqual(res["stored"], 1)
        self.assertEqual(res["skipped"], {"unsubscribed": 1})

    def test_suppressed_address_is_skipped(self):
        suppression.process_event("u1@example.com", suppression.HARD)
        res = eng.enqueue_campaign(self.camp, DAY)
        self.assertEqual(res["skipped"], {"suppressed": 1})
        self.assertEqual(res["stored"], 1)

    def test_draft_campaign_stores_nothing(self):
        Campaign.objects.filter(pk=self.camp.pk).update(status="draft")
        self.camp.refresh_from_db()
        res = eng.enqueue_campaign(self.camp, DAY)
        self.assertEqual(res["skipped"], {"not_approved": 1})
        self.assertFalse(CampaignRecipient.objects.exists())

    def test_non_engagement_category_maps_to_promotion(self):
        self.camp.category = "marketing"
        eng.enqueue_campaign(self.camp, DAY)
        self.assertEqual(OutboxEmail.objects.first().category, "promotion")


class FlagOffTests(Base):
    def test_flag_off_enqueues_and_sends_nothing(self):
        self.assertFalse(eng.enabled())
        res = eng.enqueue_campaign(self.camp, DAY)
        self.assertFalse(res["enabled"])
        self.assertEqual(res["stored"], 0)
        self.assertFalse(CampaignRecipient.objects.exists())
        self.assertFalse(OutboxEmail.objects.exists())
        with mock.patch(SEND) as send:
            self.assertFalse(eng.dispatch(self.camp, DAY)["enabled"])
            send.assert_not_called()


class ClockTests(Base):
    def test_quiet_hours_in_cairo(self):
        self.assertTrue(eng.in_quiet_hours(self.camp, NIGHT))
        self.assertFalse(eng.in_quiet_hours(self.camp, DAY))
        # 05:00 UTC = 07:00 Cairo, still quiet (window crosses midnight)
        self.assertTrue(eng.in_quiet_hours(self.camp, datetime(2026, 12, 15, 5, 0, tzinfo=dt_tz.utc)))

    def test_quiet_hours_can_be_turned_off(self):
        CampaignSchedule.objects.create(campaign=self.camp, quiet_hours_enabled=False)
        self.camp.refresh_from_db()
        self.assertFalse(eng.in_quiet_hours(self.camp, NIGHT))

    @override_settings(**ON)
    def test_dispatch_waits_in_quiet_hours(self):
        eng.enqueue_campaign(self.camp, DAY)
        with mock.patch(SEND, return_value=True) as send:
            res = eng.dispatch(self.camp, NIGHT)
            send.assert_not_called()
        self.assertEqual(res["deferred"], "quiet_hours")

    @override_settings(**ON)
    def test_dispatch_waits_for_send_at(self):
        CampaignSchedule.objects.create(campaign=self.camp, send_at=DAY + timedelta(hours=1))
        self.camp = Campaign.objects.get(pk=self.camp.pk)
        eng.enqueue_campaign(self.camp, DAY)
        self.assertEqual(eng.dispatch(self.camp, DAY)["deferred"], "not_yet")


@override_settings(**ON)
class ThrottleTests(Base):
    def test_mailbox_hourly_limit(self):
        box = GmailAccount.objects.create(name="m", email="box@example.com", hourly_send_limit=1)
        self.camp.mailbox = box
        self.camp.save()
        eng.enqueue_campaign(self.camp, DAY)
        with mock.patch(SEND, return_value=True) as send:
            first = eng.dispatch(self.camp, DAY)
            self.assertEqual(first["sent"], 1)
            self.assertEqual(first["deferred"], "throttled")
            again = eng.dispatch(self.camp, DAY)  # same hour: nothing more
            self.assertEqual(again["sent"], 0)
            self.assertEqual(again["deferred"], "throttled")
            later = eng.dispatch(self.camp, DAY + timedelta(hours=2))
            self.assertEqual(later["sent"], 1)
            self.assertEqual(send.call_count, 2)

    def test_release_ready_leaves_campaign_rows_alone(self):
        eng.enqueue_campaign(self.camp, DAY)
        with mock.patch(SEND, return_value=True) as send:
            self.assertEqual(outbox.release_ready(), {})
            send.assert_not_called()


@override_settings(**ON)
class RetryTests(Base):
    def test_retry_with_backoff_then_give_up(self):
        eng.enqueue_campaign(self.camp, DAY)
        CampaignRecipient.objects.filter(user=self.u2).delete()
        rec = CampaignRecipient.objects.get(user=self.u1)
        with mock.patch(SEND, return_value=False) as send:
            r1 = eng.dispatch(self.camp, DAY)
            self.assertEqual((r1["retry"], r1["failed"]), (1, 0))
            CampaignRecipient.objects.filter(pk=rec.pk).update(updated_at=DAY)  # fixed clock
            # too soon: backoff 5 minutes
            self.assertEqual(eng.dispatch(self.camp, DAY + timedelta(minutes=1))["retry"], 0)
            self.assertEqual(send.call_count, 1)
            CampaignRecipient.objects.filter(pk=rec.pk).update(updated_at=DAY - timedelta(hours=5))
            r2 = eng.dispatch(self.camp, DAY)
            self.assertEqual(r2["retry"], 1)
            CampaignRecipient.objects.filter(pk=rec.pk).update(updated_at=DAY - timedelta(hours=5))
            r3 = eng.dispatch(self.camp, DAY)
            self.assertEqual(r3["failed"], 1)
            self.assertEqual(send.call_count, 3)
            # no fourth try
            self.assertEqual(eng.dispatch(self.camp, DAY + timedelta(days=1))["failed"], 0)
            self.assertEqual(send.call_count, 3)
        rec.refresh_from_db()
        self.assertEqual(rec.status, "failed")

    def test_retry_then_success(self):
        eng.enqueue_campaign(self.camp, DAY)
        CampaignRecipient.objects.filter(user=self.u2).delete()
        rec = CampaignRecipient.objects.get(user=self.u1)
        with mock.patch(SEND, return_value=False):
            eng.dispatch(self.camp, DAY)
        CampaignRecipient.objects.filter(pk=rec.pk).update(updated_at=DAY - timedelta(hours=5))
        with mock.patch(SEND, return_value=True):
            self.assertEqual(eng.dispatch(self.camp, DAY)["sent"], 1)
        rec.refresh_from_db()
        self.assertEqual(rec.status, "sent")


@override_settings(**ON)
class UnsubscribeTokenTests(Base):
    def setUp(self):
        super().setUp()
        eng.enqueue_campaign(self.camp, DAY)
        self.rec = CampaignRecipient.objects.get(user=self.u1)

    def test_only_the_hash_is_stored(self):
        _, raw = eng.issue_unsubscribe_link(self.rec)
        self.rec.refresh_from_db()
        self.assertNotIn(raw, self.rec.unsubscribe_token_hash)
        self.assertEqual(len(self.rec.unsubscribe_token_hash), 64)

    def test_verify_and_apply(self):
        url, raw = eng.issue_unsubscribe_link(self.rec)
        self.assertTrue(url.startswith("https://app.test/api/v1/notifications/unsubscribe/"))
        self.assertEqual(eng.verify_unsubscribe_token(raw), self.rec)
        self.assertTrue(eng.apply_unsubscribe(raw))
        self.rec.refresh_from_db()
        self.assertEqual(self.rec.status, "unsubscribed")
        self.assertFalse(NotificationPreference.objects.get(user=self.u1).email_promotions)

    def test_forged_or_replaced_token_fails(self):
        _, old = eng.issue_unsubscribe_link(self.rec)
        _, new = eng.issue_unsubscribe_link(self.rec)
        if old != new:
            self.assertIsNone(eng.verify_unsubscribe_token(old))
        self.assertIsNone(eng.verify_unsubscribe_token(new + "x"))
        self.assertIsNone(eng.verify_unsubscribe_token("garbage"))
        self.assertIsNone(eng.verify_unsubscribe_token(""))
        self.assertFalse(eng.apply_unsubscribe("garbage"))
