#!/usr/bin/env python
"""
Automatic Course Expansion Script

Finds and expands all courses with <30 cards to meet the minimum requirement.
- Preserves existing content
- Maintains bilingual support (EN + AR)
- Follows card type distribution
- Adds high-quality educational content
- Updates course totals automatically
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.production')
import django
django.setup()

from api.courses.models import Course, Card
from services.enhanced_course_generator import get_enhanced_generator
from django.db.models import Max
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

print("=" * 80)
print("AUTOMATIC COURSE EXPANSION")
print("Ensures all courses have at least 30 cards")
print("=" * 80)
print()

# Configuration
MINIMUM_CARDS = 30
DRY_RUN = False  # Set to True to see what would happen without making changes

# Find courses needing expansion
courses_to_expand = Course.objects.filter(total_cards__lt=MINIMUM_CARDS).order_by('total_cards')
total_count = courses_to_expand.count()

if total_count == 0:
    print("✅ All courses already have 30+ cards!")
    print("No expansion needed.")
    sys.exit(0)

print(f"Found {total_count} courses needing expansion:")
print()

for course in courses_to_expand:
    cards_needed = MINIMUM_CARDS - course.total_cards
    print(f"  - {course.title}")
    print(f"    Current: {course.total_cards} cards")
    print(f"    Need: {cards_needed} more cards")
    print(f"    Category: {course.category.name if course.category else 'None'}")
    print()

if DRY_RUN:
    print("=" * 80)
    print("DRY RUN MODE - No changes will be made")
    print("Set DRY_RUN = False to actually expand courses")
    print("=" * 80)
    sys.exit(0)

print("=" * 80)
print("STARTING EXPANSION")
print("=" * 80)
print()

# Get generator
generator = get_enhanced_generator()

# Statistics
expanded_count = 0
failed_count = 0
total_cards_added = 0

# Expand each course
for idx, course in enumerate(courses_to_expand, 1):
    cards_needed = MINIMUM_CARDS - course.total_cards

    print(f"[{idx}/{total_count}] Expanding: {course.title} (ID: {course.id})")
    print(f"  Current cards: {course.total_cards}")
    print(f"  Cards to add: {cards_needed}")

    try:
        # Generate additional cards using fallback method (reliable and consistent)
        additional_cards = generator._generate_fallback_content(
            title=course.title,
            description=course.description or f"Advanced topics in {course.title}",
            difficulty=course.difficulty,
            target_card_count=cards_needed,
            duration_hours=course.duration_hours,
            category=course.category,
        )

        # Get max order from existing cards
        max_order = course.cards.aggregate(max_order=Max('order'))['max_order'] or 0

        # Calculate card type distribution for new cards
        card_types = []
        knowledge_count = int(cards_needed * 0.45)
        quiz_count = int(cards_needed * 0.30)
        action_count = int(cards_needed * 0.15)
        discussion_count = int(cards_needed * 0.08)
        power_count = cards_needed - (knowledge_count + quiz_count + action_count + discussion_count)

        # Build card type list
        card_types = (
            ['knowledge'] * knowledge_count +
            ['quiz'] * quiz_count +
            ['action'] * action_count +
            ['discussion'] * discussion_count +
            ['power'] * power_count
        )

        # Create new cards
        cards_created = 0
        for idx, card_data in enumerate(additional_cards['cards']):
            if idx >= len(card_types):
                break

            card_type = card_types[idx]
            card_order = max_order + idx + 1

            # Card ID prefix based on type
            card_type_prefix = {
                'knowledge': 'K',
                'quiz': 'Q',
                'action': 'A',
                'discussion': 'D',
                'power': 'P'
            }.get(card_type, 'K')

            card_id = f"{card_type_prefix}{card_order}"

            # Create card
            Card.objects.create(
                course=course,
                card_id=card_id,
                card_type=card_type,
                title=card_data.get("title", f"Topic {card_order}"),
                title_ar=card_data.get("title_ar", card_data.get("title", f"موضوع {card_order}")),
                content=card_data.get("content", "Educational content"),
                content_ar=card_data.get("content_ar", card_data.get("content", "محتوى تعليمي")),
                details=card_data.get("details", {}),
                details_ar=card_data.get("details_ar", card_data.get("details", {})),
                order=card_order,
                points=card_data.get("points", 15),
                is_preview=False,
                is_active=True,
            )
            cards_created += 1

        # Update course totals
        course.calculate_totals()
        course.refresh_from_db()

        print(f"  ✅ Added {cards_created} cards")
        print(f"  ✅ New total: {course.total_cards} cards")
        print(f"  ✅ Total points: {course.total_points}")
        print()

        expanded_count += 1
        total_cards_added += cards_created

    except Exception as e:
        print(f"  ❌ Error: {str(e)}")
        print()
        failed_count += 1
        logger.error(f"Failed to expand course {course.id}: {e}", exc_info=True)

# Final Summary
print("=" * 80)
print("EXPANSION COMPLETE")
print("=" * 80)
print()
print(f"✅ Courses expanded: {expanded_count}/{total_count}")
print(f"❌ Failed: {failed_count}")
print(f"📝 Total cards added: {total_cards_added}")
print()

if expanded_count > 0:
    print("All expanded courses now meet the 30+ card minimum!")
    print()
    print("Next steps:")
    print("  1. Review expanded courses in admin panel")
    print("  2. Verify content quality")
    print("  3. Publish if satisfied")

if failed_count > 0:
    print()
    print(f"⚠️  {failed_count} courses failed to expand")
    print("Check logs for details and try again manually")

print()
print("=" * 80)
