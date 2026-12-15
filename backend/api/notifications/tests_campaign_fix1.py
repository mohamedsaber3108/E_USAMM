"""C4 judge fix-before-ON list: approve_each, blocked, batches, unsubscribe link, perms, lows."""

import re
from datetime import timedelta
from unittest import mock
from urllib.parse import unquote

from django.core.cache import cache
from django.test import override_settings
from django.utils import timezone

from api.core.permission_catalogue import CATALOGUE, has_catalogue_permission
from api.notifications import campaign_engine as eng
from api.notifications import unsubscribe
from api.notifications.models import OutboxEmail
from api.notifications.models_campaign import Campaign, CampaignRecipient
from api.notifications.tests_campaign_engine import DAY, ON
from api.notifications.tests_campaign_views import BASE, SEND, Base
from api.notifications.views_campaigns import TestSendThrottle
from api.ops.models import ApprovalRequest

QUIET_OFF = mock.patch.object(eng, "in_quiet_hours", return_value=False)


@override_settings(**ON)
class UnsubscribeLinkTests(Base):
    def test_body_link_matches_the_stored_hash_and_footer_is_added_once(self):
        pk = self.approved()
        camp = Campaign.objects.get(pk=pk)
        eng.enqueue_campaign(camp, DAY)
        rec = CampaignRecipient.objects.get(campaign=camp, user=self.u1)
        row = OutboxEmail.objects.get(pk=rec.outbox_id)
        self.assertEqual(row.html_content.count("<hr>"), 1)
        match = re.search(re.escape(unsubscribe.LINK_MARKER) + r"([^/\"]+)/", row.html_content)
        self.assertIsNotNone(match)
        raw = unquote(match.group(1))
        self.assertEqual(eng._hash(raw), rec.unsubscribe_token_hash)
        self.assertEqual(eng.verify_unsubscribe_token(raw), rec)
        self.assertIn(unsubscribe.LINK_MARKER, row.text_content)
        # the release-time footer step leaves a body that already has the link alone
        self.assertEqual(
            unsubscribe.add_footer(self.u1, "promotion", row.html_content, row.text_content),
            (row.html_content, row.text_content),
        )


@override_settings(**ON)
class ApproveEachTests(Base):
    def test_one_approval_request_per_row(self):
        pk = self.approved(mode="approve_each")
        with mock.patch(SEND, return_value=True), QUIET_OFF:
            r = self.call(self.maker, "post", f"{BASE}{pk}/send/")
        self.assertEqual((r.json()["approved_rows"], r.json()["dispatch"]["sent"]), (2, 2))
        rows = OutboxEmail.objects.filter(idempotency_key__startswith=f"camp:{pk}:")
        ids = [o.approval_id for o in rows]
        self.assertEqual(len(ids), len(set(ids)))
        for req in ApprovalRequest.objects.filter(pk__in=ids):
            self.assertEqual(req.decided_by_id, self.checker.pk)
            self.assertNotEqual(req.decided_by_id, req.requested_by_id)

    def test_null_creator_cannot_be_approved_or_sent(self):
        pk = self.make()
        self.call(self.maker, "post", f"{BASE}{pk}/submit/")
        Campaign.objects.filter(pk=pk).update(created_by=None)
        r = self.call(self.checker, "post", f"{BASE}{pk}/approve/")
        self.assertEqual((r.status_code, r.json()["code"]), (403, "self_approval"))
        Campaign.objects.filter(pk=pk).update(status="approved", approved_by=self.checker)
        self.assertEqual(self.call(self.maker, "post", f"{BASE}{pk}/send/").status_code, 409)
        self.assertEqual(CampaignRecipient.objects.count(), 0)


@override_settings(**ON)
class BlockedTests(Base):
    def test_blocked_stays_queued_and_goes_again_when_the_block_lifts(self):
        pk = self.approved()
        with override_settings(EMAIL_REMINDERS_MARKETING_BLOCKED=True), QUIET_OFF, mock.patch(SEND, return_value=True):
            r = self.call(self.maker, "post", f"{BASE}{pk}/send/")
            rep = self.call(self.maker, "get", f"{BASE}{pk}/report/").json()
        self.assertEqual((r.json()["dispatch"]["blocked"], r.json()["dispatch"]["sent"]), (2, 0))
        self.assertEqual((r.json()["status"], r.json()["completed"]), ("sending", False))
        self.assertEqual((rep["blocked"], rep["queued"], rep["skipped"]), (2, 2, 0))
        self.assertFalse(CampaignRecipient.objects.filter(campaign_id=pk, status="skipped").exists())
        with QUIET_OFF, mock.patch(SEND, return_value=True):
            r = self.call(self.maker, "post", f"{BASE}{pk}/send-next-batch/")
        self.assertEqual((r.status_code, r.json()["dispatch"]["sent"]), (200, 2))
        self.assertEqual((r.json()["status"], r.json()["completed"]), ("completed", True))


