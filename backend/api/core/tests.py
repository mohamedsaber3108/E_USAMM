"""
Regression tests for EventBus event cascade and XP idempotency.
"""

from unittest.mock import patch, MagicMock
from django.test import TestCase, override_settings
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta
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

        from api.core.engines.gamification import gamification_engine
        from api.core.engines.notifications import notification_engine
        gamification_engine.setup()
        notification_engine.setup()

    def tearDown(self):
        EventBus.clear()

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
        self.assertEqual(notif.notif_type, "course")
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


class PathServicePersistenceTest(TestCase):
    """Test that create_ai_path persists a LearningPath row."""

    def setUp(self):
        self.user = User.objects.create_user(
            email="pathtest@example.com",
            password="testpass123",
            first_name="Path",
            last_name="Tester",
        )

    def test_create_ai_path_persists_learning_path(self):
        """create_ai_path should create a LearningPath in the database."""
        from api.onboarding.models import LearningPath
        from services.path_service import get_path_service

        from api.careers.models import CareerGoal
        goal = CareerGoal.objects.create(
            title="Data Scientist",
            title_ar="عالم بيانات",
            description="Become a data scientist",
            active=True,
        )

        ai_result = {
            "description": "A path to become a data scientist",
            "timeline_weeks": 8,
            "courses": [],
            "milestones": ["Complete stats", "Complete ML basics"],
        }

        service = get_path_service()
        result = service.create_ai_path(self.user, ai_result, goal)

        # Should return a dict with the path ID
        self.assertIn("id", result)
        self.assertEqual(result["title"], "Path to Data Scientist")
        self.assertEqual(result["estimated_weeks"], 8)

        # Should be persisted in the database
        path = LearningPath.objects.get(id=result["id"])
        self.assertEqual(path.user, self.user)
        self.assertEqual(path.title, "Path to Data Scientist")
        self.assertTrue(path.is_active)
        self.assertFalse(path.is_accepted)

    def test_create_ai_path_deactivates_previous_paths(self):
        """Creating a new AI path should deactivate previous active paths."""
        from api.onboarding.models import LearningPath
        from api.careers.models import CareerGoal
        from services.path_service import get_path_service

        goal = CareerGoal.objects.create(
            title="Engineer",
            title_ar="مهندس",
            description="Become an engineer",
            active=True,
        )

        # Create first path
        LearningPath.objects.create(
            user=self.user,
            title="Old Path",
            title_ar="مسار قديم",
            description="Old",
            path_data=[],
            is_active=True,
        )

        service = get_path_service()
        service.create_ai_path(self.user, {"timeline_weeks": 4, "courses": []}, goal)

        # Old path should be deactivated
        old_paths = LearningPath.objects.filter(user=self.user, title="Old Path")
        self.assertFalse(old_paths.first().is_active)


class EventBusUserActivityTest(TestCase):
    """Test that course.completed event creates a UserActivity record."""

    def setUp(self):
        self.user = User.objects.create_user(
            email="activity@example.com",
            password="testpass123",
            first_name="Activity",
            last_name="Tester",
        )
        from api.users.models import UserProfile
        UserProfile.objects.get_or_create(user=self.user)

        from api.core.engines.analytics import analytics_engine
        analytics_engine.setup()

    def tearDown(self):
        EventBus.clear()

    def test_course_completed_creates_user_activity(self):
        """Emitting course.completed should log a UserActivity entry."""
        from api.analytics.models import UserActivity

        initial_count = UserActivity.objects.filter(
            user=self.user, activity_type="course.completed"
        ).count()

        EventBus.emit(
            "course.completed",
            event_type="course.completed",
            user=self.user,
            course_title="Activity Test Course",
            reference_id=101,
            reference_type="course",
        )

        new_count = UserActivity.objects.filter(
            user=self.user, activity_type="course.completed"
        ).count()
        self.assertGreater(new_count, initial_count)


