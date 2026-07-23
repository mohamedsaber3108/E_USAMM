#!/bin/bash
# Seed all profession data for Phase A expansion
# Run from backend directory: bash seed_all_professions.sh

echo "==================================="
echo "Phase A: Profession Expansion Seeding"
echo "==================================="

echo ""
echo "Step 1: Creating missing domains..."
python manage.py seed_missing_domains

echo ""
echo "Step 2: Creating AI configurations..."
python manage.py seed_ai_configs

echo ""
echo "Step 3: Creating profession profiles..."
python manage.py seed_profession_profiles

echo ""
echo "Step 4: Creating dynamic simulation templates..."
python manage.py seed_dynamic_templates

echo ""
echo "==================================="
echo "Phase A seeding complete!"
echo "==================================="
echo ""
echo "New professions available:"
echo "1. Marketing"
echo "2. Business Management"
echo "3. Product Management"
echo "4. Project Management ⭐ NEW"
echo "5. Entrepreneurship ⭐ NEW"
echo "6. Sales ⭐ NEW"
echo "7. Human Resources ⭐ NEW"
echo "8. Finance ⭐ NEW"
echo "9. Software Engineering ⭐ NEW"
echo "10. UX/UI Design ⭐ NEW"
echo ""
echo "Next: Restart backend and test dynamic simulations"
