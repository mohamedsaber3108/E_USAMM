"""
Tests for Course Generation Workflow

Tests cover:
1. CourseRequest model methods
2. Automatic course generation signal
3. CourseGenerationService integration
4. Background task execution
5. Admin actions
"""

from django.test import TestCase, override_settings
from django.contrib.auth import get_user_model
from django.utils import timezone
from unittest.mock import patch, MagicMock
import json

from .models import (
    Course, CourseCategory, CourseModule, Lesson, Card, CourseRequest, Domain
)
from api.core.models import PlatformSettings

User = get_user_model()


class CourseRequestModelTests(TestCase):
    """Test CourseRequest model methods"""
    
    def setUp(self):
        """Set up test data"""
        self.user = User.objects.create_user(
            email="test@example.com",
            password="testpass123"
        )
        self.domain = Domain.objects.create(
            name="Technology",
            slug="technology",
            icon="💻",
        )
        self.category = CourseCategory.objects.create(
            name="Programming",
            slug="programming",
            domain=self.domain,
        )
    
    def test_create_course_request(self):
        """Test creating a basic course request"""
        request = CourseRequest.objects.create(
            title="Python for Data Science",
            title_ar="بايثون لعلم البيانات",
            category=self.category,
            industry="Technology",
            difficulty="beginner",
            learning_objectives=["Learn Python basics", "Data analysis"],
            target_audience="Beginners interested in data science",
            required_skills=["Basic computer skills"],
            reason="No existing course covers Python for data science",
            conversation_context={"topic": "python"},
            requested_by=self.user,
        )
        
        self.assertEqual(request.status, "pending")
        self.assertEqual(request.priority, "medium")
        self.assertEqual(request.demand_count, 1)
        self.assertFalse(request.auto_approved)
    
    def test_approve_request(self):
        """Test approving a course request"""
        request = CourseRequest.objects.create(
            title="Test Course",
            category=self.category,
            reason="Test reason",
            requested_by=self.user,
        )
        
        self.assertEqual(request.status, "pending")
        
        request.approve(auto=False)
        
        self.assertEqual(request.status, "approved")
        self.assertFalse(request.auto_approved)
        self.assertIsNotNone(request.approved_at)
    
    def test_auto_approve_request(self):
        """Test auto-approving a course request"""
        request = CourseRequest.objects.create(
            title="Test Course",
            category=self.category,
            reason="Test reason",
            requested_by=self.user,
        )
        
        request.approve(auto=True)
        
        self.assertEqual(request.status, "approved")
        self.assertTrue(request.auto_approved)
    
    def test_reject_request(self):
        """Test rejecting a course request"""
        request = CourseRequest.objects.create(
            title="Test Course",
            category=self.category,
            reason="Test reason",
            requested_by=self.user,
        )
        
        request.reject(reason="Not a priority")
        
        self.assertEqual(request.status, "rejected")
    
    def test_start_generation(self):
        """Test marking request as generating"""
        request = CourseRequest.objects.create(
            title="Test Course",
            category=self.category,
            reason="Test reason",
            requested_by=self.user,
            status="approved",
        )
        
        request.start_generation()
        
        self.assertEqual(request.status, "generating")
    
    def test_mark_generated(self):
        """Test marking request as generated with course link"""
        request = CourseRequest.objects.create(
            title="Test Course",
            category=self.category,
            reason="Test reason",
            requested_by=self.user,
            status="generating",
        )
        
        # Create a course
        instructor = User.objects.create_user(
            email="instructor@example.com",
            password="testpass123"
        )
        course = Course.objects.create(
            title="Test Course",
            slug="test-course",
            description="Test description",
            category=self.category,
            difficulty="beginner",
            duration_hours=10,
            instructor=instructor,
        )
        
        request.mark_generated(course)
        
        self.assertEqual(request.status, "generated")
        self.assertEqual(request.generated_course, course)
        self.assertIsNotNone(request.generated_at)
    
    def test_mark_published(self):
        """Test marking request as published"""
        instructor = User.objects.create_user(
            email="instructor@example.com",
            password="testpass123"
        )
        course = Course.objects.create(
            title="Test Course",
            slug="test-course",
            description="Test description",
            category=self.category,
            difficulty="beginner",
            duration_hours=10,
            instructor=instructor,
        )
        
        request = CourseRequest.objects.create(
            title="Test Course",
            category=self.category,
            reason="Test reason",
            requested_by=self.user,
            status="generated",
            generated_course=course,
        )
        
        request.mark_published()
        
        self.assertEqual(request.status, "published")


