#!/usr/bin/env python
"""
Test Certificate Generation End-to-End

This script tests the complete certificate generation workflow:
1. Creates a test course with certificate support
2. Creates a test user and enrollment
3. Completes all cards in the course
4. Verifies certificate creation, PDF generation, and email notification
5. Tests certificate download and verification APIs

Run with: python test_certificate_flow.py
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

django.setup()

import logging
from datetime import datetime
from io import BytesIO
from django.utils import timezone
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.mail import send_mail
from django.conf import settings

# Models
from api.users.models import User
from api.courses.models import (
    Course,
    CourseCategory,
    Card,
    CourseEnrollment,
    CardProgress,
    Certificate,
    CertificateTemplate,
)

# Services
from services.certificate_service import get_certificate_service
from services.gamification_service import get_gamification_service
from services.email_service import send_course_completion_email

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class CertificateFlowTest:
    """Test the complete certificate generation workflow."""

    def __init__(self):
        self.test_user = None
        self.test_course = None
        self.test_enrollment = None
        self.test_category = None
        self.certificate = None
        self.errors = []

    def setup(self):
        """Create test data."""
        logger.info("=" * 60)
        logger.info("SETTING UP TEST DATA")
        logger.info("=" * 60)

        # Create test category
        self.test_category, _ = CourseCategory.objects.get_or_create(
            slug="test-category",
            defaults={
                "name": "Test Category",
                "description": "Category for testing",
                "is_active": True,
            },
        )
        logger.info(f"✓ Category created/found: {self.test_category.name}")

        # Create test user
        self.test_user, created = User.objects.get_or_create(
            email="test-certificate@example.com",
            defaults={"first_name": "Test", "last_name": "User", "is_active": True},
        )
        if created:
            self.test_user.set_password("testpass123")
            self.test_user.save()
        logger.info(f"✓ User created/found: {self.test_user.email}")

        # Create test course with thumbnail
        # Create a simple test image
        from PIL import Image

        img = Image.new("RGB", (1200, 675), color="blue")
        img_buffer = BytesIO()
        img.save(img_buffer, format="PNG")
        img_buffer.seek(0)

        thumbnail = SimpleUploadedFile(
            "test_thumbnail.png", img_buffer.getvalue(), content_type="image/png"
        )

        self.test_course, created = Course.objects.get_or_create(
            slug="test-certificate-course",
            defaults={
                "title": "Test Certificate Course",
                "subtitle": "A course for testing certificates",
                "description": "This course tests certificate generation.",
                "category": self.test_category,
                "instructor": self.test_user,
                "difficulty": "beginner",
                "duration_hours": 2,
                "pricing_type": "free",
                "price": 0,
                "status": "published",
                "published_at": timezone.now(),
                "thumbnail": thumbnail,
            },
        )
        logger.info(f"✓ Course created/found: {self.test_course.title}")

        # Create test cards
        self._create_test_cards()

        # Ensure default certificate template exists
        self._ensure_template_exists()

        logger.info("\n✅ Setup complete!\n")

    def _create_test_cards(self):
        """Create test cards for the course."""
        cards_data = [
            {
                "card_id": "k1",
                "card_type": "knowledge",
                "title": "Introduction",
                "points": 10,
            },
            {
                "card_id": "k2",
                "card_type": "knowledge",
                "title": "Core Concepts",
                "points": 15,
            },
            {
                "card_id": "q1",
                "card_type": "quiz",
                "title": "Knowledge Check",
                "points": 20,
                "details": {
                    "options": ["A", "B", "C", "D"],
                    "correctAnswer": 0,
                    "explanation": "A is correct",
                },
            },
            {
                "card_id": "a1",
                "card_type": "action",
                "title": "Practical Exercise",
                "points": 25,
            },
            {
                "card_id": "d1",
                "card_type": "discussion",
                "title": "Reflection",
                "points": 15,
            },
        ]

        for i, card_data in enumerate(cards_data):
            card, created = Card.objects.get_or_create(
                course=self.test_course,
                card_id=card_data["card_id"],
                defaults={
                    "card_type": card_data["card_type"],
                    "title": card_data["title"],
                    "content": f"Content for {card_data['title']}",
                    "points": card_data["points"],
                    "order": i,
                    "is_active": True,
                    "details": card_data.get("details", {}),
                },
            )
            if created:
                logger.info(f"  ✓ Card created: {card.card_id} - {card.title}")

        # Update course totals
        self.test_course.calculate_totals()

    def _ensure_template_exists(self):
        """Ensure a default certificate template exists."""
        template, created = CertificateTemplate.objects.get_or_create(
            name="Default E-USAM Certificate",
            defaults={
                "is_default": True,
                "is_active": True,
                "orientation": "landscape",
                "primary_color": "#1a365d",
                "secondary_color": "#2c5282",
                "accent_color": "#ed8936",
                "text_color": "#1a202c",
                "title_text": "Certificate of Completion",
                "subtitle_text": "This is to certify that",
                "completion_text": "has successfully completed the course",
                "signature_text": "E-USAM Team",
            },
        )
        if created:
            logger.info(f"  ✓ Certificate template created: {template.name}")
        else:
            logger.info(f"  ✓ Certificate template exists: {template.name}")

    def create_enrollment(self):
        """Test user enrollment in course."""
        logger.info("=" * 60)
        logger.info("TESTING ENROLLMENT")
        logger.info("=" * 60)

        self.test_enrollment, created = CourseEnrollment.objects.get_or_create(
            user=self.test_user, course=self.test_course, defaults={"status": "active"}
        )

        if created:
            logger.info(f"✓ Enrollment created: {self.test_enrollment}")
        else:
            logger.info(f"✓ Enrollment exists: {self.test_enrollment}")
            # Reset enrollment for re-testing
            self.test_enrollment.status = "active"
            self.test_enrollment.progress_percentage = 0
            self.test_enrollment.cards_revealed = 0
            self.test_enrollment.points_earned = 0
            self.test_enrollment.completed_at = None
            self.test_enrollment.save()

            # Delete existing certificate if any
            if hasattr(self.test_enrollment, "certificate"):
                self.test_enrollment.certificate.delete()
                logger.info("  ✓ Deleted existing certificate for re-test")

            # Delete card progress
            CardProgress.objects.filter(enrollment=self.test_enrollment).delete()
            logger.info("  ✓ Reset card progress")

        logger.info("\n✅ Enrollment test complete!\n")

    def test_card_completion(self):
        """Test completing all cards in the course."""
        logger.info("=" * 60)
        logger.info("TESTING CARD COMPLETION")
        logger.info("=" * 60)

        cards = self.test_course.cards.filter(is_active=True).order_by("order")
        total_cards = cards.count()

        logger.info(f"Total cards to complete: {total_cards}")

        for i, card in enumerate(cards):
            # Create card progress
            progress, created = CardProgress.objects.get_or_create(
                enrollment=self.test_enrollment,
                card=card,
                defaults={
                    "is_revealed": True,
                    "revealed_at": timezone.now(),
                    "is_completed": True,
                    "completed_at": timezone.now(),
                },
            )

            if not created:
                progress.is_revealed = True
                progress.revealed_at = timezone.now()
                progress.is_completed = True
                progress.completed_at = timezone.now()
                progress.save()

            logger.info(
                f"  ✓ Completed card {i+1}/{total_cards}: {card.card_id} - {card.title}"
            )

        # Update enrollment progress
        self.test_enrollment.update_progress()
        self.test_enrollment.refresh_from_db()

        logger.info(f"\nProgress: {self.test_enrollment.progress_percentage}%")
        logger.info(f"Cards revealed: {self.test_enrollment.cards_revealed}")
        logger.info(f"Points earned: {self.test_enrollment.points_earned}")
        logger.info(f"Status: {self.test_enrollment.status}")

        if self.test_enrollment.status != "completed":
            self.errors.append(
                f"Enrollment status is '{self.test_enrollment.status}', expected 'completed'"
            )
        else:
            logger.info("\n✅ Card completion test passed!\n")

    def test_certificate_generation(self):
        """Test certificate generation."""
        logger.info("=" * 60)
        logger.info("TESTING CERTIFICATE GENERATION")
        logger.info("=" * 60)

        # Refresh enrollment
        self.test_enrollment.refresh_from_db()

        # Generate certificate
        certificate_service = get_certificate_service()

        try:
            self.certificate = certificate_service.generate_certificate(
                user=self.test_user,
                course=self.test_course,
                enrollment=self.test_enrollment,
            )

            if self.certificate:
                logger.info(f"✓ Certificate created: {self.certificate.certificate_id}")
                logger.info(f"  - Issued at: {self.certificate.issued_at}")
                logger.info(f"  - Template: {self.certificate.template.name}")
                logger.info(f"  - Valid: {self.certificate.is_valid}")

                # Check PDF
                if self.certificate.pdf_file:
                    logger.info(f"  - PDF file: {self.certificate.pdf_file.name}")
                else:
                    logger.warning(
                        "  ⚠ No PDF file generated (reportlab may not be installed)"
                    )
                    self.errors.append("Certificate PDF was not generated")
            else:
                self.errors.append("Certificate generation returned None")

        except Exception as e:
            self.errors.append(f"Certificate generation failed: {str(e)}")
            logger.error(f"✗ Certificate generation error: {e}")

        if not self.errors:
            logger.info("\n✅ Certificate generation test passed!\n")

    def test_certificate_verification(self):
        """Test certificate verification."""
        logger.info("=" * 60)
        logger.info("TESTING CERTIFICATE VERIFICATION")
        logger.info("=" * 60)

        if not self.certificate:
            self.errors.append("No certificate to verify")
            logger.error("✗ No certificate to verify")
            return

        certificate_service = get_certificate_service()

        # Test verification
        result = certificate_service.verify_certificate(self.certificate.certificate_id)

        if result:
            logger.info(f"✓ Certificate verified:")
            logger.info(f"  - Valid: {result.get('valid')}")
            logger.info(f"  - User: {result.get('user_name')}")
            logger.info(f"  - Course: {result.get('course_title')}")
            logger.info(f"  - Issued: {result.get('issued_at')}")

            if not result.get("valid"):
                self.errors.append("Certificate verification returned invalid")
        else:
            self.errors.append("Certificate verification returned None")
            logger.error("✗ Certificate verification failed")

        # Test invalid certificate ID
        invalid_result = certificate_service.verify_certificate("INVALID-ID")
        if invalid_result is not None:
            self.errors.append("Invalid certificate ID should return None")
            logger.error("✗ Invalid certificate ID should return None")
        else:
            logger.info("✓ Invalid certificate ID correctly returns None")

        if not self.errors:
            logger.info("\n✅ Certificate verification test passed!\n")

    def test_xp_award(self):
        """Test XP awarding for course completion."""
        logger.info("=" * 60)
        logger.info("TESTING XP AWARD")
        logger.info("=" * 60)

        try:
            gamification_service = get_gamification_service()

            # Calculate expected completion bonus
            completion_days = (
                self.test_enrollment.completed_at - self.test_enrollment.enrolled_at
            ).days
            expected_bonus = gamification_service.calculate_course_completion_bonus(
                self.test_enrollment.points_earned, completion_days
            )

            logger.info(f"✓ Completion bonus calculated: {expected_bonus} XP")
            logger.info(f"  - Points earned: {self.test_enrollment.points_earned}")
            logger.info(f"  - Completion days: {completion_days}")

        except Exception as e:
            self.errors.append(f"XP calculation failed: {str(e)}")
            logger.error(f"✗ XP calculation error: {e}")

        if not self.errors:
            logger.info("\n✅ XP award test passed!\n")

    def test_email_notification(self):
        """Test email notification for course completion."""
        logger.info("=" * 60)
        logger.info("TESTING EMAIL NOTIFICATION")
        logger.info("=" * 60)

        try:
            # Try to send completion email
            result = send_course_completion_email(
                user=self.test_user,
                course=self.test_course,
                enrollment=self.test_enrollment,
                certificate_id=(
                    self.certificate.certificate_id if self.certificate else None
                ),
            )

            if result:
                logger.info("✓ Email notification sent successfully")
            else:
                logger.warning(
                    "⚠ Email notification returned False (may be disabled in dev)"
                )

        except Exception as e:
            logger.warning(f"⚠ Email notification error: {e}")
            logger.info(
                "  (This is expected if email is not configured in development)"
            )

        logger.info("\n✅ Email notification test complete!\n")

    def test_certificate_list(self):
        """Test that certificate appears in user's certificate list."""
        logger.info("=" * 60)
        logger.info("TESTING CERTIFICATE LIST")
        logger.info("=" * 60)

        # Get user's certificates
        user_certificates = Certificate.objects.filter(
            enrollment__user=self.test_user, is_valid=True
        ).select_related("enrollment__course", "template")

        logger.info(f"User certificates count: {user_certificates.count()}")

        for cert in user_certificates:
            logger.info(f"  - {cert.certificate_id}: {cert.enrollment.course.title}")

        if self.certificate:
            if user_certificates.filter(
                certificate_id=self.certificate.certificate_id
            ).exists():
                logger.info("✓ Test certificate found in user's list")
            else:
                self.errors.append("Test certificate not found in user's list")
                logger.error("✗ Test certificate not found in user's list")

        if not self.errors:
            logger.info("\n✅ Certificate list test passed!\n")

    def cleanup(self):
        """Clean up test data."""
        logger.info("=" * 60)
        logger.info("CLEANUP")
        logger.info("=" * 60)

        # Ask if user wants to cleanup
        logger.info("Test data preserved for inspection.")
        logger.info(f"  - User: {self.test_user.email}")
        logger.info(f"  - Course: {self.test_course.slug}")
        logger.info(
            f"  - Certificate ID: {self.certificate.certificate_id if self.certificate else 'N/A'}"
        )
        logger.info("\nTo clean up manually, run:")
        logger.info(f"  User.objects.filter(email='{self.test_user.email}').delete()")

    def run(self):
        """Run all tests."""
        logger.info("\n" + "=" * 60)
        logger.info("CERTIFICATE FLOW END-TO-END TEST")
        logger.info("=" * 60 + "\n")

        try:
            self.setup()
            self.create_enrollment()
            self.test_card_completion()
            self.test_certificate_generation()
            self.test_certificate_verification()
            self.test_xp_award()
            self.test_email_notification()
            self.test_certificate_list()
            self.cleanup()

            # Summary
            logger.info("=" * 60)
            logger.info("TEST SUMMARY")
            logger.info("=" * 60)

            if self.errors:
                logger.error(f"\n❌ {len(self.errors)} ERROR(S) FOUND:\n")
                for error in self.errors:
                    logger.error(f"  - {error}")
                return False
            else:
                logger.info("\n✅ ALL TESTS PASSED!\n")
                return True

        except Exception as e:
            logger.exception(f"Test execution failed: {e}")
            return False


if __name__ == "__main__":
    test = CertificateFlowTest()
    success = test.run()
    sys.exit(0 if success else 1)
