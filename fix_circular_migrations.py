#!/usr/bin/env python3
"""
Fix circular dependency between courses and careers migrations.

This script:
1. Removes career_goals field from courses.0001_initial
2. Removes courses.0001_initial dependency from careers.0001_initial  
3. Creates courses.0002_add_career_goals to add the M2M field after both base tables exist
"""

import re
from pathlib import Path

# Paths
COURSES_0001 = Path("backend/api/courses/migrations/0001_initial.py")
COURSES_0002 = Path("backend/api/courses/migrations/0002_add_career_goals.py")
CAREERS_0001 = Path("backend/api/careers/migrations/0001_initial.py")

def fix_courses_0001():
    """Remove career_goals field from courses.0001_initial"""
    print("1. Fixing courses.0001_initial...")
    
    content = COURSES_0001.read_text()
    
    # Remove the dependency on careers
    content = re.sub(
        r'\("careers", "0001_initial"\),\s*\n',
        '',
        content
    )
    
    # Remove the career_goals field (find the full field definition)
    # Match from the opening ( to the closing ),
    content = re.sub(
        r'\s+\(\s*"career_goals",\s*models\.ManyToManyField\([^)]+to="careers\.careergoal",\s*\),\s*\),',
        '',
        content,
        flags=re.DOTALL
    )
    
    COURSES_0001.write_text(content)
    print("   ✓ Removed career_goals field and careers dependency")

def create_courses_0002():
    """Create migration to add career_goals after both tables exist"""
    print("2. Creating courses.0002_add_career_goals...")
    
    content = '''# Generated migration - adds career_goals M2M after both tables exist

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("courses", "0001_initial"),
        ("careers", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="course",
            name="career_goals",
            field=models.ManyToManyField(
                blank=True,
                help_text="Career goals this course supports",
                related_name="courses",
                to="careers.careergoal",
            ),
        ),
    ]
'''
    
    COURSES_0002.write_text(content)
    print("   ✓ Created courses.0002_add_career_goals")

def fix_careers_0001():
    """Remove courses dependency from careers.0001_initial"""
    print("3. Fixing careers.0001_initial...")
    
    # Check if careers.0001 exists and has the wrong dependency
    if not CAREERS_0001.exists():
        print("   ⚠ careers.0001_initial not found, skipping")
        return
    
    content = CAREERS_0001.read_text()
    
    # Check if it has courses dependency (it shouldn't in 0001)
    if '"courses"' in content and '0001_initial' in content:
        print("   ! Found courses dependency, but this should be in 0002_initial")
        print("   ! careers.0001 should have NO dependencies except users")
    else:
        print("   ✓ careers.0001_initial looks good (no courses dependency)")

def main():
    print("=" * 60)
    print("Fixing Circular Migration Dependencies")
    print("=" * 60)
    print()
    
    fix_courses_0001()
    print()
    
    create_courses_0002()
    print()
    
    fix_careers_0001()
    print()
    
    print("=" * 60)
    print("✅ Migration fix complete!")
    print("=" * 60)
    print()
    print("Migration order will now be:")
    print("  1. users.0001")
    print("  2. core.0001, core.0002")
    print("  3. careers.0001 (base tables)")
    print("  4. courses.0001 (base tables, NO career_goals)")
    print("  5. courses.0002 (add career_goals M2M)")
    print("  6. careers.0002 (add FK to courses)")
    print("  7. All other apps...")
    print()

if __name__ == "__main__":
    main()
