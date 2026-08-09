#!/usr/bin/env python
"""
Platform Status Check

Comprehensive audit of platform health and compliance:
- Course compliance (30+ cards, bilingual, bundles)
- Certificate system status
- User statistics
- Potential issues and warnings
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.production')
import django
django.setup()

from api.courses.models import Course, CourseBundle, CertificateTemplate, Certificate, Card
from api.users.models import User
from django.db.models import Count, Q
from django.utils import timezone
from datetime import timedelta
import logging

logging.basicConfig(level=logging.WARNING)

print("=" * 80)
print("E-USAM PLATFORM STATUS CHECK")
print(f"Date: {timezone.now().strftime('%Y-%m-%d %H:%M:%S')}")
print("=" * 80)
print()

# ============================================================================
# COURSES
# ============================================================================
print("📚 COURSES")
print("-" * 80)

total_courses = Course.objects.count()
published_courses = Course.objects.filter(status='published').count()
draft_courses = Course.objects.filter(status='draft').count()
archived_courses = Course.objects.filter(status='archived').count()

print(f"Total courses: {total_courses}")
print(f"  Published: {published_courses}")
print(f"  Draft: {draft_courses}")
print(f"  Archived: {archived_courses}")
print()

# Card compliance
courses_under_30 = Course.objects.filter(total_cards__lt=30)
courses_30_plus = Course.objects.filter(total_cards__gte=30).count()

if courses_under_30.count() > 0:
    print(f"⚠️  ISSUE: {courses_under_30.count()} courses have <30 cards:")
    for course in courses_under_30[:10]:  # Show first 10
        print(f"   - {course.title}: {course.total_cards} cards (need {30-course.total_cards} more)")
    if courses_under_30.count() > 10:
        print(f"   ... and {courses_under_30.count() - 10} more")
    print()
else:
    print(f"✅ All courses have 30+ cards ({courses_30_plus} courses)")
    print()

# Bilingual content
courses_missing_arabic = Course.objects.filter(
    Q(title_ar__isnull=True) | Q(title_ar='') |
    Q(description_ar__isnull=True) | Q(description_ar='')
)

if courses_missing_arabic.count() > 0:
    print(f"⚠️  ISSUE: {courses_missing_arabic.count()} courses missing Arabic content:")
    for course in courses_missing_arabic[:5]:
        issues = []
        if not course.title_ar:
            issues.append("title_ar")
        if not course.description_ar:
            issues.append("description_ar")
        print(f"   - {course.title}: missing {', '.join(issues)}")
    if courses_missing_arabic.count() > 5:
        print(f"   ... and {courses_missing_arabic.count() - 5} more")
    print()
else:
    print(f"✅ All courses have bilingual content")
    print()

# Total cards
total_cards = Card.objects.count()
avg_cards = total_cards / total_courses if total_courses > 0 else 0
print(f"📝 Total cards: {total_cards}")
print(f"   Average per course: {avg_cards:.1f}")
print()

# ============================================================================
# BUNDLES
# ============================================================================
print("📦 BUNDLES")
print("-" * 80)

total_bundles = CourseBundle.objects.count()
active_bundles = CourseBundle.objects.filter(is_active=True).count()

print(f"Total bundles: {total_bundles}")
print(f"  Active: {active_bundles}")
print()

# Courses in bundles
courses_with_bundles = Course.objects.annotate(
    bundle_count=Count('bundles')
).filter(bundle_count__gt=0)

courses_without_bundles = Course.objects.annotate(
    bundle_count=Count('bundles')
).filter(bundle_count=0, status='published')

bundled_count = courses_with_bundles.count()
unbundled_count = courses_without_bundles.count()

print(f"Courses in bundles: {bundled_count}/{published_courses}")
print(f"Coverage: {bundled_count/published_courses*100:.1f}%" if published_courses > 0 else "N/A")

if unbundled_count > 0:
    print()
    print(f"⚠️  {unbundled_count} published courses not in any bundle:")
    for course in courses_without_bundles[:5]:
        category = course.category.name if course.category else "No category"
        print(f"   - {course.title} ({category})")
    if unbundled_count > 5:
        print(f"   ... and {unbundled_count - 5} more")
else:
    print()
    print(f"✅ All published courses are bundled")

print()

# Bundle details
if total_bundles > 0:
    print("Bundle breakdown:")
    for bundle in CourseBundle.objects.filter(is_active=True)[:10]:
        course_count = bundle.courses.count()
        print(f"   - {bundle.title}: {course_count} courses, {bundle.estimated_hours}h")
    print()

# ============================================================================
# CERTIFICATES
# ============================================================================
print("🎓 CERTIFICATES")
print("-" * 80)

total_templates = CertificateTemplate.objects.count()
active_templates = CertificateTemplate.objects.filter(is_active=True).count()
default_template = CertificateTemplate.objects.filter(is_default=True).first()

print(f"Certificate templates: {total_templates}")
print(f"  Active: {active_templates}")
print(f"  Default: {default_template.name if default_template else '❌ NO DEFAULT'}")
print()

if not default_template:
    print("⚠️  ISSUE: No default certificate template!")
    print("   Run: python init_certificate_template.py")
    print()
else:
    print(f"✅ Default template configured: {default_template.name}")
    print()

# Certificate generation stats
total_certificates = Certificate.objects.count()
recent_certificates = Certificate.objects.filter(
    issued_date__gte=timezone.now() - timedelta(days=30)
).count()

print(f"Certificates issued: {total_certificates}")
print(f"  Last 30 days: {recent_certificates}")
print()

# ============================================================================
# USERS
# ============================================================================
print("👥 USERS")
print("-" * 80)

total_users = User.objects.count()
active_users = User.objects.filter(is_active=True).count()
staff_users = User.objects.filter(is_staff=True).count()
admin_users = User.objects.filter(is_superuser=True).count()

print(f"Total users: {total_users}")
print(f"  Active: {active_users}")
print(f"  Staff: {staff_users}")
print(f"  Admins: {admin_users}")
print()

# Recent activity
last_7_days = timezone.now() - timedelta(days=7)
recent_logins = User.objects.filter(last_login__gte=last_7_days).count()
print(f"Active in last 7 days: {recent_logins}")
print()

# ============================================================================
# ENROLLMENTS
# ============================================================================
print("🎓 ENROLLMENTS")
print("-" * 80)

from api.courses.models import CourseEnrollment

total_enrollments = CourseEnrollment.objects.count()
active_enrollments = CourseEnrollment.objects.filter(status='active').count()
completed_enrollments = CourseEnrollment.objects.filter(status='completed').count()

print(f"Total enrollments: {total_enrollments}")
print(f"  Active: {active_enrollments}")
print(f"  Completed: {completed_enrollments}")

if total_enrollments > 0:
    completion_rate = (completed_enrollments / total_enrollments) * 100
    print(f"  Completion rate: {completion_rate:.1f}%")
print()

# ============================================================================
# ISSUES SUMMARY
# ============================================================================
print("=" * 80)
print("ISSUES SUMMARY")
print("=" * 80)
print()

issues = []
warnings = []

# Critical issues
if not default_template:
    issues.append("❌ CRITICAL: No default certificate template")

if courses_under_30.count() > 0:
    issues.append(f"❌ CRITICAL: {courses_under_30.count()} courses have <30 cards")

# Warnings
if courses_missing_arabic.count() > 0:
    warnings.append(f"⚠️  {courses_missing_arabic.count()} courses missing Arabic content")

if unbundled_count > 0:
    warnings.append(f"⚠️  {unbundled_count} published courses not in bundles")

if draft_courses > published_courses:
    warnings.append(f"⚠️  More drafts ({draft_courses}) than published courses ({published_courses})")

# Display
if not issues and not warnings:
    print("🎉 NO ISSUES FOUND!")
    print("✅ Platform is fully compliant and operational")
else:
    if issues:
        print("CRITICAL ISSUES (must fix):")
        for issue in issues:
            print(f"  {issue}")
        print()

    if warnings:
        print("WARNINGS (recommended to fix):")
        for warning in warnings:
            print(f"  {warning}")
        print()

# ============================================================================
# RECOMMENDATIONS
# ============================================================================
print("=" * 80)
print("RECOMMENDATIONS")
print("=" * 80)
print()

if issues or warnings:
    if courses_under_30.count() > 0:
        print("1. Expand courses with <30 cards:")
        print("   python expand_courses.py")
        print()

    if unbundled_count > 0:
        print("2. Create bundles for standalone courses:")
        print("   python create_bundles.py")
        print()

    if not default_template:
        print("3. Initialize certificate templates:")
        print("   python init_certificate_template.py")
        print()

    if courses_missing_arabic.count() > 0:
        print("4. Add Arabic translations via AI Chat:")
        print("   Visit: https://edu.usamif.com/api/v1/admin/dashboard/")
        print()
else:
    print("✅ Platform is fully operational!")
    print()
    print("Optional enhancements:")
    print("  - Upload certificate logo/signature images")
    print("  - Review bundle descriptions")
    print("  - Add more course content")
    print()

print("=" * 80)
print("STATUS CHECK COMPLETE")
print("=" * 80)
