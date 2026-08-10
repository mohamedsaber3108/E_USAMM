#!/bin/bash
# Deploy admin dashboard updates to production

set -e

echo "🚀 Deploying Admin Dashboard Updates..."

# Server details
SERVER="ubuntu@edu.usamif.com"
SERVER_DIR="/home/ubuntu/.openclaw/workspace-architect/E-USAM"
NGINX_ROOT="/var/www/eusam"

echo "📦 Step 1: Pulling latest code on server..."
ssh $SERVER "cd $SERVER_DIR && git pull origin main"

echo "🔨 Step 2: Building frontend on server..."
ssh $SERVER "cd $SERVER_DIR/frontend && npm run build"

echo "📋 Step 3: Copying build files to nginx root..."
ssh $SERVER "sudo cp -r $SERVER_DIR/frontend/dist/* $NGINX_ROOT/"

echo "🔄 Step 4: Reloading nginx..."
ssh $SERVER "sudo systemctl reload nginx"

echo "✅ Deployment complete!"
echo "🌐 Visit: https://edu.usamif.com/control"
