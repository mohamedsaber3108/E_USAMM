"""
Regression tests for EventBus event cascade and XP idempotency.
"""

from django.test import TestCase, override_settings
from django.contrib.auth import get_user_model
from api.core.engines.event_bus import EventBus

User = get_user_model()


class EventBusCascadeTest(TestCase):
    """Test that course.completed event creates XPTransaction and Notification."""

    def setUp(self):
        self.user = User.objects.create_user(
            email="test@example.com",
            password="testpass123",
            first_name="Test",
            last_name="User",
        )
        # Ensure profile exists
        from api.users.models import UserProfile
        UserProfile.objects.get_or_create(user=self.user)

    def test_course_completed_creates_xp_transaction(self):
        """Emitting course.completed via EventBus should create an XPTransaction."""
        from api.gamification.models import XPTransaction

        initial_count = XPTransaction.objects.filter(user=self.user).count()

        EventBus.emit(
            "course.completed",
            event_type="course.completed",
            user=self.user,
            course_title="Test Course",
            reference_id=999,
            reference_type="course",
        )

        new_count = XPTransaction.objects.filter(user=self.user).count()
        self.assertGreater(new_count, initial_count)

        txn = XPTransaction.objects.filter(user=self.user).latest("created_at")
        self.assertEqual(txn.source, "course.completed")
        self.assertGreater(txn.amount, 0)

    def test_course_completed_creates_notification(self):
        """Emitting course.completed via EventBus should create a Notification."""
        from api.notifications.models import Notification

        initial_count = Notification.objects.filter(user=self.user).count()

        EventBus.emit(
            "course.completed",
            event_type="course.completed",
            user=self.user,
            course_title="Test Course",
            reference_id=999,
            reference_type="course",
        )

        new_count = Notification.objects.filter(user=self.user).count()
        self.assertGreater(new_count, initial_count)

        notif = Notification.objects.filter(user=self.user).latest("created_at")
        self.assertEqual(notif.notif_type, "completion")
        self.assertIn("Test Course", notif.body)

    def test_handler_error_does_not_block_other_handlers(self):
        """A failing handler should not prevent other handlers from running."""
        from api.gamification.models import XPTransaction

        call_log = []

        def bad_handler(**kwargs):
            raise ValueError("intentional test error")

        def good_handler(**kwargs):
            call_log.append("called")

        EventBus.subscribe("test.event", bad_handler)
        EventBus.subscribe("test.event", good_handler)

        EventBus.emit("test.event", event_type="test.event", user=self.user)

        self.assertEqual(call_log, ["called"])

        # Cleanup
        EventBus.clear("test.event")


class XPIdempotencyTest(TestCase):
    """Test that duplicate XP awards are prevented."""

    def setUp(self):
        self.user = User.objects.create_user(
            email="idempotency@example.com",
            password="testpass123",
            first_name="Idem",
            last_name="Potent",
        )
        from api.users.models import UserProfile
        UserProfile.objects.get_or_create(user=self.user)

    def test_duplicate_award_xp_only_creates_one_transaction(self):
        """Calling award_xp twice with same source should only create one XPTransaction."""
        from api.gamification.models import XPTransaction
        from services.gamification_service import get_gamification_service

        service = get_gamification_service()

        result1 = service.award_xp(
            user=self.user,
            source="course_complete",
            amount=100,
            source_id=42,
            source_type="course",
        )

        result2 = service.award_xp(
            user=self.user,
            source="course_complete",
            amount=100,
            source_id=42,
            source_type="course",
        )

        # First call awards XP
        self.assertEqual(result1["xp_awarded"], 100)

        # Second call returns 0 (duplicate)
        self.assertEqual(result2["xp_awarded"], 0)
        self.assertTrue(result2.get("duplicate", False))

        # Only one transaction row
        count = XPTransaction.objects.filter(
            user=self.user, source="course_complete", source_id=42
        ).count()
        self.assertEqual(count, 1)

        # User XP only increased once
        self.user.profile.refresh_from_db()
        self.assertEqual(self.user.profile.total_xp, 100)

    def test_different_sources_create_separate_transactions(self):
        """Different source_ids should create separate XP transactions."""
        from api.gamification.models import XPTransaction
        from services.gamification_service import get_gamification_service

        service = get_gamification_service()

        service.award_xp(
            user=self.user, source="knowledge_card", amount=10, source_id=1, source_type="card"
        )
        service.award_xp(
            user=self.user, source="knowledge_card", amount=10, source_id=2, source_type="card"
        )

        count = XPTransaction.objects.filter(user=self.user, source="knowledge_card").count()
        self.assertEqual(count, 2)

        self.user.profile.refresh_from_db()
        self.assertEqual(self.user.profile.total_xp, 20)
