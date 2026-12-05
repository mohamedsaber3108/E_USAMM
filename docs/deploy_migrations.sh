#!/bin/bash
set -e

echo "=========================================="
echo "E-USAM Production Migration Deployment"
echo "=========================================="
echo ""

SERVER="${EUSAM_SSH_TARGET:?set EUSAM_SSH_TARGET to user@production-host}"
REMOTE_PATH="~/.openclaw/workspace-architect/E-USAM"

echo "Step 1: Packaging migrations..."
cd backend/api
tar -czf ../../migrations.tar.gz */migrations/*.py
cd ../..
echo "  [OK] Migrations packaged"

echo ""
echo "Step 2: Transferring to server..."
scp migrations.tar.gz "$SERVER:$REMOTE_PATH/"
echo "  [OK] Migrations transferred"

echo ""
echo "Step 3: Deploying on server..."
ssh "$SERVER" << 'ENDSSH'
set -e

cd ~/.openclaw/workspace-architect/E-USAM

echo "  - Stopping containers..."
docker compose --env-file .env.production down

echo "  - Removing PostgreSQL volume..."
docker volume rm e-usam_postgres_data 2>/dev/null || echo "    Volume already removed"

echo "  - Backing up old migrations..."
mkdir -p migration_backups/$(date +%Y%m%d_%H%M%S)
cp -r backend/api/*/migrations migration_backups/$(date +%Y%m%d_%H%M%S)/ 2>/dev/null || true

echo "  - Cleaning old migrations..."
find backend/api/*/migrations -name "*.py" ! -name "__init__.py" -delete 2>/dev/null || true

echo "  - Extracting new migrations..."
tar -xzf migrations.tar.gz -C backend/api/

echo "  - Building and starting containers..."
docker compose --env-file .env.production up -d --build

echo "  - Waiting for database..."
sleep 10

echo "  - Checking migration status..."
docker compose --env-file .env.production logs backend | tail -50

echo ""
echo "=========================================="
echo "[SUCCESS] Deployment complete!"
echo "=========================================="
ENDSSH

rm migrations.tar.gz

echo ""
echo "To verify deployment:"
echo "  ssh $SERVER"
echo "  cd $REMOTE_PATH"
echo "  docker compose --env-file .env.production logs backend -f"
echo "  docker compose --env-file .env.production ps"
echo ""