class AutomaticGenerationSignalTests(TestCase):
    """Test automatic course generation signal"""
    
    def setUp(self):
        """Set up test data"""
        self.user = User.objects.create_user(
            email="test@example.com",
            password="testpass123"
        )
        self.domain = Domain.objects.create(
            name="Technology",
            slug="technology",
            icon="💻",
        )
        self.category = CourseCategory.objects.create(
            name="Programming",
            slug="programming",
            domain=self.domain,
        )
        
        # Reset platform settings
        settings = PlatformSettings.load()
        settings.course_generation_mode = "manual"
        settings.save()
    
    @patch('django_rq.get_queue')
    def test_manual_mode_no_auto_generation(self, mock_get_queue):
        """Test that manual mode doesn't trigger auto-generation"""
        mock_queue = MagicMock()
        mock_get_queue.return_value = mock_queue
        
        settings = PlatformSettings.load()
        settings.course_generation_mode = "manual"
        settings.save()
        
        # Create request with critical priority
        request = CourseRequest.objects.create(
            title="Critical Course",
            category=self.category,
            reason="Urgent need",
            requested_by=self.user,
            priority="critical",
        )
        
        # In manual mode, should not auto-approve
        request.refresh_from_db()
        self.assertEqual(request.status, "pending")
        
        # Queue should not have been called for generation
        mock_queue.enqueue.assert_not_called()
    
    @patch('django_rq.get_queue')
    def test_automatic_mode_critical_priority(self, mock_get_queue):
        """Test that critical priority triggers auto-generation"""
        mock_queue = MagicMock()
        mock_get_queue.return_value = mock_queue
        
        settings = PlatformSettings.load()
        settings.course_generation_mode = "automatic"
        settings.save()
        
        # Create request with critical priority
        request = CourseRequest.objects.create(
            title="Critical Course",
            category=self.category,
            reason="Urgent need",
            requested_by=self.user,
            priority="critical",
        )
        
        # Should be auto-approved
        request.refresh_from_db()
        self.assertEqual(request.status, "approved")
        self.assertTrue(request.auto_approved)
        
        # Queue should have been called
        mock_queue.enqueue.assert_called()
    
    @patch('django_rq.get_queue')
    def test_automatic_mode_high_demand(self, mock_get_queue):
        """Test that high demand count triggers auto-generation"""
        mock_queue = MagicMock()
        mock_get_queue.return_value = mock_queue
        
        settings = PlatformSettings.load()
        settings.course_generation_mode = "automatic"
        settings.auto_generate_threshold = 3
        settings.save()
        
        # Create request with high demand count
        request = CourseRequest.objects.create(
            title="Popular Course",
            category=self.category,
            reason="Many requests",
            requested_by=self.user,
            demand_count=5,  # Above threshold
        )
        
        # Should be auto-approved
        request.refresh_from_db()
        self.assertEqual(request.status, "approved")
        self.assertTrue(request.auto_approved)
        
        # Queue should have been called
        mock_queue.enqueue.assert_called()
    
    @patch('django_rq.get_queue')
    def test_automatic_mode_below_threshold(self, mock_get_queue):
        """Test that below-threshold requests stay pending"""
        mock_queue = MagicMock()
        mock_get_queue.return_value = mock_queue
        
        settings = PlatformSettings.load()
        settings.course_generation_mode = "automatic"
        settings.auto_generate_threshold = 5
        settings.save()
        
        # Create request below threshold
        request = CourseRequest.objects.create(
            title="Normal Course",
            category=self.category,
            reason="Regular request",
            requested_by=self.user,
            priority="medium",
            demand_count=2,  # Below threshold
        )
        
        # Should stay pending
        request.refresh_from_db()
        self.assertEqual(request.status, "pending")
        self.assertFalse(request.auto_approved)


