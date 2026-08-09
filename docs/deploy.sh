#!/bin/bash
# E-USAM Deployment Script
# Deploys frontend changes to production

set -e  # Exit on any error

echo "=========================================="
echo "🚀 E-USAM Deployment Script"
echo "=========================================="
echo ""

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Configuration
PROJECT_DIR="$HOME/.openclaw/workspace-architect/E-USAM"
FRONTEND_DIR="$PROJECT_DIR/frontend"
DEPLOY_DIR="/var/www/eusam"

echo "📂 Project directory: $PROJECT_DIR"
echo "🌐 Deploy directory: $DEPLOY_DIR"
echo ""

# Step 1: Pull latest code
echo -e "${YELLOW}Step 1: Pulling latest code from GitHub...${NC}"
cd "$PROJECT_DIR"
git pull origin main
if [ $? -eq 0 ]; then
    echo -e "${GREEN}✅ Code pulled successfully${NC}"
else
    echo -e "${RED}❌ Failed to pull code${NC}"
    exit 1
fi
echo ""

# Step 2: Build frontend
echo -e "${YELLOW}Step 2: Building frontend...${NC}"
cd "$FRONTEND_DIR"
npm run build
if [ $? -eq 0 ]; then
    echo -e "${GREEN}✅ Frontend built successfully${NC}"
else
    echo -e "${RED}❌ Frontend build failed${NC}"
    exit 1
fi
echo ""

# Step 3: Deploy to nginx directory
echo -e "${YELLOW}Step 3: Deploying to $DEPLOY_DIR...${NC}"
sudo cp -r "$FRONTEND_DIR/dist/"* "$DEPLOY_DIR/"
if [ $? -eq 0 ]; then
    echo -e "${GREEN}✅ Files copied successfully${NC}"
else
    echo -e "${RED}❌ Failed to copy files${NC}"
    exit 1
fi
echo ""

# Step 4: Set correct permissions
echo -e "${YELLOW}Step 4: Setting permissions...${NC}"
sudo chown -R www-data:www-data "$DEPLOY_DIR"
sudo chmod -R 755 "$DEPLOY_DIR"
echo -e "${GREEN}✅ Permissions set${NC}"
echo ""

# Step 5: Restart nginx
echo -e "${YELLOW}Step 5: Restarting nginx...${NC}"
sudo systemctl restart nginx
if [ $? -eq 0 ]; then
    echo -e "${GREEN}✅ Nginx restarted${NC}"
else
    echo -e "${RED}❌ Failed to restart nginx${NC}"
    exit 1
fi
echo ""

# Verify deployment
echo "=========================================="
echo -e "${GREEN}🎉 Deployment Complete!${NC}"
echo "=========================================="
echo ""
echo "📊 Deployment Summary:"
echo "  - Source: $FRONTEND_DIR/dist"
echo "  - Target: $DEPLOY_DIR"
echo "  - Status: ✅ Success"
echo ""
echo "🌐 Website: https://edu.usamif.com"
echo ""
echo "⚠️  Remember to clear browser cache:"
echo "  - Press Ctrl+Shift+R (hard refresh)"
echo "  - Or use Incognito mode"
echo ""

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
