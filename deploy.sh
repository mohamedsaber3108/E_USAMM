#!/bin/bash
set -e

echo "Deploying E-USAM..."

PROJECT_DIR="/home/ubuntu/.openclaw/workspace-architect/E-USAM"
BRANCH="${1:-main}"

cd $PROJECT_DIR
git fetch origin
git checkout $BRANCH
git pull origin $BRANCH

# Backend
echo "Backend: installing deps..."
cd $PROJECT_DIR/backend
export PATH="$HOME/.local/bin:$PATH"
uv sync 2>/dev/null || uv sync

echo "Running migrations..."
DJANGO_SETTINGS_MODULE=config.settings.production uv run python manage.py migrate --noinput

echo "Collecting static..."
DJANGO_SETTINGS_MODULE=config.settings.production uv run python manage.py collectstatic --noinput 2>/dev/null

echo "Restarting backend..."
sudo systemctl restart eusam-backend

# Frontend
echo "Building frontend..."
cd $PROJECT_DIR/frontend
npm ci --silent
VITE_API_URL=/api/v1 npm run build

echo "Deploying to nginx..."
sudo rm -rf /var/www/eusam/*
sudo cp -r dist/* /var/www/eusam/
sudo chown -R www-data:www-data /var/www/eusam

echo "Reloading nginx..."
sudo nginx -t && sudo systemctl reload nginx

echo ""
echo "Deployed! Site: https://edu.usamif.com"