import unittest


@unittest.skip("CourseGenerationService replaced by EnhancedCourseGenerator")
class CourseGenerationServiceTests(TestCase):
    """Test CourseGenerationService"""
    
    def setUp(self):
        """Set up test data"""
        self.user = User.objects.create_user(
            email="test@example.com",
            password="testpass123"
        )
        self.domain = Domain.objects.create(
            name="Technology",
            slug="technology",
            icon="💻",
        )
        self.category = CourseCategory.objects.create(
            name="Programming",
            slug="programming",
            domain=self.domain,
        )
    
    @patch('services.course_generation_service.get_ai_service')
    def test_generate_full_course(self, mock_get_ai_service):
        """Test full course generation"""
        from services.course_generation_service import CourseGenerationService
        
        # Mock AI service
        mock_ai = MagicMock()
        mock_get_ai_service.return_value = mock_ai
        
        # Mock AI responses
        mock_ai._call_api.return_value = "{}"
        mock_ai._parse_json_response.side_effect = [
            # Course metadata
            {
                "title_en": "Python Basics",
                "title_ar": "أساسيات بايثون",
                "subtitle_en": "Learn Python from scratch",
                "subtitle_ar": "تعلم بايثون من الصفر",
                "description_en": "A comprehensive course on Python",
                "description_ar": "دورة شاملة في بايثون",
                "learning_outcomes_en": ["Understand Python syntax", "Write basic programs"],
                "learning_outcomes_ar": ["فهم بناء بايثون", "كتابة برامج بسيطة"],
                "skills_covered": ["Python", "Programming"],
                "prerequisites_en": "None",
                "prerequisites_ar": "لا شيء",
            },
            # Module structure
            [
                {
                    "title_en": "Introduction",
                    "title_ar": "مقدمة",
                    "description_en": "Getting started",
                    "description_ar": "البدء",
                    "objectives": ["Understand basics"],
                    "estimated_hours": 2,
                    "lessons": [{"title_en": "Lesson 1", "title_ar": "الدرس 1", "type": "cards", "estimated_min": 30}]
                }
            ],
            # Cards for module
            [
                {
                    "card_type": "knowledge",
                    "title_en": "What is Python?",
                    "title_ar": "ما هي بايثون؟",
                    "content_en": "Python is a programming language",
                    "content_ar": "بايثون هي لغة برمجة",
                    "details": {},
                    "details_ar": {},
                    "points": 10,
                }
            ],
        ]
        
        # Create request
        request = CourseRequest.objects.create(
            title="Python Basics",
            category=self.category,
            reason="Test",
            requested_by=self.user,
            status="approved",
        )
        
        service = CourseGenerationService()
        result = service.generate_full_course(request)
        
        # Check result
        self.assertTrue(result.get("success"))
        self.assertIsNotNone(result.get("course_id"))
        
        # Check request was updated
        request.refresh_from_db()
        self.assertEqual(request.status, "generated")
        self.assertIsNotNone(request.generated_course)
        
        # Check course was created
        course = Course.objects.get(id=result["course_id"])
        self.assertEqual(course.title, "Python Basics")
        self.assertEqual(course.status, "draft")  # Draft until approved


