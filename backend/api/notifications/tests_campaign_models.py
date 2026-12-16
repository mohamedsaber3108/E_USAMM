from django.contrib import admin
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import RequestFactory, TestCase

from api.notifications.models_campaign import (
    Campaign,
    CampaignRecipient,
    CampaignSchedule,
    InvalidCampaignTransition,
)

User = get_user_model()
PW = "x-Pw-12345"


class CampaignModelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.u1 = User.objects.create_user(email="secret-one@t.local", password=PW)
        cls.u2 = User.objects.create_user(email="secret-two@t.local", password=PW)
        cls.campaign = Campaign.objects.create(name="Spring", template_key="welcome")

    def test_defaults_are_safe(self):
        self.assertEqual(self.campaign.status, "draft")
        self.assertEqual(self.campaign.send_mode, "draft")

    def test_unique_recipient_per_campaign(self):
        CampaignRecipient.objects.create(campaign=self.campaign, user=self.u1, idempotency_key="k1")
        with self.assertRaises(IntegrityError), transaction.atomic():
            CampaignRecipient.objects.create(campaign=self.campaign, user=self.u1, idempotency_key="k2")
        other = Campaign.objects.create(name="Other", template_key="welcome")
        CampaignRecipient.objects.create(campaign=other, user=self.u1, idempotency_key="k3")

    def test_idempotency_key_unique(self):
        CampaignRecipient.objects.create(campaign=self.campaign, user=self.u1, idempotency_key="same")
        with self.assertRaises(IntegrityError), transaction.atomic():
            CampaignRecipient.objects.create(campaign=self.campaign, user=self.u2, idempotency_key="same")

    def test_allowed_transitions(self):
        c = self.campaign
        for step in ["pending_approval", "approved", "scheduled", "sending", "paused", "sending", "completed"]:
            c.transition_to(step)
        self.assertEqual(c.status, "completed")

    def test_blocked_transitions(self):
        c = Campaign(name="x", template_key="t")
        for bad in ["sending", "scheduled", "completed", "paused"]:
            with self.assertRaises(InvalidCampaignTransition):
                c.transition_to(bad)
        self.assertEqual(c.status, "draft")
        for final in ["completed", "cancelled", "failed"]:
            c.status = final
            self.assertFalse(c.can_transition_to("draft"))
            self.assertFalse(c.can_transition_to("sending"))

    def test_transition_map_covers_every_status(self):
        statuses = {s for s, _ in Campaign.STATUS_CHOICES}
        self.assertEqual(set(Campaign.TRANSITIONS), statuses)
        for targets in Campaign.TRANSITIONS.values():
            self.assertTrue(targets <= statuses)

    def test_unsubscribe_token_stored_hashed(self):
        r = CampaignRecipient.objects.create(campaign=self.campaign, user=self.u1, idempotency_key="k")
        raw = r.issue_unsubscribe_token()
        r.save()
        r.refresh_from_db()
        self.assertNotEqual(r.unsubscribe_token_hash, raw)
        self.assertEqual(len(r.unsubscribe_token_hash), 64)
        self.assertTrue(r.matches_unsubscribe_token(raw))
        self.assertFalse(r.matches_unsubscribe_token("wrong"))
        self.assertFalse(r.matches_unsubscribe_token(""))

    def test_str_has_no_pii(self):
        r = CampaignRecipient.objects.create(campaign=self.campaign, user=self.u1, idempotency_key="k")
        s = CampaignSchedule.objects.create(campaign=self.campaign)
        raw = r.issue_unsubscribe_token()
        for obj in (self.campaign, r, s):
            text = str(obj)
            self.assertNotIn("secret-one", text)
            self.assertNotIn("@", text)
            self.assertNotIn(raw, text)

    def test_schedule_defaults(self):
        s = CampaignSchedule.objects.create(campaign=self.campaign)
        self.assertEqual(s.timezone, "Africa/Cairo")
        self.assertTrue(s.quiet_hours_enabled)
        self.assertIsNone(s.send_at)

    def test_admin_is_read_only(self):
        req = RequestFactory().get("/")
        req.user = User.objects.create_superuser(email="su@t.local", password=PW)
        for model in (Campaign, CampaignRecipient, CampaignSchedule):
            ma = admin.site._registry[model]
            self.assertFalse(ma.has_add_permission(req))
            self.assertFalse(ma.has_change_permission(req))
            self.assertFalse(ma.has_delete_permission(req))


class CampaignMigrationTests(TestCase):
    def test_0008_is_additive(self):
        import importlib

        mod = importlib.import_module("api.notifications.migrations.0008_campaign_models")
        ops = mod.Migration.operations
        allowed = {"CreateModel", "AddIndex", "AddConstraint"}
        self.assertEqual({type(o).__name__ for o in ops} - allowed, set())
        self.assertIn(("notifications", "0007_seed_remaining_automations"), mod.Migration.dependencies)