@override_settings(**ON)
class BatchTests(Base):
    def test_next_batch_until_every_recipient_is_processed(self):
        pk = self.approved()
        with mock.patch.object(eng, "BATCH_LIMIT", 1), mock.patch(SEND, return_value=True), QUIET_OFF:
            first = self.call(self.maker, "post", f"{BASE}{pk}/send/").json()
            self.assertEqual((first["stored"], first["more"], first["completed"]), (1, True, False))
            self.assertEqual(first["status"], "sending")
            last = {}
            for _ in range(3):
                last = self.call(self.maker, "post", f"{BASE}{pk}/send-next-batch/").json()
                if last["completed"]:
                    break
        self.assertTrue(last["completed"])
        c = Campaign.objects.get(pk=pk)
        self.assertEqual(c.status, "completed")
        self.assertIsNotNone(c.finished_at)
        self.assertEqual(CampaignRecipient.objects.filter(campaign=c, status="sent").count(), 2)
        # a closed campaign takes no more batches
        r = self.call(self.maker, "post", f"{BASE}{pk}/send-next-batch/")
        self.assertEqual((r.status_code, r.json()["code"]), (409, "bad_state"))

    def test_next_batch_needs_the_send_code_and_the_flag(self):
        pk = self.approved()
        self.assertEqual(self.call(self.checker, "post", f"{BASE}{pk}/send-next-batch/").status_code, 403)
        with override_settings(EMAIL_CAMPAIGNS_ENABLED=False):
            self.assertEqual(self.call(self.maker, "post", f"{BASE}{pk}/send-next-batch/").status_code, 404)


class FlagTruthTests(Base):
    def test_engine_and_views_use_the_same_test(self):
        for value, want in ((True, True), (False, False), ("true", False), (1, False), ("1", False)):
            with override_settings(EMAIL_CAMPAIGNS_ENABLED=value):
                self.assertEqual(eng.enabled(), want, value)
                self.assertEqual(self.call(self.maker, "get", BASE).status_code, 200 if want else 404, value)


@override_settings(**ON)
class LowsTests(Base):
    def test_body_that_is_not_an_object_is_400(self):
        for method, url in (("post", BASE), ("post", f"{BASE}{self.make()}/send/")):
            r = self.call(self.maker, method, url, [1, 2])
            self.assertEqual(r.status_code, 400, url)

    def test_test_send_and_send_are_throttled(self):
        cache.clear()
        pk = self.approved()
        with mock.patch.dict(TestSendThrottle.THROTTLE_RATES, {"campaign_test_send": "2/hour"}), \
                mock.patch(SEND, return_value=True):
            codes = [self.call(self.maker, "post", f"{BASE}{pk}/test-send/").status_code for _ in range(3)]
        self.assertEqual(codes, [200, 200, 429])
        cache.clear()
        from api.notifications.views_campaigns import SendThrottle

        with mock.patch.dict(SendThrottle.THROTTLE_RATES, {"campaign_send": "1/hour"}):
            codes = [self.call(self.maker, "post", f"{BASE}{pk}/send/", {"send_at": (timezone.now() + timedelta(days=2)).isoformat()}).status_code for _ in range(2)]
        self.assertEqual(codes[1], 429)
        cache.clear()

    def test_permission_codes_are_in_the_catalogue_and_plain_staff_has_none(self):
        for code in ("ops.campaigns.manage", "ops.campaigns.approve", "ops.campaigns.send"):
            self.assertIn(code, CATALOGUE)
            self.assertFalse(has_catalogue_permission(self.plain, code), code)
        self.assertTrue(has_catalogue_permission(self.maker, "ops.campaigns.manage"))
        self.assertFalse(has_catalogue_permission(self.maker, "ops.campaigns.approve"))
