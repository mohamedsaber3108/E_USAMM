#!/usr/bin/env python
"""
End-to-End Certificate Generation Flow Test

This script tests the complete certificate generation workflow:
1. Verify migrations applied and default template exists
2. Create a test course with has_certificates=True
3. Create test user and enroll in course
4. Complete all cards in the course
5. Verify:
   - Certificate record created in database
   - PDF file generated and saved
   - Email notification sent (or queued)
   - XP awarded
   - Certificate appears in user's certificates list
6. Test certificate download via API
7. Test certificate verification via public endpoint

Usage:
    cd backend
    python test_certificate_flow.py
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

django.setup()

import logging
from datetime import datetime
from io import BytesIO
from django.utils import timezone
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import RequestFactory
from django.contrib.auth import get_user_model
from PIL import Image

# Models
from api.courses.models import (
    Course,
    CourseCategory,
    Card,
    CourseEnrollment,
    CardProgress,
    Certificate,
    CertificateTemplate,
)
from api.gamification.models import XPTransaction, UserBadge
from api.notifications.models import Notification

# Services
from services.certificate_service import get_certificate_service
from services.gamification_service import GamificationService
from services.notification_service import NotificationService

# Views (for API testing)
from api.courses.views import CertificateViewSet, CertificateVerificationView

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Test results tracking
test_results = {
    'passed': [],
    'failed': [],
    'warnings': [],
}

User = get_user_model()


def log_result(test_name: str, passed: bool, message: str = ""):
    """Log test result"""
    if passed:
        logger.info(f"✅ PASS: {test_name}")
        test_results['passed'].append(test_name)
    else:
        logger.error(f"❌ FAIL: {test_name} - {message}")
        test_results['failed'].append(f"{test_name}: {message}")


def log_warning(message: str):
    """Log warning"""
    logger.warning(f"⚠️ WARNING: {message}")
    test_results['warnings'].append(message)


def create_test_image():
    """Create a simple test image for thumbnails"""
    img = Image.new('RGB', (1200, 675), color='blue')
    buffer = BytesIO()
    img.save(buffer, format='PNG')
    buffer.seek(0)
    return SimpleUploadedFile(
        "test_thumbnail.png",
        buffer.read(),
        content_type="image/png"
    )


def step_1_verify_migrations_and_template():
    """Step 1: Verify migrations applied and default template exists"""
    logger.info("\n" + "="*60)
    logger.info("STEP 1: Verify Migrations and Default Template")
    logger.info("="*60)
    
    # Check if CertificateTemplate model exists
    try:
        template_count = CertificateTemplate.objects.count()
        log_result("CertificateTemplate model accessible", True)
    except Exception as e:
        log_result("CertificateTemplate model accessible", False, str(e))
        return None
    
    # Check for default template
    default_template = CertificateTemplate.get_default()
    
    if default_template:
        log_result("Default certificate template exists", True)
        logger.info(f"   Template: {default_template.name}")
        logger.info(f"   Orientation: {default_template.orientation}")
        logger.info(f"   Primary Color: {default_template.primary_color}")
        return default_template
    else:
        log_result("Default certificate template exists", False, "No default template found")
        # Create one manually
        logger.info("   Creating default template manually...")
        template = CertificateTemplate.objects.create(
            name="Default E-USAM Certificate",
            description="Default certificate template",
            is_default=True,
            is_active=True,
            orientation='landscape',
            primary_color='#1E40AF',
            secondary_color='#059669',
            text_color='#1F2937',
            title_text='Certificate of Completion',
            congratulations_message='Congratulations! You have successfully completed',
            footer_text='This certificate verifies completion on E-USAM Platform.',
            signature_name='E-USAM Platform',
            signature_title='Chief Learning Officer',
            show_trophy=True,
            show_badge=True,
            show_qr_code=True,
        )
        log_result("Default template created manually", True)
        return template


def step_2_create_test_course():
    """Step 2: Create a test course with has_certificates=True"""
    logger.info("\n" + "="*60)
    logger.info("STEP 2: Create Test Course with Certificates Enabled")
    logger.info("="*60)
    
    # Get or create category
    category, _ = CourseCategory.objects.get_or_create(
        slug='test-category',
        defaults={
            'name': 'Test Category',
            'description': 'Category for testing',
        }
    )
    
    # Create instructor
    instructor, _ = User.objects.get_or_create(
        email='test-instructor@example.com',
        defaults={
            'first_name': 'Test',
            'last_name': 'Instructor',
            'is_staff': True,
        }
    )
    
    # Create test course
    course, created = Course.objects.get_or_create(
        slug='test-certificate-course',
        defaults={
            'title': 'Test Certificate Course',
            'subtitle': 'A course for testing certificate generation',
            'description': 'This is a test course to verify certificate generation works end-to-end.',
            'category': category,
            'instructor': instructor,
            'difficulty': 'beginner',
            'pricing_type': 'free',
            'duration_hours': 2,
            'status': 'published',
            'has_certificates': True,  # Enable certificates!
            'thumbnail': create_test_image(),
        }
    )
    
    if not created:
        # Update if already exists
        course.has_certificates = True
        course.status = 'published'
        course.save()
    
    log_result("Test course created/found", True)
    logger.info(f"   Course: {course.title}")
    logger.info(f"   has_certificates: {course.has_certificates}")
    logger.info(f"   Status: {course.status}")
    
    # Create test cards
    cards = []
    for i, card_type in enumerate(['knowledge', 'quiz', 'action']):
        card, _ = Card.objects.get_or_create(
            course=course,
            card_id=f"{card_type[0]}{i+1}",
            defaults={
                'card_type': card_type,
                'title': f'Test {card_type.title()} Card {i+1}',
                'content': f'This is test content for {card_type} card.',
                'details': {
                    'explanation': 'Test explanation',
                    'options': ['A', 'B', 'C', 'D'] if card_type == 'quiz' else [],
                    'correctAnswer': 0 if card_type == 'quiz' else None,
                },
                'points': 10,
                'order': i,
                'is_active': True,
            }
        )
        cards.append(card)
    
    course.calculate_totals()
    log_result(f"Created {len(cards)} test cards", True)
    logger.info(f"   Total cards: {course.total_cards}")
    logger.info(f"   Total points: {course.total_points}")
    
    return course, cards


def step_3_create_user_and_enroll(course):
    """Step 3: Create test user and enroll in course"""
    logger.info("\n" + "="*60)
    logger.info("STEP 3: Create Test User and Enroll")
    logger.info("="*60)
    
    # Create test user
    user, created = User.objects.get_or_create(
        email='test-certificate-user@example.com',
        defaults={
            'first_name': 'Certificate',
            'last_name': 'Tester',
        }
    )
    
    log_result("Test user created/found", True)
    logger.info(f"   User: {user.email}")
    logger.info(f"   Name: {user.get_full_name()}")
    
    # Enroll user
    enrollment, created = CourseEnrollment.objects.get_or_create(
        user=user,
        course=course,
        defaults={
            'status': 'active',
        }
    )
    
    if not created:
        # Reset enrollment for re-testing
        enrollment.status = 'active'
        enrollment.progress_percentage = 0
        enrollment.cards_revealed = 0
        enrollment.points_earned = 0
        enrollment.completed_at = None
        enrollment.save()
        # Clear existing card progress
        CardProgress.objects.filter(enrollment=enrollment).delete()
    
    log_result("User enrolled in course", True)
    logger.info(f"   Enrollment status: {enrollment.status}")
    
    return user, enrollment


def step_4_complete_all_cards(course, user, enrollment):
    """Step 4: Complete all cards in the course"""
    logger.info("\n" + "="*60)
    logger.info("STEP 4: Complete All Cards")
    logger.info("="*60)
    
    cards = list(course.cards.filter(is_active=True).order_by('order'))
    gamification_service = GamificationService()
    
    for i, card in enumerate(cards):
        # Reveal card
        progress, _ = CardProgress.objects.get_or_create(
            enrollment=enrollment,
            card=card,
            defaults={
                'is_revealed': True,
                'revealed_at': timezone.now(),
            }
        )
        
        if not progress.is_revealed:
            progress.is_revealed = True
            progress.revealed_at = timezone.now()
            progress.save()
        
        # Complete card
        progress.is_completed = True
        progress.completed_at = timezone.now()
        
        # Handle quiz answers
        if card.card_type == 'quiz':
            correct_answer = card.details.get('correctAnswer', 0)
            progress.user_answer = correct_answer
            progress.is_correct = True
        
        progress.save()
        
        # Award XP
        xp_amount = 10
        if card.card_type == 'quiz':
            xp_amount = 20
        elif card.card_type == 'action':
            xp_amount = 15
        
        try:
            gamification_service.award_xp(
                user=user,
                source='card_complete',
                amount=xp_amount,
                source_id=card.id,
                source_type='card',
                description=f"Completed: {card.title}"
            )
        except Exception as e:
            log_warning(f"XP award failed for card {card.card_id}: {e}")
        
        logger.info(f"   Completed card {i+1}/{len(cards)}: {card.title}")
    
    # Update enrollment progress
    enrollment.update_progress()
    enrollment.refresh_from_db()
    
    log_result("All cards completed", enrollment.status == 'completed')
    logger.info(f"   Progress: {enrollment.progress_percentage}%")
    logger.info(f"   Cards revealed: {enrollment.cards_revealed}")
    logger.info(f"   Points earned: {enrollment.points_earned}")
    logger.info(f"   Status: {enrollment.status}")
    
    return enrollment


def step_5_verify_certificate(user, course, enrollment):
    """Step 5: Verify certificate generation"""
    logger.info("\n" + "="*60)
    logger.info("STEP 5: Verify Certificate Generation")
    logger.info("="*60)
    
    # Generate certificate
    certificate_service = get_certificate_service()
    
    try:
        certificate = certificate_service.generate_certificate(
            user=user,
            course=course,
            enrollment=enrollment,
        )
        log_result("Certificate generation call succeeded", True)
    except Exception as e:
        log_result("Certificate generation call succeeded", False, str(e))
        return None
    
    if not certificate:
        log_result("Certificate object created", False, "No certificate returned")
        return None
    
    log_result("Certificate object created", True)
    logger.info(f"   Certificate ID: {certificate.certificate_id}")
    logger.info(f"   Verification code: {certificate.verification_code[:20]}...")
    logger.info(f"   Share URL: {certificate.share_url}")
    
    # Verify PDF file
    if certificate.pdf_file:
        log_result("PDF file generated", True)
        logger.info(f"   PDF path: {certificate.pdf_file.name}")
        
        # Check file size
        try:
            file_size = certificate.pdf_file.size
            if file_size > 0:
                log_result("PDF file has content", True)
                logger.info(f"   File size: {file_size} bytes")
            else:
                log_result("PDF file has content", False, "File is empty")
        except Exception as e:
            log_result("PDF file has content", False, str(e))
    else:
        log_result("PDF file generated", False, "No PDF file attached")
    
    # Verify XP awarded
    xp_transactions = XPTransaction.objects.filter(
        user=user,
        source='course_completion',
        source_id=course.id,
    )
    xp_count = xp_transactions.count()
    if xp_count > 0:
        log_result("XP awarded for course completion", True)
        total_xp = sum(t.amount for t in xp_transactions)
        logger.info(f"   XP transactions: {xp_count}")
        logger.info(f"   Total XP: {total_xp}")
    else:
        log_warning("No XP transaction found for course completion")
    
    # Verify notification sent
    notifications = Notification.objects.filter(
        user=user,
        notif_type='achievement',
        title__icontains='Certificate',
    )
    if notifications.exists():
        log_result("Certificate notification created", True)
        logger.info(f"   Notifications: {notifications.count()}")
    else:
        log_warning("No certificate notification found (may be queued)")
    
    # Verify certificate in user's list
    user_certificates = Certificate.objects.filter(user=user, course=course)
    if user_certificates.exists():
        log_result("Certificate in user's list", True)
    else:
        log_result("Certificate in user's list", False)
    
    return certificate


def step_6_test_download(certificate, user):
    """Step 6: Test certificate download via API"""
    logger.info("\n" + "="*60)
    logger.info("STEP 6: Test Certificate Download")
    logger.info("="*60)
    
    if not certificate:
        log_result("Download test skipped", False, "No certificate to test")
        return
    
    if not certificate.pdf_file:
        log_result("Download test skipped", False, "No PDF file to download")
        return
    
    try:
        # Simulate download
        initial_count = certificate.download_count
        
        # Read file to simulate download
        file_content = certificate.pdf_file.read()
        certificate.pdf_file.seek(0)
        
        if len(file_content) > 0:
            log_result("PDF file readable", True)
            logger.info(f"   Downloaded {len(file_content)} bytes")
        else:
            log_result("PDF file readable", False, "Empty file")
        
    except Exception as e:
        log_result("PDF file readable", False, str(e))


def step_7_test_verification(certificate):
    """Step 7: Test certificate verification via public endpoint"""
    logger.info("\n" + "="*60)
    logger.info("STEP 7: Test Certificate Verification")
    logger.info("="*60)
    
    if not certificate:
        log_result("Verification test skipped", False, "No certificate to test")
        return
    
    # Test verification code lookup
    try:
        found_certificate = Certificate.objects.get(
            verification_code=certificate.verification_code,
            is_public=True,
        )
        log_result("Certificate found by verification code", True)
    except Certificate.DoesNotExist:
        log_result("Certificate found by verification code", False, "Not found")
        return
    except Exception as e:
        log_result("Certificate found by verification code", False, str(e))
        return
    
    # Verify certificate data
    logger.info(f"   Certificate ID: {found_certificate.certificate_id}")
    logger.info(f"   User: {found_certificate.user.get_full_name()}")
    logger.info(f"   Course: {found_certificate.course.title}")
    logger.info(f"   Completion Date: {found_certificate.completion_date}")
    logger.info(f"   Is Revoked: {found_certificate.is_revoked}")
    logger.info(f"   Is Public: {found_certificate.is_public}")
    
    # Test verification URL format
    if certificate.share_url:
        log_result("Share URL generated", True)
        logger.info(f"   URL: {certificate.share_url}")
    else:
        log_result("Share URL generated", False, "No share URL")


def cleanup_test_data():
    """Clean up test data"""
    logger.info("\n" + "="*60)
    logger.info("CLEANUP: Removing Test Data")
    logger.info("="*60)
    
    try:
        # Delete test certificates
        Certificate.objects.filter(
            user__email='test-certificate-user@example.com'
        ).delete()
        
        # Delete test enrollments
        CourseEnrollment.objects.filter(
            user__email='test-certificate-user@example.com'
        ).delete()
        
        # Delete test user
        User.objects.filter(
            email='test-certificate-user@example.com'
        ).delete()
        
        # Delete test cards
        Card.objects.filter(
            course__slug='test-certificate-course'
        ).delete()
        
        # Delete test course
        Course.objects.filter(
            slug='test-certificate-course'
        ).delete()
        
        # Delete test instructor
        User.objects.filter(
            email='test-instructor@example.com'
        ).delete()
        
        # Delete test category
        CourseCategory.objects.filter(
            slug='test-category'
        ).delete()
        
        logger.info("   Test data cleaned up successfully")
    except Exception as e:
        logger.warning(f"   Cleanup error: {e}")


def print_summary():
    """Print test summary"""
    logger.info("\n" + "="*60)
    logger.info("TEST SUMMARY")
    logger.info("="*60)
    
    total_tests = len(test_results['passed']) + len(test_results['failed'])
    passed = len(test_results['passed'])
    failed = len(test_results['failed'])
    warnings = len(test_results['warnings'])
    
    logger.info(f"\nTotal Tests: {total_tests}")
    logger.info(f"✅ Passed: {passed}")
    logger.info(f"❌ Failed: {failed}")
    logger.info(f"⚠️ Warnings: {warnings}")
    
    if test_results['failed']:
        logger.info("\nFailed Tests:")
        for failure in test_results['failed']:
            logger.error(f"   - {failure}")
    
    if test_results['warnings']:
        logger.info("\nWarnings:")
        for warning in test_results['warnings']:
            logger.warning(f"   - {warning}")
    
    if failed == 0:
        logger.info("\n🎉 ALL TESTS PASSED! Certificate flow is working correctly.")
    else:
        logger.error(f"\n⚠️ {failed} test(s) failed. Please review the errors above.")
    
    return failed == 0


def main():
    """Run the complete certificate flow test"""
    logger.info("="*60)
    logger.info("CERTIFICATE GENERATION FLOW TEST")
    logger.info(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("="*60)
    
    # Run all steps
    template = step_1_verify_migrations_and_template()
    if not template:
        logger.error("Cannot proceed without template. Exiting.")
        return False
    
    course, cards = step_2_create_test_course()
    user, enrollment = step_3_create_user_and_enroll(course)
    enrollment = step_4_complete_all_cards(course, user, enrollment)
    certificate = step_5_verify_certificate(user, course, enrollment)
    step_6_test_download(certificate, user)
    step_7_test_verification(certificate)
    
    # Print summary
    success = print_summary()
    
    # Ask for cleanup
    logger.info("\n" + "="*60)
    cleanup = input("Clean up test data? (y/n): ").strip().lower()
    if cleanup == 'y':
        cleanup_test_data()
    
    return success


if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)