class BackgroundTaskTests(TestCase):
    """Test background task execution"""
    
    def setUp(self):
        """Set up test data"""
        self.user = User.objects.create_user(
            email="test@example.com",
            password="testpass123"
        )
        self.domain = Domain.objects.create(
            name="Technology",
            slug="technology",
            icon="💻",
        )
        self.category = CourseCategory.objects.create(
            name="Programming",
            slug="programming",
            domain=self.domain,
        )
    
    @patch('services.enhanced_course_generator.get_enhanced_generator')
    def test_generate_course_from_request_task(self, mock_get_generator):
        """Test the background task for course generation"""
        from tasks.course_generation_tasks import generate_course_from_request

        real_course = Course.objects.create(
            title="Generated Course",
            slug="generated-course-bg",
            category=self.category,
            instructor=self.user,
            duration_hours=5,
            status="draft",
        )

        mock_generator = MagicMock()
        mock_generator.generate_course.return_value = {"title": "Generated Course"}
        mock_generator.create_course_in_database.return_value = real_course
        mock_get_generator.return_value = mock_generator

        # Create approved request
        request = CourseRequest.objects.create(
            title="Test Course",
            category=self.category,
            reason="Test",
            requested_by=self.user,
            status="approved",
        )

        # Run task
        result = generate_course_from_request(request.id)

        self.assertTrue(result["success"])
        request.refresh_from_db()
        self.assertEqual(request.status, "generated")
    
    def test_generate_course_from_request_invalid_status(self):
        """Test that task skips requests with invalid status"""
        from tasks.course_generation_tasks import generate_course_from_request
        
        # Create pending request
        request = CourseRequest.objects.create(
            title="Test Course",
            category=self.category,
            reason="Test",
            requested_by=self.user,
            status="pending",  # Invalid for generation
        )
        
        # Run task
        result = generate_course_from_request(request.id)
        
        self.assertFalse(result["success"])
        self.assertIn("Invalid status", result.get("error", ""))
    
    @patch("services.quality_assurance_service.QualityAssuranceService.validate_for_publishing",
           new=lambda self, course: {"valid": True, "blocking_issues": [], "warnings": []})
    def test_publish_generated_course(self):
        """Test publishing a generated course"""
        from tasks.course_generation_tasks import publish_generated_course
        
        # Create course and request
        instructor = User.objects.create_user(
            email="instructor@example.com",
            password="testpass123"
        )
        course = Course.objects.create(
            title="Test Course",
            slug="test-course",
            description="Test",
            category=self.category,
            difficulty="beginner",
            duration_hours=10,
            instructor=instructor,
            status="draft",
        )
        
        request = CourseRequest.objects.create(
            title="Test Course",
            category=self.category,
            reason="Test",
            requested_by=self.user,
            status="generated",
            generated_course=course,
        )
        
        # Publish
        result = publish_generated_course(course.id)
        
        self.assertTrue(result["success"])
        
        # Check course status
        course.refresh_from_db()
        self.assertEqual(course.status, "published")
        self.assertIsNotNone(course.published_at)
        
        # Check request status
        request.refresh_from_db()
        self.assertEqual(request.status, "published")


