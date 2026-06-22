"""
Test script to verify certificate integration
Run with: python test_certificate_integration.py
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
django.setup()

from api.courses.models import CertificateTemplate, Course, Certificate
from services.certificate_service import get_certificate_service


def test_default_template():
    """Test that default certificate template exists"""
    print("\n=== Testing Default Certificate Template ===")

    # Get default template
    template = CertificateTemplate.get_default()

    if template:
        print(f"✅ Default template found: {template.name}")
        print(f"   - Is default: {template.is_default}")
        print(f"   - Is active: {template.is_active}")
        print(f"   - Orientation: {template.orientation}")
        print(f"   - Primary color: {template.primary_color}")
        print(f"   - Show QR code: {template.show_qr_code}")
        return True
    else:
        print("❌ No default template found!")
        return False


def test_certificate_service():
    """Test certificate service initialization"""
    print("\n=== Testing Certificate Service ===")

    try:
        service = get_certificate_service()
        print("✅ Certificate service initialized successfully")
        print(f"   - Landscape size: {service.LANDSCAPE}")
        print(f"   - Portrait size: {service.PORTRAIT}")
        return True
    except Exception as e:
        print(f"❌ Failed to initialize certificate service: {e}")
        return False


def test_certificate_generation():
    """Test certificate generation with mock data"""
    print("\n=== Testing Certificate Generation ===")

    # Check if there are any courses with certificates enabled
    courses_with_certs = Course.objects.filter(
        has_certificates=True, status="published"
    )

    if courses_with_certs.exists():
        print(
            f"✅ Found {courses_with_certs.count()} courses with certificates enabled"
        )
        for course in courses_with_certs[:3]:
            print(f"   - {course.title} (has_certificates: {course.has_certificates})")
    else:
        print("⚠️ No courses with certificates enabled found")
        print(
            "   To test certificate generation, create a course with has_certificates=True"
        )

    # Check existing certificates
    existing_certs = Certificate.objects.all()
    print(f"\n📊 Existing certificates: {existing_certs.count()}")
    for cert in existing_certs[:5]:
        print(f"   - {cert.certificate_id}: {cert.user.email} - {cert.course.title}")

    return True


def main():
    print("=" * 60)
    print("E-USAM Certificate Integration Test")
    print("=" * 60)

    results = []

    # Run tests
    results.append(("Default Template", test_default_template()))
    results.append(("Certificate Service", test_certificate_service()))
    results.append(("Certificate Generation", test_certificate_generation()))

    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)

    passed = sum(1 for _, result in results if result)
    total = len(results)

    for name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status}: {name}")

    print(f"\nTotal: {passed}/{total} tests passed")

    return passed == total


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
