#!/bin/bash
# Deploy Phase 2 - Run this on server

echo "🚀 Deploying Phase 2..."
echo ""

cd ~/.openclaw/workspace-architect/E-USAM

echo "📥 Pulling latest changes from GitHub..."
git pull origin main

echo ""
echo "🔨 Building frontend..."
cd frontend
npm run build

echo ""
echo "📦 Deploying to production..."
sudo rm -rf /var/www/eusam/*
sudo cp -r dist/* /var/www/eusam/

echo ""
echo "🔄 Reloading Nginx..."
sudo systemctl reload nginx

echo ""
echo "✅ Phase 2 Deployment Complete!"
echo ""
echo "🧪 Test these features:"
echo "  1. Profile page → Check 'Learning Paths' section"
echo "  2. Complete a course → See certificate in modal"
echo "  3. Landing page → Character with 3 FAQ scenarios"
echo "  4. Navbar → All icons visible and animated"
echo ""
echo "📖 Documentation:"
echo "  - PHASE2_COMPLETE.md - Feature details"
echo "  - IMPLEMENTATION_PHASES.md - Full guide"
echo "  - PROGRESS_SUMMARY.md - Status tracking"