class BadgeAwardAfterXPTest(TestCase):
    """Test that badge criteria are checked after XP is awarded."""

    def setUp(self):
        self.user = User.objects.create_user(
            email="badge@example.com",
            password="testpass123",
            first_name="Badge",
            last_name="Tester",
        )
        from api.users.models import UserProfile
        UserProfile.objects.get_or_create(user=self.user)

    def test_badge_awarded_when_xp_threshold_met(self):
        """Badge with criteria_type=total_xp should be awarded after XP crosses threshold."""
        from api.gamification.models import Badge, UserBadge, XPTransaction
        from services.gamification_service import get_gamification_service

        badge = Badge.objects.create(
            title="XP Pioneer",
            description="Earned 50 XP",
            icon="star",
            badge_type="milestone",
            criteria_type="total_xp",
            criteria_value=50,
            xp_reward=10,
            active=True,
        )

        service = get_gamification_service()

        result = service.award_xp(
            user=self.user,
            source="course_complete",
            amount=60,
            source_id=1,
            source_type="course",
        )

        earned = UserBadge.objects.filter(user=self.user, badge=badge).exists()
        self.assertTrue(earned)

    def test_badge_not_awarded_below_threshold(self):
        """Badge should NOT be awarded if XP is below threshold."""
        from api.gamification.models import Badge, UserBadge
        from services.gamification_service import get_gamification_service

        badge = Badge.objects.create(
            title="XP Master",
            description="Earned 500 XP",
            icon="trophy",
            badge_type="milestone",
            criteria_type="total_xp",
            criteria_value=500,
            xp_reward=25,
            active=True,
        )

        service = get_gamification_service()
        service.award_xp(
            user=self.user,
            source="card_complete",
            amount=10,
            source_id=1,
            source_type="card",
        )

        earned = UserBadge.objects.filter(user=self.user, badge=badge).exists()
        self.assertFalse(earned)


class CertificateRequiresCompletionTest(TestCase):
    """Test that certificate generation requires course completion + passing assessment."""

    def setUp(self):
        self.user = User.objects.create_user(
            email="cert@example.com",
            password="testpass123",
            first_name="Cert",
            last_name="Tester",
        )
        from api.users.models import UserProfile
        UserProfile.objects.get_or_create(user=self.user)

        from api.courses.models import CourseCategory, Course, CourseEnrollment
        category = CourseCategory.objects.create(
            name="Test Cat", slug="test-cat-cert"
        )
        self.course = Course.objects.create(
            title="Cert Test Course",
            slug="cert-test-course",
            category=category,
            instructor=self.user,
            status="published",
            duration_hours=10,
            has_certificates=True,
            require_assessment=True,
        )
        self.enrollment = CourseEnrollment.objects.create(
            user=self.user,
            course=self.course,
            status="in_progress",
            progress_percentage=80,
        )

    def test_certificate_not_generated_without_completion(self):
        """Certificate should not exist when enrollment is still in_progress."""
        from api.courses.models import Certificate

        exists = Certificate.objects.filter(
            user=self.user, course=self.course
        ).exists()
        self.assertFalse(exists)

    def test_certificate_generated_after_completion(self):
        """Certificate can be created once enrollment status is 'completed'."""
        from api.courses.models import Certificate
        from django.utils import timezone as tz

        self.enrollment.status = "completed"
        self.enrollment.completed_at = tz.now()
        self.enrollment.progress_percentage = 100
        self.enrollment.save()

        # The completion event may already have issued the certificate
        # (CertificateEngine listens to course.completed). Either way exactly
        # one certificate must exist for this user and course.
        cert, _ = Certificate.objects.get_or_create(
            user=self.user,
            course=self.course,
            defaults={"completion_date": tz.now(), "final_score": 85.00},
        )
        self.assertEqual(
            Certificate.objects.filter(user=self.user, course=self.course).count(), 1
        )
        self.assertIsNotNone(cert.certificate_id)
        self.assertEqual(cert.user, self.user)
        self.assertEqual(cert.course, self.course)

    def test_assessment_required_blocks_premature_completion(self):
        """When require_assessment=True, course should not be marked completed just from card progress."""
        self.enrollment.progress_percentage = 100
        self.enrollment.save()

        self.enrollment.refresh_from_db()
        self.assertNotEqual(self.enrollment.status, "completed")