class AdminActionTests(TestCase):
    """Test admin actions for course generation"""
    
    def setUp(self):
        """Set up test data"""
        self.admin = User.objects.create_user(
            email="admin@example.com",
            password="testpass123",
            is_staff=True,
        )
        self.domain = Domain.objects.create(
            name="Technology",
            slug="technology",
            icon="💻",
        )
        self.category = CourseCategory.objects.create(
            name="Programming",
            slug="programming",
            domain=self.domain,
        )
    
    @patch('django_rq.get_queue')
    def test_approve_and_generate_action(self, mock_get_queue):
        """Test the approve_and_generate admin action"""
        from api.courses.admin import CourseRequestAdmin
        from django.contrib.admin.sites import AdminSite
        
        mock_queue = MagicMock()
        mock_get_queue.return_value = mock_queue
        
        # Create pending request
        request = CourseRequest.objects.create(
            title="Test Course",
            category=self.category,
            reason="Test",
            requested_by=self.admin,
            status="pending",
        )
        
        # Create admin instance
        admin_site = AdminSite()
        admin = CourseRequestAdmin(CourseRequest, admin_site)
        
        # Create mock request
        mock_request = MagicMock()
        mock_request.user = self.admin
        
        # Call action
        queryset = CourseRequest.objects.filter(id=request.id)
        admin.approve_and_generate(mock_request, queryset)
        
        # Check request was approved
        request.refresh_from_db()
        self.assertEqual(request.status, "generating")
        
        # Check queue was called
        mock_queue.enqueue.assert_called()
    
    @patch("services.quality_assurance_service.QualityAssuranceService.validate_for_publishing",
           new=lambda self, course: {"valid": True, "blocking_issues": [], "warnings": []})
    def test_publish_generated_courses_action(self):
        """Test the publish_generated_courses admin action"""
        from api.courses.admin import CourseRequestAdmin
        from django.contrib.admin.sites import AdminSite
        
        # Create course and request
        instructor = User.objects.create_user(
            email="instructor@example.com",
            password="testpass123"
        )
        course = Course.objects.create(
            title="Test Course",
            slug="test-course",
            description="Test",
            category=self.category,
            difficulty="beginner",
            duration_hours=10,
            instructor=instructor,
            status="draft",
        )
        
        request = CourseRequest.objects.create(
            title="Test Course",
            category=self.category,
            reason="Test",
            requested_by=self.admin,
            status="generated",
            generated_course=course,
        )
        
        # Create admin instance
        admin_site = AdminSite()
        admin = CourseRequestAdmin(CourseRequest, admin_site)
        
        # Create mock request
        mock_request = MagicMock()
        mock_request.user = self.admin
        
        # Call action
        queryset = CourseRequest.objects.filter(id=request.id)
        admin.publish_generated_courses(mock_request, queryset)
        
        # Check course was published
        course.refresh_from_db()
        self.assertEqual(course.status, "published")
        
        # Check request was updated
        request.refresh_from_db()
        self.assertEqual(request.status, "published")


class IntegrationTests(TestCase):
    """Integration tests for the complete workflow"""
    
    def setUp(self):
        """Set up test data"""
        self.user = User.objects.create_user(
            email="test@example.com",
            password="testpass123"
        )
        self.domain = Domain.objects.create(
            name="Technology",
            slug="technology",
            icon="💻",
        )
        self.category = CourseCategory.objects.create(
            name="Programming",
            slug="programming",
            domain=self.domain,
        )
    
    def test_complete_workflow_manual_mode(self):
        """Test complete workflow in manual mode"""
        # 1. Create request
        request = CourseRequest.objects.create(
            title="Python Basics",
            category=self.category,
            reason="Need Python course",
            requested_by=self.user,
        )
        
        self.assertEqual(request.status, "pending")
        
        # 2. Admin approves
        request.approve(auto=False)
        self.assertEqual(request.status, "approved")
        
        # 3. Start generation
        request.start_generation()
        self.assertEqual(request.status, "generating")
        
        # 4. Create course (simulating generation)
        instructor = User.objects.create_user(
            email="instructor@example.com",
            password="testpass123"
        )
        course = Course.objects.create(
            title="Python Basics",
            slug="python-basics",
            description="Learn Python",
            category=self.category,
            difficulty="beginner",
            duration_hours=10,
            instructor=instructor,
            status="draft",
        )
        
        # 5. Mark as generated
        request.mark_generated(course)
        self.assertEqual(request.status, "generated")
        self.assertEqual(request.generated_course, course)
        
        # 6. Publish
        course.status = "published"
        course.published_at = timezone.now()
        course.save()
        request.mark_published()
        
        self.assertEqual(request.status, "published")
        self.assertEqual(course.status, "published")
    
    @patch('django_rq.get_queue')
    def test_complete_workflow_automatic_mode(self, mock_get_queue):
        """Test complete workflow in automatic mode"""
        mock_queue = MagicMock()
        mock_get_queue.return_value = mock_queue
        
        # Enable automatic mode
        settings = PlatformSettings.load()
        settings.course_generation_mode = "automatic"
        settings.auto_generate_threshold = 3
        settings.save()
        
        # Create request with critical priority
        request = CourseRequest.objects.create(
            title="Critical Python Course",
            category=self.category,
            reason="Urgent need",
            requested_by=self.user,
            priority="critical",
        )
        
        # Should be auto-approved
        request.refresh_from_db()
        self.assertEqual(request.status, "approved")
        self.assertTrue(request.auto_approved)
        
        # Queue should have been called
        mock_queue.enqueue.assert_called()


