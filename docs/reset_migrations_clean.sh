#!/bin/bash
set -e

echo "=========================================="
echo "E-USAM Migration Clean Reset"
echo "=========================================="
echo ""

# Backup
echo "Step 1: Creating backup..."
mkdir -p migration_backups/$(date +%Y%m%d_%H%M%S)
cp -r backend/api/*/migrations migration_backups/$(date +%Y%m%d_%H%M%S)/ 2>/dev/null || true
echo "✓ Backup created"

# Clean migrations
echo ""
echo "Step 2: Cleaning all migrations..."
find backend/api/*/migrations -name "*.py" ! -name "__init__.py" -delete
echo "✓ Migrations cleaned"

# Remove local database
echo ""
echo "Step 3: Removing local database..."
rm -f backend/db.sqlite3 backend/db.sqlite3-*
echo "✓ Database removed"

# Regenerate migrations
echo ""
echo "Step 4: Regenerating migrations..."
cd backend

# Phase 1: Core apps (no cross-app deps)
echo "  - users, core..."
uv run python manage.py makemigrations users core

# Phase 2: Base models for careers and courses (without cross-refs)
echo "  - careers (base)..."
uv run python manage.py makemigrations careers

echo "  - courses (base)..."
uv run python manage.py makemigrations courses

# Phase 3: All other apps
echo "  - remaining apps..."
uv run python manage.py makemigrations

echo "✓ Migrations generated"

# Apply migrations
echo ""
echo "Step 5: Applying migrations..."
uv run python manage.py migrate

echo "✓ Migrations applied"

# Create superuser
echo ""
echo "Step 6: Creating superuser..."
uv run python manage.py shell -c "
from api.users.models import User
if not User.objects.filter(email='admin@usam.com').exists():
    User.objects.create_superuser(email='admin@usam.com', password='admin123', first_name='Admin', last_name='USAM')
    print('✓ Superuser created: admin@usam.com / admin123')
else:
    print('✓ Superuser already exists')
"

# Load sample data
echo ""
echo "Step 7: Loading sample data..."
uv run python manage.py load_sample_courses || echo "Note: load_sample_courses command not found or failed"
uv run python manage.py seed_simulations || echo "Note: seed_simulations command not found or failed"
echo "✓ Sample data loaded"

cd ..

echo ""
echo "=========================================="
echo "✅ Migration reset complete!"
echo "=========================================="
echo ""
echo "Next steps:"
echo "  1. Test locally: cd backend && uv run python manage.py runserver"
echo "  2. Test admin: http://localhost:8000/admin"
echo "  3. Deploy to production:"
echo "     ssh to server, copy new migrations, rebuild containers"
echo ""
