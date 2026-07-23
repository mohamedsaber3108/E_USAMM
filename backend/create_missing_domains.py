#!/usr/bin/env python
"""
Quick script to create missing domains.
Run: python manage.py shell < create_missing_domains.py
"""

from api.courses.models import Domain

domains = [
    ('Project Management', 'project-management', 'Project planning, execution, and delivery'),
    ('Entrepreneurship', 'entrepreneurship', 'Startup building, fundraising, and growth'),
    ('Sales', 'sales', 'Sales strategy, pipeline management, and closing'),
    ('Human Resources', 'human-resources', 'Talent management, culture, and employee relations'),
    ('Finance', 'finance', 'Financial planning, analysis, and management'),
    ('UX/UI Design', 'ux-ui-design', 'User experience, interface design, and usability'),
]

for name, slug, desc in domains:
    domain, created = Domain.objects.get_or_create(
        slug=slug,
        defaults={'name': name, 'description': desc}
    )
    if created:
        print(f"✓ Created: {name} ({slug})")
    else:
        print(f"- Exists: {name} ({slug})")

print("\nDone! Now run: python manage.py seed_dynamic_templates")
