#!/bin/bash
# E-USAM Production Deployment Script
# Deploys clean migrations to production server
set -e

SERVER="${EUSAM_SSH_TARGET:?set EUSAM_SSH_TARGET to user@production-host}"
REMOTE_PATH="~/.openclaw/workspace-architect/E-USAM"

echo "========================================"
echo "E-USAM Production Deployment"
echo "========================================"
echo ""
echo "This will:"
echo "  1. Transfer migrations to server"
echo "  2. Clean old database and migrations"
echo "  3. Deploy new migrations"
echo "  4. Start all services"
echo ""
read -p "Continue? (y/N) " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "Deployment cancelled."
    exit 1
fi

echo ""
echo "Step 1: Verifying migrations package..."
if [ ! -f "migrations.tar.gz" ]; then
    echo "❌ migrations.tar.gz not found!"
    echo "Run: tar -czf migrations.tar.gz backend/api/*/migrations/*.py"
    exit 1
fi
echo "✅ migrations.tar.gz found ($(du -h migrations.tar.gz | cut -f1))"

echo ""
echo "Step 2: Transferring to server..."
scp migrations.tar.gz "$SERVER:$REMOTE_PATH/" || {
    echo "❌ Transfer failed!"
    exit 1
}
echo "✅ Transfer complete"

echo ""
echo "Step 3: Deploying on server..."
ssh -t "$SERVER" << 'ENDSSH'
set -e

cd ~/.openclaw/workspace-architect/E-USAM

echo ""
echo "=== Server Deployment ==="
echo ""

echo "3a. Stopping containers..."
docker compose --env-file .env.production down
echo "✅ Containers stopped"

echo ""
echo "3b. Cleaning database..."
docker volume rm e-usam_postgres_data 2>/dev/null && echo "✅ Database volume removed" || echo "⚠ Volume was already removed"

echo ""
echo "3c. Backing up old migrations..."
BACKUP_DIR="migration_backups/$(date +%Y%m%d_%H%M%S)"
mkdir -p "$BACKUP_DIR"
for app in ai_coach ai_workspace analytics careers core courses gamification marketing notifications onboarding simulations translation users; do
  if [ -d "backend/api/$app/migrations" ]; then
    cp -r "backend/api/$app/migrations" "$BACKUP_DIR/$app/" 2>/dev/null || true
  fi
done
echo "✅ Backup created: $BACKUP_DIR"

echo ""
echo "3d. Cleaning old migrations..."
for app in ai_coach ai_workspace analytics careers core courses gamification marketing notifications onboarding simulations translation users; do
  find "backend/api/$app/migrations" -name "*.py" ! -name "__init__.py" -delete 2>/dev/null || true
done
REMAINING=$(find backend/api/*/migrations -name "*.py" ! -name "__init__.py" | wc -l)
echo "✅ Old migrations removed (remaining: $REMAINING, should be 0)"

echo ""
echo "3e. Extracting new migrations..."
tar -xzf migrations.tar.gz -C backend/api/
NEW_COUNT=$(find backend/api/*/migrations -name "*.py" ! -name "__init__.py" | wc -l)
echo "✅ New migrations extracted ($NEW_COUNT files)"

echo ""
echo "3f. Verifying key migrations..."
ls -la backend/api/courses/migrations/0001_initial.py backend/api/courses/migrations/0002_add_career_goals.py backend/api/careers/migrations/0001_initial.py backend/api/careers/migrations/0002_initial.py
echo "✅ Key migrations verified"

echo ""
echo "3g. Building backend..."
docker compose --env-file .env.production build backend
echo "✅ Backend built"

echo ""
echo "3h. Starting all services..."
docker compose --env-file .env.production up -d
echo "✅ Services started"

echo ""
echo "3i. Waiting for database initialization..."
sleep 15

echo ""
echo "3j. Checking backend logs..."
docker compose --env-file .env.production logs backend | tail -50

echo ""
echo "=== Deployment Complete ==="
ENDSSH

echo ""
echo "========================================"
echo "✅ Deployment Successful!"
echo "========================================"
echo ""
echo "Next steps:"
echo "  1. Monitor logs:"
echo "     ssh $SERVER"
echo "     cd $REMOTE_PATH"
echo "     docker compose --env-file .env.production logs -f"
echo ""
echo "  2. Verify services:"
echo "     docker compose --env-file .env.production ps"
echo ""
echo "  3. Check migrations:"
echo "     docker compose --env-file .env.production logs backend | grep 'Applying'"
echo ""
echo "  4. Test endpoints:"
echo "     Frontend: http://[server-ip]:4000"
echo "     Backend:  http://[server-ip]:8000/api/"
echo "     Admin:    http://[server-ip]:8000/admin/"
echo "               (admin@usam.com / admin123)"
echo ""
