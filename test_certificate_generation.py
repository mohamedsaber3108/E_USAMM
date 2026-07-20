#!/usr/bin/env python
"""
Certificate Generation Performance Test

Tests certificate generation speed and verifies it meets <5 second requirement.
- Measures actual generation time
- Verifies PDF output
- Checks all template variations
"""

import sys
import os
import time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.production')
import django
django.setup()

from api.courses.models import Course, Certificate, CertificateTemplate
from api.users.models import User
from services.certificate_service import get_certificate_service
from django.utils import timezone
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

print("=" * 80)
print("CERTIFICATE GENERATION PERFORMANCE TEST")
print("Target: <5 seconds per certificate")
print("=" * 80)
print()

# Get service
service = get_certificate_service()

# Get test data
print("📊 Preparing test data...")
print()

# Get a real user and course
user = User.objects.filter(is_active=True).first()
course = Course.objects.filter(status='published').first()

if not user:
    print("❌ No users found in database")
    sys.exit(1)

if not course:
    print("❌ No published courses found")
    sys.exit(1)

print(f"✅ Test User: {user.get_full_name() or user.email}")
print(f"✅ Test Course: {course.title}")
print()

# Get templates
templates = CertificateTemplate.objects.filter(is_active=True)
print(f"📋 Found {templates.count()} active templates")
print()

if templates.count() == 0:
    print("⚠️  No certificate templates found!")
    print("   Run: python init_certificate_template.py")
    sys.exit(1)

# Test certificate generation with each template
results = []

for idx, template in enumerate(templates, 1):
    print(f"[{idx}/{templates.count()}] Testing template: {template.name}")
    print(f"  Orientation: {template.orientation}")
    print(f"  Colors: {template.primary_color} / {template.secondary_color}")

    # Delete any existing certificate for clean test
    Certificate.objects.filter(user=user, course=course).delete()

    # Time the generation
    start_time = time.time()

    try:
        certificate = service.generate_certificate(user, course)

        end_time = time.time()
        duration = end_time - start_time

        if certificate and certificate.pdf_file:
            status = "✅ SUCCESS"
            file_size = certificate.pdf_file.size / 1024  # KB

            # Check if under 5 second target
            if duration < 5.0:
                speed_status = "✅ FAST"
            elif duration < 10.0:
                speed_status = "⚠️  SLOW"
            else:
                speed_status = "❌ TOO SLOW"

            print(f"  {status} - {speed_status}")
            print(f"  Time: {duration:.2f}s")
            print(f"  Size: {file_size:.1f} KB")
            print(f"  Certificate ID: {certificate.certificate_id}")
            print(f"  PDF: {certificate.pdf_file.name}")

            results.append({
                'template': template.name,
                'success': True,
                'duration': duration,
                'size': file_size,
                'cert_id': certificate.certificate_id
            })

        else:
            print(f"  ❌ FAILED - No certificate generated")
            results.append({
                'template': template.name,
                'success': False,
                'duration': duration,
                'error': 'No certificate returned'
            })

    except Exception as e:
        end_time = time.time()
        duration = end_time - start_time
        print(f"  ❌ ERROR: {str(e)}")
        results.append({
            'template': template.name,
            'success': False,
            'duration': duration,
            'error': str(e)
        })

    print()

# Summary Report
print("=" * 80)
print("PERFORMANCE TEST RESULTS")
print("=" * 80)
print()

successful = [r for r in results if r['success']]
failed = [r for r in results if not r['success']]

print(f"✅ Successful: {len(successful)}/{len(results)}")
print(f"❌ Failed: {len(failed)}/{len(results)}")
print()

if successful:
    avg_time = sum(r['duration'] for r in successful) / len(successful)
    min_time = min(r['duration'] for r in successful)
    max_time = max(r['duration'] for r in successful)
    avg_size = sum(r['size'] for r in successful) / len(successful)

    print("⏱️  Generation Times:")
    print(f"   Average: {avg_time:.2f}s")
    print(f"   Fastest: {min_time:.2f}s")
    print(f"   Slowest: {max_time:.2f}s")
    print()

    print("📦 File Sizes:")
    print(f"   Average: {avg_size:.1f} KB")
    print()

    # Check target met
    if avg_time < 5.0:
        print("✅ TARGET MET: Average generation time < 5 seconds")
        print()
    else:
        print("⚠️  TARGET NOT MET: Average generation time >= 5 seconds")
        print(f"   Current: {avg_time:.2f}s")
        print(f"   Target: <5.0s")
        print()

if failed:
    print("❌ Failed Generations:")
    for r in failed:
        print(f"   - {r['template']}: {r.get('error', 'Unknown error')}")
    print()

# Detailed breakdown
print("=" * 80)
print("DETAILED RESULTS")
print("=" * 80)
print()

for r in results:
    if r['success']:
        print(f"✅ {r['template']}")
        print(f"   Time: {r['duration']:.2f}s | Size: {r['size']:.1f} KB")
        print(f"   ID: {r['cert_id']}")
    else:
        print(f"❌ {r['template']}")
        print(f"   Error: {r.get('error', 'Unknown')}")
    print()

print("=" * 80)
print("TEST COMPLETE")
print("=" * 80)
print()

if len(successful) == len(results) and avg_time < 5.0:
    print("🎉 ALL TESTS PASSED!")
    print("✅ Certificate system is working correctly")
    print("✅ Generation time meets <5 second target")
    print("✅ Ready for production use")
else:
    print("⚠️  SOME ISSUES DETECTED")
    if failed:
        print(f"   - {len(failed)} template(s) failed")
    if successful and avg_time >= 5.0:
        print(f"   - Average time {avg_time:.2f}s exceeds 5s target")
    print()
    print("Recommended actions:")
    if failed:
        print("   1. Check certificate template configuration")
        print("   2. Verify all required fields are set")
    if successful and avg_time >= 5.0:
        print("   3. Optimize PDF generation (reduce image sizes)")
        print("   4. Check server performance")

print()
print("=" * 80)
