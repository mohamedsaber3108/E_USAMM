#!/usr/bin/env python
"""
Cleanup Minor Issues

Fixes optional minor items:
1. Delete empty bundles (0 courses)
2. Bundle the unbundled course
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.production')
import django
django.setup()

from api.courses.models import Course, CourseBundle
from django.db.models import Count

print("=" * 80)
print("CLEANUP MINOR ISSUES")
print("=" * 80)
print()

# ============================================================================
# ISSUE 1: DELETE EMPTY BUNDLES
# ============================================================================
print("📦 ISSUE 1: Empty Bundles")
print("-" * 80)

empty_bundles = CourseBundle.objects.annotate(
    course_count=Count('courses')
).filter(course_count=0)

if empty_bundles.count() > 0:
    print(f"Found {empty_bundles.count()} empty bundles:")
    for bundle in empty_bundles:
        print(f"   - {bundle.title} (ID: {bundle.id})")
    print()

    print("Deleting empty bundles...")
    deleted_count = 0
    for bundle in empty_bundles:
        bundle_name = bundle.title
        bundle.delete()
        print(f"   ✅ Deleted: {bundle_name}")
        deleted_count += 1

    print()
    print(f"✅ Cleaned up {deleted_count} empty bundles")
else:
    print("✅ No empty bundles found")

print()

# ============================================================================
# ISSUE 2: UNBUNDLED COURSE
# ============================================================================
print("📚 ISSUE 2: Unbundled Course")
print("-" * 80)

unbundled_courses = Course.objects.annotate(
    bundle_count=Count('bundles')
).filter(bundle_count=0, status='published')

if unbundled_courses.count() > 0:
    print(f"Found {unbundled_courses.count()} unbundled course(s):")
    for course in unbundled_courses:
        category = course.category.name if course.category else "No category"
        print(f"   - {course.title} ({category})")
    print()

    # Check if there are other Data Science courses
    data_science_courses = Course.objects.filter(
        category__name__icontains='data science',
        status='published'
    )

    ml_course = unbundled_courses.filter(title__icontains='Machine Learning').first()

    if ml_course and data_science_courses.count() >= 2:
        # Create Data Science bundle
        print("Found multiple Data Science courses. Creating bundle...")

        bundle = CourseBundle.objects.create(
            title="Data Science & Machine Learning Bundle",
            title_ar="حزمة علوم البيانات والتعلم الآلي",
            description="Master data science and machine learning with this comprehensive bundle. Learn from fundamentals to advanced techniques.",
            description_ar="أتقن علوم البيانات والتعلم الآلي مع هذه الحزمة الشاملة. تعلم من الأساسيات إلى التقنيات المتقدمة.",
            domain="Data Science",
            skill_level="mixed",
            estimated_hours=sum(c.duration_hours for c in data_science_courses),
            is_official=True,
            is_active=True
        )

        bundle.courses.set(data_science_courses)

        print(f"   ✅ Created: {bundle.title}")
        print(f"      Courses: {data_science_courses.count()}")
        print(f"      Total hours: {bundle.estimated_hours}")
        print(f"      URL: https://edu.usamif.com/admin/courses/coursebundle/{bundle.id}/change/")

    elif ml_course:
        # Add to Web Development bundle (tech-related)
        web_bundle = CourseBundle.objects.filter(
            title__icontains='Web Development'
        ).first()

        if web_bundle:
            print("Adding 'Advanced Machine Learning' to Web Development Bundle...")
            web_bundle.courses.add(ml_course)
            print(f"   ✅ Added to: {web_bundle.title}")
        else:
            # Create a Tech bundle
            print("Creating new Technology Bundle...")

            tech_bundle = CourseBundle.objects.create(
                title="Technology & Innovation Bundle",
                title_ar="حزمة التكنولوجيا والابتكار",
                description="Explore cutting-edge technologies including machine learning, data science, and modern development practices.",
                description_ar="استكشف التقنيات المتطورة بما في ذلك التعلم الآلي وعلوم البيانات وممارسات التطوير الحديثة.",
                domain="Technology",
                skill_level="advanced",
                estimated_hours=ml_course.duration_hours,
                is_official=True,
                is_active=True
            )

            tech_bundle.courses.add(ml_course)

            print(f"   ✅ Created: {tech_bundle.title}")
            print(f"      Courses: 1")
            print(f"      URL: https://edu.usamif.com/admin/courses/coursebundle/{tech_bundle.id}/change/")

    print()
    print("✅ All courses now bundled")
else:
    print("✅ All published courses are already bundled")

print()

# ============================================================================
# FINAL VERIFICATION
# ============================================================================
print("=" * 80)
print("VERIFICATION")
print("=" * 80)
print()

# Check empty bundles
empty_bundles_check = CourseBundle.objects.annotate(
    course_count=Count('courses')
).filter(course_count=0).count()

print(f"Empty bundles: {empty_bundles_check}")

# Check unbundled courses
unbundled_check = Course.objects.annotate(
    bundle_count=Count('bundles')
).filter(bundle_count=0, status='published').count()

print(f"Unbundled published courses: {unbundled_check}")

# Total stats
total_bundles = CourseBundle.objects.count()
active_bundles = CourseBundle.objects.filter(is_active=True).count()
total_courses = Course.objects.filter(status='published').count()
bundled_courses = Course.objects.filter(
    bundles__isnull=False, status='published'
).distinct().count()

print()
print(f"Total bundles: {total_bundles}")
print(f"Active bundles: {active_bundles}")
print(f"Published courses: {total_courses}")
print(f"Bundled courses: {bundled_courses}/{total_courses}")

if total_courses > 0:
    coverage = (bundled_courses / total_courses) * 100
    print(f"Coverage: {coverage:.1f}%")

print()

if empty_bundles_check == 0 and unbundled_check == 0:
    print("🎉 ALL MINOR ISSUES RESOLVED!")
    print("✅ No empty bundles")
    print("✅ All published courses bundled")
    print("✅ Platform is 100% clean")
else:
    if empty_bundles_check > 0:
        print(f"⚠️  Still {empty_bundles_check} empty bundle(s)")
    if unbundled_check > 0:
        print(f"⚠️  Still {unbundled_check} unbundled course(s)")

print()
print("=" * 80)
print("CLEANUP COMPLETE")
print("=" * 80)