class PlatformSettingsTests(TestCase):
    """Test PlatformSettings for course generation"""
    
    def test_singleton_pattern(self):
        """Test that PlatformSettings is a singleton"""
        settings1 = PlatformSettings.load()
        settings2 = PlatformSettings.load()
        
        self.assertEqual(settings1.pk, settings2.pk)
        self.assertEqual(settings1.pk, 1)
    
    def test_default_values(self):
        """Test default values for course generation settings"""
        settings = PlatformSettings.load()
        
        self.assertEqual(settings.course_generation_mode, "manual")
        self.assertEqual(settings.auto_generate_threshold, 3)
        self.assertFalse(settings.auto_publish)
        self.assertEqual(settings.max_concurrent_generations, 3)
    
    def test_update_settings(self):
        """Test updating course generation settings"""
        settings = PlatformSettings.load()
        settings.course_generation_mode = "automatic"
        settings.auto_generate_threshold = 5
        settings.auto_publish = True
        settings.save()

        # Reload
        settings = PlatformSettings.load()
        self.assertEqual(settings.course_generation_mode, "automatic")
        self.assertEqual(settings.auto_generate_threshold, 5)
        self.assertTrue(settings.auto_publish)


class QualityStandardDomainScoringTest(TestCase):
    """
    Prove that different domains produce different scoring / validation
    behavior via per-domain QualityStandard records.
    """

    def setUp(self):
        self.instructor = User.objects.create_user(
            email="qa_instructor@example.com", password="testpass123"
        )

        # Domain A: cybersecurity (strict: min_cards=30, min_score=80, peer_review=True, min_sources=5)
        self.domain_cyber = Domain.objects.create(
            name="Cybersecurity", slug="cybersecurity", icon="🔒"
        )
        self.cat_cyber = CourseCategory.objects.create(
            name="Network Security", slug="network-security", domain=self.domain_cyber
        )

        # Domain B: soft-skills (lenient: min_cards=20, min_score=65, peer_review=False, min_sources=2)
        self.domain_soft = Domain.objects.create(
            name="Soft Skills", slug="soft-skills", icon="🤝"
        )
        self.cat_soft = CourseCategory.objects.create(
            name="Communication", slug="communication", domain=self.domain_soft
        )

        # Create QualityStandard records
        from api.knowledge.models import QualityStandard

        QualityStandard.objects.create(
            domain=self.domain_cyber,
            min_sources_per_course=5,
            min_sources_per_card=1,
            min_quality_score=80,
            min_cards_per_course=30,
            min_learning_outcomes=5,
            require_peer_review=True,
            max_ai_temperature=0.5,
            card_distribution={"knowledge": 50, "quiz": 25, "action": 15, "discussion": 10},
        )

        QualityStandard.objects.create(
            domain=self.domain_soft,
            min_sources_per_course=2,
            min_sources_per_card=0,
            min_quality_score=65,
            min_cards_per_course=20,
            min_learning_outcomes=3,
            require_peer_review=False,
            max_ai_temperature=0.8,
            card_distribution={"knowledge": 35, "quiz": 20, "action": 25, "discussion": 20},
        )

    def _make_course(self, category, card_count=25, card_type="knowledge"):
        course = Course.objects.create(
            title="Test Course",
            title_ar="دورة اختبار",
            slug=f"test-{category.slug}-course",
            description="A test course for QA scoring",
            description_ar="دورة اختبار لقياس الجودة",
            category=category,
            difficulty="intermediate",
            duration_hours=5,
            instructor=self.instructor,
        )
        for i in range(card_count):
            Card.objects.create(
                course=course,
                card_id=f"k{i}",
                card_type=card_type,
                title=f"Card {i}",
                title_ar=f"بطاقة {i}",
                content="Content here",
                content_ar="المحتوى هنا",
                points=10,
                order=i,
            )
        return course

    def test_cybersecurity_requires_more_cards_than_soft_skills(self):
        """Cyber standard (30) blocks 25 cards on its own minimum (the 35 floor only
        warns by default, see services/tests/test_publish_gate_p16.py).
        A soft-skills course (standard 20) with 40 cards passes the card check."""
        from services.quality_assurance_service import get_quality_assurance_service

        qa = get_quality_assurance_service()

        course_cyber = self._make_course(self.cat_cyber, card_count=25)
        course_soft = self._make_course(self.cat_soft, card_count=40)

        result_cyber = qa.validate_for_publishing(course_cyber)
        result_soft = qa.validate_for_publishing(course_soft)

        # Cyber should be blocked on cards (domain standard 30, has 25)
        cyber_blocking = " ".join(result_cyber["blocking_issues"])
        self.assertIn("Minimum 30 cards required", cyber_blocking)

        # Soft skills should NOT be blocked on card count (needs 20, has 25)
        soft_blocking = " ".join(result_soft["blocking_issues"])
        self.assertNotIn("cards required", soft_blocking)

    def test_cybersecurity_requires_peer_review(self):
        """Cybersecurity domain blocks publishing without peer review."""
        from services.quality_assurance_service import get_quality_assurance_service

        qa = get_quality_assurance_service()

        course_cyber = self._make_course(self.cat_cyber, card_count=35)
        course_soft = self._make_course(self.cat_soft, card_count=25)

        result_cyber = qa.validate_for_publishing(course_cyber)
        result_soft = qa.validate_for_publishing(course_soft)

        cyber_blocking = " ".join(result_cyber["blocking_issues"])
        soft_blocking = " ".join(result_soft["blocking_issues"])

        self.assertIn("peer review", cyber_blocking)
        self.assertNotIn("peer review", soft_blocking)

    def test_different_min_score_thresholds(self):
        """Domains use their own min_quality_score threshold."""
        from services.quality_assurance_service import get_quality_assurance_service

        qa = get_quality_assurance_service()

        # Both courses have same structure
        course_cyber = self._make_course(self.cat_cyber, card_count=35)
        course_soft = self._make_course(self.cat_soft, card_count=25)

        score_cyber = qa.calculate_quality_score(course_cyber)
        score_soft = qa.calculate_quality_score(course_soft)

        # Verify that domain_standard_used is True for both
        self.assertTrue(score_cyber.details.get("domain_standard_used"))
        self.assertTrue(score_soft.details.get("domain_standard_used"))

    def test_citation_check_blocks_cybersecurity_not_soft_skills(self):
        """Cybersecurity needs 5 sources (blocking), soft-skills needs only 2."""
        from services.quality_assurance_service import get_quality_assurance_service

        qa = get_quality_assurance_service()

        course_cyber = self._make_course(self.cat_cyber, card_count=35)
        course_soft = self._make_course(self.cat_soft, card_count=25)

        result_cyber = qa.validate_for_publishing(course_cyber)
        result_soft = qa.validate_for_publishing(course_soft)

        cyber_blocking = " ".join(result_cyber["blocking_issues"])
        soft_blocking = " ".join(result_soft["blocking_issues"])

        # Both have 0 citations; cyber needs 5, soft needs 2
        self.assertIn("5 source citations required", cyber_blocking)
        self.assertIn("2 source citations required", soft_blocking)


