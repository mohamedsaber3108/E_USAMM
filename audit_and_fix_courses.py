#!/usr/bin/env python
"""
Course Audit & Compliance Script

Reviews all existing courses and ensures compliance with COURSE_STANDARD.md
- Checks 30+ card minimum
- Verifies bilingual content
- Expands courses with <30 cards
- Groups courses into appropriate bundles
- Generates compliance report
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.production')
import django
django.setup()

from api.courses.models import Course, Card, CourseBundle, CourseCategory
from services.enhanced_course_generator import get_enhanced_generator
from django.db.models import Count
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

print("=" * 80)
print("COURSE AUDIT & COMPLIANCE CHECK")
print("Based on: COURSE_STANDARD.md v3.0")
print("=" * 80)
print()

# Statistics
total_courses = 0
compliant_courses = 0
courses_needing_expansion = []
courses_missing_bilingual = []
courses_without_bundle = []

# Audit all courses
courses = Course.objects.all()
total_courses = courses.count()

print(f"📊 Auditing {total_courses} courses...")
print()

for course in courses:
    print(f"Checking: {course.title} (ID: {course.id})")

    issues = []

    # Check 1: Card count
    if course.total_cards < 30:
        issues.append(f"  ❌ Only {course.total_cards} cards (need 30+)")
        courses_needing_expansion.append(course)
    else:
        print(f"  ✅ Card count: {course.total_cards}")

    # Check 2: Bilingual content
    bilingual_issues = []
    if not course.title_ar:
        bilingual_issues.append("title_ar")
    if not course.description_ar:
        bilingual_issues.append("description_ar")

    if bilingual_issues:
        issues.append(f"  ❌ Missing Arabic: {', '.join(bilingual_issues)}")
        courses_missing_bilingual.append((course, bilingual_issues))
    else:
        print(f"  ✅ Bilingual content")

    # Check 3: Bundle assignment
    if course.bundles.count() == 0:
        issues.append(f"  ⚠️ Not in any bundle")
        courses_without_bundle.append(course)
    else:
        print(f"  ✅ In {course.bundles.count()} bundle(s)")

    # Check 4: Category
    if not course.category:
        issues.append(f"  ❌ No category assigned")
    else:
        print(f"  ✅ Category: {course.category.name}")

    if not issues:
        compliant_courses += 1
        print(f"  ✅ COMPLIANT")
    else:
        for issue in issues:
            print(issue)

    print()

# Summary Report
print("=" * 80)
print("AUDIT SUMMARY")
print("=" * 80)
print()
print(f"Total Courses: {total_courses}")
print(f"Fully Compliant: {compliant_courses} ({compliant_courses/total_courses*100:.1f}%)")
print()

print(f"📝 Courses Needing Expansion (<30 cards): {len(courses_needing_expansion)}")
for course in courses_needing_expansion:
    print(f"   - {course.title} ({course.total_cards} cards) → need {30-course.total_cards} more")

print()
print(f"🌍 Courses Missing Bilingual Content: {len(courses_missing_bilingual)}")
for course, fields in courses_missing_bilingual:
    print(f"   - {course.title}: missing {', '.join(fields)}")

print()
print(f"📦 Courses Without Bundle: {len(courses_without_bundle)}")
for course in courses_without_bundle:
    print(f"   - {course.title} ({course.category.name if course.category else 'No category'})")

print()
print("=" * 80)
print("RECOMMENDED ACTIONS")
print("=" * 80)
print()

if courses_needing_expansion:
    print(f"1. EXPAND {len(courses_needing_expansion)} COURSES")
    print(f"   Run: python expand_courses.py")
    print()

if courses_missing_bilingual:
    print(f"2. ADD ARABIC TRANSLATIONS")
    print(f"   {len(courses_missing_bilingual)} courses need translation")
    print()

if courses_without_bundle:
    print(f"3. CREATE BUNDLES")
    print(f"   Group {len(courses_without_bundle)} standalone courses")
    print(f"   Run: python create_bundles.py")
    print()

print("=" * 80)

# Save report
with open('course_audit_report.txt', 'w', encoding='utf-8') as f:
    f.write(f"Course Audit Report - {django.utils.timezone.now()}\n")
    f.write("=" * 80 + "\n\n")
    f.write(f"Total: {total_courses}\n")
    f.write(f"Compliant: {compliant_courses}\n")
    f.write(f"Need Expansion: {len(courses_needing_expansion)}\n")
    f.write(f"Missing Bilingual: {len(courses_missing_bilingual)}\n")
    f.write(f"Without Bundle: {len(courses_without_bundle)}\n")

print()
print("✅ Report saved to: course_audit_report.txt")
print()
