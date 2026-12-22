"""
Tests for Partner Rewards models.

Item: D (Partner Rewards / Cilantro voucher)
Flag: PARTNER_REWARDS_ENABLED (default OFF)
"""
from django.test import TestCase, override_settings
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta

from .partner_rewards_models import PartnerReward, PartnerRewardAudit

User = get_user_model()


class PartnerRewardModelTest(TestCase):
    """Test PartnerReward model basics."""
    
    def setUp(self):
        self.user = User.objects.create_user(email="test@example.com", password="pwd")
    
    def test_create_pending_reward(self):
        """A new reward is pending by default."""
        reward = PartnerReward.objects.create(
            user=self.user,
            partner="cilantro",
        )
        self.assertEqual(reward.status, "pending")
        self.assertEqual(reward.partner, "cilantro")
        self.assertEqual(reward.voucher_code, "")
    
    def test_reward_str(self):
        """String representation includes key fields."""
        reward = PartnerReward.objects.create(
            user=self.user,
            partner="cilantro",
        )
        self.assertIn("cilantro", str(reward))
        self.assertIn("pending", str(reward))
    
    def test_claim_reward(self):
        """A reward can be claimed."""
        reward = PartnerReward.objects.create(
            user=self.user,
            partner="cilantro",
            voucher_code="CIL-12345",
        )
        reward.status = "claimed"
        reward.claimed_at = timezone.now()
        reward.save()
        
        self.assertEqual(reward.status, "claimed")
        self.assertIsNotNone(reward.claimed_at)
    
    def test_expired_reward(self):
        """A reward can expire."""
        reward = PartnerReward.objects.create(
            user=self.user,
            partner="cilantro",
            expires_at=timezone.now() - timedelta(days=1),
        )
        reward.status = "expired"
        reward.save()
        
        self.assertEqual(reward.status, "expired")


class PartnerRewardAuditTest(TestCase):
    """Test PartnerRewardAudit model."""
    
    def setUp(self):
        self.user = User.objects.create_user(email="test@example.com", password="pwd")
        self.reward = PartnerReward.objects.create(
            user=self.user,
            partner="cilantro",
        )
    
    def test_create_audit_log(self):
        """An audit log can be created."""
        audit = PartnerRewardAudit.objects.create(
            reward=self.reward,
            action="created",
            details={"source": "test"},
        )
        self.assertEqual(audit.action, "created")
        self.assertEqual(audit.details["source"], "test")
    
    def test_audit_str(self):
        """Audit string representation."""
        audit = PartnerRewardAudit.objects.create(
            reward=self.reward,
            action="claimed",
        )
        self.assertIn("claimed", str(audit))


@override_settings(PARTNER_REWARDS_ENABLED=True)
class PartnerRewardFlagTest(TestCase):
    """Test PARTNER_REWARDS_ENABLED flag."""
    
    def test_flag_setting_exists(self):
        """The flag setting is accessible."""
        from django.conf import settings
        # Flag should be defined (even if False)
        self.assertTrue(hasattr(settings, "PARTNER_REWARDS_ENABLED"))