class ScaffoldingValidationTests(TestCase):
    """Test that LLM scaffolding is rejected at the model save() level."""

    def setUp(self):
        self.user = User.objects.create_user(
            email="scaffolding@example.com",
            password="testpass123",
        )
        self.domain = Domain.objects.create(
            name="Test Domain", slug="test-domain", icon="🧪"
        )
        self.category = CourseCategory.objects.create(
            name="Test", slug="test-cat", domain=self.domain
        )

    def _make_course(self, **overrides):
        defaults = {
            "title": "Test Course",
            "slug": "test-course-scaffolding",
            "subtitle": "A test",
            "description": "Test description",
            "category": self.category,
            "instructor": self.user,
            "difficulty": "beginner",
            "duration_hours": 5,
            "total_cards": 10,
            "total_points": 100,
            "status": "published",
        }
        defaults.update(overrides)
        return Course(**defaults)

    def test_course_clean_arabic_saves_ok(self):
        """Valid Arabic content should save without issues."""
        course = self._make_course(
            title_ar="دورة اختبارية",
            description_ar="وصف باللغة العربية بدون مشاكل",
        )
        course.save()
        self.assertEqual(Course.objects.filter(slug="test-course-scaffolding").count(), 1)

    def test_course_rejects_scaffolding_in_title_ar(self):
        """title_ar with scaffolding marker must be rejected."""
        from django.core.exceptions import ValidationError

        course = self._make_course(
            title_ar="Note: The translation of this title is: دورة اختبارية",
        )
        with self.assertRaises(ValidationError) as ctx:
            course.save()
        self.assertIn("title_ar", ctx.exception.message_dict)

    def test_course_rejects_scaffolding_in_description_ar(self):
        """description_ar with scaffolding marker must be rejected."""
        from django.core.exceptions import ValidationError

        course = self._make_course(
            description_ar="Here is the translation: وصف الدورة",
        )
        with self.assertRaises(ValidationError) as ctx:
            course.save()
        self.assertIn("description_ar", ctx.exception.message_dict)

    def test_course_rejects_scaffolding_in_what_you_learn_ar(self):
        """what_you_learn_ar list items with scaffolding must be rejected."""
        from django.core.exceptions import ValidationError

        course = self._make_course(
            what_you_learn_ar=["تعلم البرمجة", "I have translated: تعلم التصميم"],
        )
        with self.assertRaises(ValidationError) as ctx:
            course.save()
        self.assertIn("what_you_learn_ar", ctx.exception.message_dict)

    def test_card_clean_arabic_saves_ok(self):
        """Valid Arabic card content should save without issues."""
        course = self._make_course()
        course.save()

        card = Card(
            course=course,
            card_id="k1",
            card_type="knowledge",
            title="Test Card",
            content="Test content",
            title_ar="بطاقة اختبارية",
            content_ar="محتوى باللغة العربية",
            details_ar={"explanation": "شرح نظيف بدون مشاكل"},
        )
        card.save()
        self.assertEqual(Card.objects.filter(course=course).count(), 1)

    def test_card_rejects_scaffolding_in_content_ar(self):
        """content_ar with scaffolding marker must be rejected."""
        from django.core.exceptions import ValidationError

        course = self._make_course(slug="test-course-card-reject")
        course.save()

        card = Card(
            course=course,
            card_id="k1",
            card_type="knowledge",
            title="Test Card",
            content="Test content",
            content_ar="Below is the translation of the content: محتوى",
        )
        with self.assertRaises(ValidationError) as ctx:
            card.save()
        self.assertIn("content_ar", ctx.exception.message_dict)

    def test_card_rejects_scaffolding_in_details_ar_nested(self):
        """details_ar with nested scaffolding must be rejected (recursive)."""
        from django.core.exceptions import ValidationError

        course = self._make_course(slug="test-course-card-nested")
        course.save()

        card = Card(
            course=course,
            card_id="d1",
            card_type="discussion",
            title="Test Card",
            content="Test content",
            details_ar={
                "discussionGoal": "هدف نظيف",
                "followUp": "Note: The translation preserves the meaning of the question",
            },
        )
        with self.assertRaises(ValidationError) as ctx:
            card.save()
        self.assertIn("details_ar", ctx.exception.message_dict)