class LeaderboardTimeWindowTest(TestCase):
    """Test that leaderboard returns correct time-windowed results."""

    def setUp(self):
        from api.users.models import UserProfile
        from api.gamification.models import XPTransaction
        from datetime import timedelta

        self.user_a = User.objects.create_user(
            email="leaderA@example.com", password="testpass123",
            first_name="Alice", last_name="A",
        )
        self.user_b = User.objects.create_user(
            email="leaderB@example.com", password="testpass123",
            first_name="Bob", last_name="B",
        )
        UserProfile.objects.get_or_create(user=self.user_a)
        UserProfile.objects.get_or_create(user=self.user_b)

        now = timezone.now()

        XPTransaction.objects.create(
            user=self.user_a, amount=200, source="course_complete",
            source_type="course", source_id=1,
        )
        XPTransaction.objects.create(
            user=self.user_b, amount=100, source="course_complete",
            source_type="course", source_id=2,
        )

        old_txn = XPTransaction.objects.create(
            user=self.user_b, amount=500, source="course_complete",
            source_type="course", source_id=3,
        )
        XPTransaction.objects.filter(pk=old_txn.pk).update(
            created_at=now - timedelta(days=40)
        )

    def test_all_time_leaderboard_includes_all_xp(self):
        """All-time leaderboard should count all transactions."""
        from rest_framework.test import APIRequestFactory, force_authenticate
        from api.gamification.leaderboard_view import LeaderboardView

        factory = APIRequestFactory()
        request = factory.get("/gamification/leaderboard/", {"period": "all_time"})
        force_authenticate(request, user=self.user_a)

        view = LeaderboardView.as_view()
        response = view(request)

        self.assertEqual(response.status_code, 200)
        leaderboard = response.data["leaderboard"]
        self.assertGreaterEqual(len(leaderboard), 2)

        xp_values = {entry["user"]["display_name"]: entry["total_xp"] for entry in leaderboard}
        self.assertEqual(xp_values["Bob"], 600)
        self.assertEqual(xp_values["Alice"], 200)

        # Privacy (PR 201): non-staff viewers never see first_name or email.
        for entry in leaderboard:
            self.assertNotIn("first_name", entry["user"])
            self.assertNotIn("email", entry["user"])

    def test_weekly_leaderboard_excludes_old_xp(self):
        """Weekly leaderboard should only count XP from the last 7 days."""
        from rest_framework.test import APIRequestFactory, force_authenticate
        from api.gamification.leaderboard_view import LeaderboardView

        factory = APIRequestFactory()
        request = factory.get("/gamification/leaderboard/", {"period": "weekly"})
        force_authenticate(request, user=self.user_a)

        view = LeaderboardView.as_view()
        response = view(request)

        self.assertEqual(response.status_code, 200)
        leaderboard = response.data["leaderboard"]

        xp_values = {entry["user"]["display_name"]: entry["total_xp"] for entry in leaderboard}
        self.assertEqual(xp_values.get("Alice"), 200)
        self.assertEqual(xp_values.get("Bob"), 100)

    def test_weekly_leaderboard_ranking_order(self):
        """Weekly leaderboard should rank Alice above Bob (200 > 100 in last 7 days)."""
        from rest_framework.test import APIRequestFactory, force_authenticate
        from api.gamification.leaderboard_view import LeaderboardView

        factory = APIRequestFactory()
        request = factory.get("/gamification/leaderboard/", {"period": "weekly"})
        force_authenticate(request, user=self.user_a)

        view = LeaderboardView.as_view()
        response = view(request)

        leaderboard = response.data["leaderboard"]
        self.assertEqual(leaderboard[0]["user"]["display_name"], "Alice")
        self.assertEqual(leaderboard[1]["user"]["display_name"], "Bob")


class NotificationEngineEmailTest(TestCase):
    """Verify _send_email calls the background task with correct kwargs."""

    def test_send_email_kwargs_match_task_signature(self):
        """Ensure kwargs (subject, html_body, recipient_list) match tasks.py signature."""
        from api.core.engines.notifications import NotificationEngine

        engine = NotificationEngine()
        user = MagicMock()
        user.email = 'notify@example.com'

        with patch('api.core.tasks.send_email_in_background') as mock_task:
            mock_task.delay = MagicMock()
            engine._send_email(user, 'Welcome!', '<h1>Hello</h1>')
            mock_task.delay.assert_called_once_with(
                subject='Welcome!',
                html_body='<h1>Hello</h1>',
                recipient_list=['notify@example.com'],
                category='',
            )


class CareerEngineSkillProfileTest(TestCase):
    """Test that course.completed creates/updates UserSkillProfile via CareerEngine."""

    def setUp(self):
        self.user = User.objects.create_user(
            email="career@example.com",
            password="testpass123",
            first_name="Career",
            last_name="Tester",
        )
        from api.users.models import UserProfile
        UserProfile.objects.get_or_create(user=self.user)

        from api.courses.models import CourseCategory, Course
        category = CourseCategory.objects.create(name="Dev", slug="dev-career")
        self.course = Course.objects.create(
            title="Python Basics",
            slug="python-basics-career",
            category=category,
            instructor=self.user,
            status="published",
            duration_hours=10,
        )

    def test_course_completed_creates_skill_profile(self):
        from api.careers.models import UserSkillProfile
        from api.core.engines.career import career_engine

        career_engine.setup()
        self.addCleanup(EventBus.clear)

        EventBus.emit(
            "course.completed",
            user=self.user,
            course=self.course,
        )

        profile = UserSkillProfile.objects.filter(user=self.user).first()
        self.assertIsNotNone(profile)
        self.assertIn("Dev", profile.skills)

    def test_career_engine_handler_does_not_raise(self):
        """CareerEngine handlers must never propagate exceptions."""
        from api.core.engines.career import career_engine

        career_engine.setup()
        self.addCleanup(EventBus.clear)

        EventBus.emit(
            "course.completed",
            user=None,
            course=None,
        )


