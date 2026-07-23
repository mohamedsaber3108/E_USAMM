#!/bin/bash
set -e

echo "=== E-USAM Backend Starting ==="

echo "Running migrations..."
uv run python manage.py migrate --noinput

echo "Collecting static files..."
uv run python manage.py collectstatic --noinput 2>/dev/null || true

echo "Loading sample data..."
uv run python manage.py load_sample_courses 2>/dev/null || true

echo "Seeding simulation data..."
uv run python manage.py seed_simulations 2>/dev/null || true

echo "Creating superuser if not exists..."
uv run python manage.py shell -c "
from api.users.models import User
if not User.objects.filter(is_superuser=True).exists():
    User.objects.create_superuser(email='admin@usam.com', password='admin123', first_name='Admin', last_name='USAM')
    print('Superuser created: admin@usam.com / admin123')
else:
    print('Superuser already exists')
" 2>/dev/null || true

echo "=== Starting Gunicorn ==="
exec uv run gunicorn config.wsgi:application \
    --bind 0.0.0.0:8000 \
    --workers 3 \
    --timeout 120 \
    --access-logfile - \
    --error-logfile -
