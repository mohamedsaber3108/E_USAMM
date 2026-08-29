#!/bin/bash
set -e

echo "=== E-USAM Backend Starting ==="

echo "Running migrations..."
uv run python manage.py migrate --noinput

echo "Collecting static files..."
uv run python manage.py collectstatic --noinput 2>/dev/null || true

if [ "${SEED_ON_START}" = "true" ]; then
    echo "Loading sample data..."
    uv run python manage.py load_sample_courses 2>/dev/null || true

    echo "Seeding simulation data..."
    uv run python manage.py seed_simulations 2>/dev/null || true

    if [ -n "${DJANGO_SUPERUSER_PASSWORD}" ]; then
        echo "Creating superuser if not exists..."
        uv run python manage.py shell -c "
from api.users.models import User
import os
if not User.objects.filter(is_superuser=True).exists():
    User.objects.create_superuser(
        email=os.environ.get('DJANGO_SUPERUSER_EMAIL', 'admin@usam.com'),
        password=os.environ['DJANGO_SUPERUSER_PASSWORD'],
        first_name='Admin',
        last_name='USAM'
    )
    print('Superuser created')
else:
    print('Superuser already exists')
" 2>/dev/null || true
    else
        echo "Skipping superuser creation (DJANGO_SUPERUSER_PASSWORD not set)"
    fi
else
    echo "Skipping seed data (SEED_ON_START != true)"
fi

echo "=== Starting Gunicorn ==="
exec uv run gunicorn config.wsgi:application \
    --bind 0.0.0.0:8000 \
    --workers 3 \
    --timeout 120 \
    --access-logfile - \
    --error-logfile -