class AICoachRemedialGuidanceTest(TestCase):
    """Test that assessment.failed creates a CoachSession via AICoachEngine."""

    def setUp(self):
        self.user = User.objects.create_user(
            email="coach@example.com",
            password="testpass123",
            first_name="Coach",
            last_name="Tester",
        )
        from api.users.models import UserProfile
        UserProfile.objects.get_or_create(user=self.user)

        from api.courses.models import CourseCategory, Course
        category = CourseCategory.objects.create(name="Test", slug="test-cat-coach")
        self.course = Course.objects.create(
            title="Coach Test Course",
            slug="coach-test-course",
            category=category,
            instructor=self.user,
            status="published",
            duration_hours=5,
        )

    @patch("services.ai_service.get_ai_service")
    def test_assessment_failed_creates_coach_session(self, mock_get_ai):
        from api.ai_coach.models import CoachSession
        from api.core.engines.ai_coach import ai_coach_engine

        mock_service = MagicMock()
        mock_service.generate_text.return_value = "Review chapter 3 on loops."
        mock_get_ai.return_value = mock_service

        ai_coach_engine.setup()
        self.addCleanup(EventBus.clear)

        EventBus.emit(
            "assessment.failed",
            user=self.user,
            course=self.course,
        )

        session = CoachSession.objects.filter(user=self.user, session_type="assessment").first()
        self.assertIsNotNone(session)
        self.assertEqual(session.course, self.course)
        self.assertEqual(session.message_count, 1)
        self.assertIn("Review chapter 3", session.messages[0]["content"])

    def test_remedial_guidance_handles_missing_ai_service(self):
        """Handler must not raise even if AI service import fails."""
        from api.core.engines.ai_coach import ai_coach_engine

        ai_coach_engine.setup()
        self.addCleanup(EventBus.clear)

        with patch("services.ai_service.get_ai_service", side_effect=Exception("AI unavailable")):
            EventBus.emit(
                "assessment.failed",
                user=self.user,
                course=self.course,
            )


class NudgeGeneratorInsightTest(TestCase):
    """Test that NudgeGenerator creates AIInsight rows alongside nudges."""

    def setUp(self):
        self.user = User.objects.create_user(
            email="nudge@example.com",
            password="testpass123",
            first_name="Nudge",
            last_name="Tester",
        )
        from api.users.models import UserProfile
        self.profile, _ = UserProfile.objects.get_or_create(user=self.user)

    def test_burnout_nudge_creates_insight(self):
        from api.ai_coach.models import AIInsight, UserLearningPattern
        from api.ai_coach.nudge_generator import NudgeGenerator

        pattern, _ = UserLearningPattern.objects.get_or_create(user=self.user)
        pattern.burnout_risk = True
        pattern.save()

        gen = NudgeGenerator(self.user)
        nudges = gen._burnout_nudge()

        self.assertTrue(len(nudges) > 0)
        insight = AIInsight.objects.filter(user=self.user, insight_type="recommendation").first()
        self.assertIsNotNone(insight)
        self.assertEqual(insight.title, "Burnout Risk Detected")

    def test_achievement_close_nudge_creates_milestone_insight(self):
        from api.ai_coach.models import AIInsight

        self.profile.current_level = 2
        self.profile.total_xp = 1700
        self.profile.save()

        from api.ai_coach.nudge_generator import NudgeGenerator
        gen = NudgeGenerator(self.user)
        nudges = gen._achievement_close_nudge()

        self.assertTrue(len(nudges) > 0)
        insight = AIInsight.objects.filter(user=self.user, insight_type="milestone").first()
        self.assertIsNotNone(insight)
        self.assertIn("Level 3", insight.title)

    def test_insight_deduplication_within_24h(self):
        from api.ai_coach.models import AIInsight, UserLearningPattern
        from api.ai_coach.nudge_generator import NudgeGenerator

        pattern, _ = UserLearningPattern.objects.get_or_create(user=self.user)
        pattern.burnout_risk = True
        pattern.save()

        gen = NudgeGenerator(self.user)
        gen._burnout_nudge()
        count_1 = AIInsight.objects.filter(user=self.user, title="Burnout Risk Detected").count()

        from api.ai_coach.models import SmartNudge
        SmartNudge.objects.filter(user=self.user, nudge_type="break_reminder").delete()

        gen._burnout_nudge()
        count_2 = AIInsight.objects.filter(user=self.user, title="Burnout Risk Detected").count()

        self.assertEqual(count_1, 1)
        self.assertEqual(count_2, 1)

    def test_create_insight_never_raises(self):
        from api.ai_coach.nudge_generator import NudgeGenerator

        gen = NudgeGenerator(self.user)
        with patch("api.ai_coach.nudge_generator.AIInsight.objects") as mock_objects:
            mock_objects.filter.return_value.exists.side_effect = Exception("DB error")
            gen._create_insight(
                insight_type="recommendation",
                title="Test",
                description="Test desc",
                confidence=50,
            )
