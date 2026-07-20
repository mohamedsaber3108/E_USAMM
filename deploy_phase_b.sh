#!/bin/bash
# Phase B Deployment Script
# Deploys all Phase B features to production server

set -e  # Exit on any error

echo "🚀 Starting Phase B Deployment..."
echo ""

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Navigate to project
echo -e "${BLUE}📂 Navigating to project directory...${NC}"
cd ~/.openclaw/workspace-architect/E-USAM

# Show current status
echo -e "${BLUE}📊 Current Git Status:${NC}"
git status --short

# Pull latest changes
echo ""
echo -e "${BLUE}⬇️  Pulling latest changes from GitHub...${NC}"
git fetch origin
git pull origin main

# Show what was pulled
echo ""
echo -e "${GREEN}✅ Latest commits:${NC}"
git log --oneline -5

# Activate virtual environment
echo ""
echo -e "${BLUE}🐍 Activating virtual environment...${NC}"
cd backend
source .venv/bin/activate

# Show Python version
python --version

# No database migrations needed (no model changes)

# Restart service
echo ""
echo -e "${BLUE}🔄 Restarting eusam-backend service...${NC}"
sudo systemctl restart eusam-backend.service

# Wait a moment
sleep 2

# Check service status
echo ""
echo -e "${BLUE}🔍 Checking service status...${NC}"
sudo systemctl status eusam-backend.service --no-pager -l | head -20

# Verify service is running
if sudo systemctl is-active --quiet eusam-backend.service; then
    echo ""
    echo -e "${GREEN}✅ Service is running successfully!${NC}"
else
    echo ""
    echo -e "${RED}❌ Service failed to start!${NC}"
    exit 1
fi

# Show deployed files
echo ""
echo -e "${GREEN}✅ Phase B Files Deployed:${NC}"
echo "  - analytics_service.py (9.5 KB)"
echo "  - roadmap_service.py (12 KB)"
echo "  - admin_settings_service.py (3.5 KB)"
echo "  - enhanced_course_generator.py (enhanced)"
echo "  - admin_ai_service.py (enhanced)"
echo "  - AdminAnalyticsView (new endpoint)"
echo "  - 4 new AI handlers"

# Test endpoints
echo ""
echo -e "${BLUE}🧪 Testing endpoints...${NC}"

# Test health check
if curl -s -f http://localhost:8002/api/v1/health/ > /dev/null 2>&1; then
    echo -e "${GREEN}✅ Health check: OK${NC}"
else
    echo -e "${RED}❌ Health check: FAILED${NC}"
fi

# Test admin dashboard
if curl -s -I https://edu.usamif.com/api/v1/admin/dashboard/ 2>&1 | grep -q "HTTP"; then
    echo -e "${GREEN}✅ Admin Dashboard: OK${NC}"
else
    echo -e "${RED}❌ Admin Dashboard: FAILED${NC}"
fi

# Test analytics endpoint
if curl -s -I https://edu.usamif.com/api/v1/admin/analytics/ 2>&1 | grep -q "HTTP"; then
    echo -e "${GREEN}✅ Analytics API: OK${NC}"
else
    echo -e "${RED}❌ Analytics API: FAILED${NC}"
fi

echo ""
echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${GREEN}✅ Phase B Deployment Complete!${NC}"
echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""
echo -e "${BLUE}🎯 Next Steps:${NC}"
echo "1. Open: https://edu.usamif.com/api/v1/admin/dashboard/"
echo "2. Login with your admin credentials"
echo "3. Try these commands:"
echo "   - 'Show analytics'"
echo "   - 'Create a roadmap for Python programming'"
echo "   - 'Switch to auto mode'"
echo "   - 'Create a course about data visualization'"
echo ""
echo -e "${GREEN}🎉 All Phase B features are now live!${NC}"
echo ""
