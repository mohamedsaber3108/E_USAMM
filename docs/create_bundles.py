#!/usr/bin/env python
"""
Automatic Bundle Organization Script

Groups standalone courses into appropriate learning bundles:
- Analyzes course content and categories
- Creates meaningful bundle groupings
- Ensures logical progression (beginner → advanced)
- Generates bilingual bundle titles and descriptions
- Links related courses together
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.production')
import django
django.setup()

from api.courses.models import Course, CourseBundle, CourseCategory
from django.db.models import Count
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

print("=" * 80)
print("AUTOMATIC BUNDLE ORGANIZATION")
print("Groups related courses into learning bundles")
print("=" * 80)
print()

# Configuration
DRY_RUN = False  # Set to True to preview without creating bundles
MIN_COURSES_PER_BUNDLE = 2
MAX_COURSES_PER_BUNDLE = 8

# Find courses without bundles
unbundled_courses = Course.objects.annotate(
    bundle_count=Count('bundles')
).filter(bundle_count=0, status='published').order_by('category', 'difficulty')

total_unbundled = unbundled_courses.count()

print(f"📊 Found {total_unbundled} courses without bundles")
print()

if total_unbundled == 0:
    print("✅ All courses are already in bundles!")
    sys.exit(0)

# Group courses by category
courses_by_category = {}
for course in unbundled_courses:
    category_name = course.category.name if course.category else "General"
    if category_name not in courses_by_category:
        courses_by_category[category_name] = []
    courses_by_category[category_name].append(course)

print("Courses grouped by category:")
for category, courses in courses_by_category.items():
    print(f"  📁 {category}: {len(courses)} courses")
print()

# Suggested bundle structures based on common patterns
BUNDLE_SUGGESTIONS = {
    # Programming & Development
    "Programming": [
        {
            "title": "Programming Fundamentals Bundle",
            "title_ar": "حزمة أساسيات البرمجة",
            "keywords": ["python", "programming", "beginner", "fundamental", "introduction", "basics"],
            "skill_level": "beginner"
        },
        {
            "title": "Web Development Complete Path",
            "title_ar": "مسار تطوير الويب الكامل",
            "keywords": ["web", "html", "css", "javascript", "react", "frontend", "backend"],
            "skill_level": "mixed"
        },
        {
            "title": "Advanced Programming Techniques",
            "title_ar": "تقنيات البرمجة المتقدمة",
            "keywords": ["advanced", "algorithm", "data structure", "design pattern"],
            "skill_level": "advanced"
        }
    ],
    # Data Science
    "Data Science": [
        {
            "title": "Data Science Learning Path",
            "title_ar": "مسار علوم البيانات",
            "keywords": ["data", "science", "analytics", "python", "statistics"],
            "skill_level": "mixed"
        },
        {
            "title": "Machine Learning Bundle",
            "title_ar": "حزمة تعلم الآلة",
            "keywords": ["machine", "learning", "ml", "ai", "model"],
            "skill_level": "intermediate"
        }
    ],
    # Business
    "Business": [
        {
            "title": "Entrepreneurship Bundle",
            "title_ar": "حزمة ريادة الأعمال",
            "keywords": ["startup", "business", "entrepreneur", "venture"],
            "skill_level": "mixed"
        },
        {
            "title": "Business Skills Essential Pack",
            "title_ar": "حزمة المهارات التجارية الأساسية",
            "keywords": ["management", "leadership", "strategy", "marketing"],
            "skill_level": "beginner"
        }
    ],
    # Design
    "Design": [
        {
            "title": "UI/UX Design Complete Course",
            "title_ar": "دورة تصميم واجهات المستخدم الكاملة",
            "keywords": ["ui", "ux", "design", "user", "interface"],
            "skill_level": "mixed"
        }
    ],
    # Soft Skills
    "Personal Development": [
        {
            "title": "Professional Skills Bundle",
            "title_ar": "حزمة المهارات المهنية",
            "keywords": ["professional", "communication", "productivity", "time", "emotional"],
            "skill_level": "beginner"
        }
    ]
}

# Statistics
bundles_created = 0
courses_bundled = 0
created_bundles = []

# Process each category
for category_name, courses in courses_by_category.items():
    if len(courses) < MIN_COURSES_PER_BUNDLE:
        print(f"⚠️  {category_name}: Only {len(courses)} course(s), skipping bundle creation")
        print()
        continue

    print(f"📦 Processing category: {category_name} ({len(courses)} courses)")

    # Get suggested bundles for this category
    suggestions = BUNDLE_SUGGESTIONS.get(category_name, [])

    if not suggestions:
        # Create a generic bundle for this category
        suggestions = [{
            "title": f"{category_name} Learning Bundle",
            "title_ar": f"حزمة تعلم {category_name}",
            "keywords": [],
            "skill_level": "mixed"
        }]

    # Match courses to bundle suggestions
    for suggestion in suggestions:
        matching_courses = []

        # Match courses based on keywords
        for course in courses:
            course_text = f"{course.title} {course.description or ''}".lower()

            # Check if any keywords match
            if suggestion["keywords"]:
                keyword_matches = sum(1 for keyword in suggestion["keywords"]
                                    if keyword.lower() in course_text)
                if keyword_matches > 0:
                    matching_courses.append(course)
            else:
                # No specific keywords, include all courses from category
                matching_courses.append(course)

        # Create bundle if we have enough courses
        if len(matching_courses) >= MIN_COURSES_PER_BUNDLE:
            # Limit to max courses per bundle
            if len(matching_courses) > MAX_COURSES_PER_BUNDLE:
                matching_courses = matching_courses[:MAX_COURSES_PER_BUNDLE]

            print(f"  ✅ Creating: {suggestion['title']}")
            print(f"     Courses: {len(matching_courses)}")

            if not DRY_RUN:
                # Calculate estimated hours
                total_hours = sum(c.duration_hours for c in matching_courses)

                # Create bundle
                bundle = CourseBundle.objects.create(
                    title=suggestion['title'],
                    title_ar=suggestion['title_ar'],
                    description=f"Complete learning path for {category_name.lower()}. Master the fundamentals and advance your skills with this comprehensive bundle.",
                    description_ar=f"مسار تعليمي كامل لـ {category_name}. أتقن الأساسيات وطور مهاراتك مع هذه الحزمة الشاملة.",
                    domain=category_name,
                    skill_level=suggestion['skill_level'],
                    estimated_hours=total_hours,
                    is_official=True,
                    is_active=True
                )

                # Add courses to bundle
                bundle.courses.set(matching_courses)

                print(f"     Bundle ID: {bundle.id}")
                print(f"     Total hours: {total_hours}")
                print(f"     URL: https://edu.usamif.com/admin/courses/coursebundle/{bundle.id}/change/")

                bundles_created += 1
                courses_bundled += len(matching_courses)
                created_bundles.append(bundle)

                # Show course list
                for course in matching_courses:
                    print(f"       - {course.title} ({course.difficulty})")
                    # Remove from unbundled list
                    if course in courses:
                        courses.remove(course)
            else:
                # Dry run - just show what would be created
                for course in matching_courses:
                    print(f"       - {course.title} ({course.difficulty})")

            print()

# Handle remaining unbundled courses (create generic bundles)
print("=" * 80)
print("REMAINING UNBUNDLED COURSES")
print("=" * 80)
print()

for category_name, courses in courses_by_category.items():
    if len(courses) >= MIN_COURSES_PER_BUNDLE:
        print(f"📦 Creating generic bundle for: {category_name} ({len(courses)} courses)")

        if not DRY_RUN:
            total_hours = sum(c.duration_hours for c in courses)

            bundle = CourseBundle.objects.create(
                title=f"{category_name} Complete Bundle",
                title_ar=f"حزمة {category_name} الكاملة",
                description=f"Comprehensive collection of courses in {category_name}. Build your skills from beginner to advanced level.",
                description_ar=f"مجموعة شاملة من الدورات في {category_name}. طور مهاراتك من المستوى المبتدئ إلى المتقدم.",
                domain=category_name,
                skill_level="mixed",
                estimated_hours=total_hours,
                is_official=True,
                is_active=True
            )

            bundle.courses.set(courses)

            print(f"  ✅ Created bundle ID: {bundle.id}")
            print(f"     Courses: {len(courses)}")
            print(f"     Total hours: {total_hours}")
            print()

            bundles_created += 1
            courses_bundled += len(courses)

# Final Summary
print("=" * 80)
print("BUNDLE ORGANIZATION COMPLETE")
print("=" * 80)
print()

if DRY_RUN:
    print("🔍 DRY RUN MODE - No bundles were created")
    print("Set DRY_RUN = False to actually create bundles")
else:
    print(f"✅ Bundles created: {bundles_created}")
    print(f"📚 Courses bundled: {courses_bundled}")
    print()

    if bundles_created > 0:
        print("Created bundles:")
        for bundle in created_bundles:
            print(f"  - {bundle.title} ({bundle.courses.count()} courses)")

print()
print("Next steps:")
print("  1. Review bundles in admin panel")
print("  2. Adjust course groupings if needed")
print("  3. Update bundle descriptions")
print("  4. Publish bundles")

print()
print("=" * 80)
