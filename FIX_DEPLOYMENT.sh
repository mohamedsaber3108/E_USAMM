#!/bin/bash
# NUCLEAR OPTION - Complete clean deployment
# Run this on the server if character still not showing

echo "🔥 NUCLEAR DEPLOYMENT - Complete Clean Build"
echo "This will force everything to rebuild from scratch"
echo ""
read -p "Press Enter to continue..."

cd ~/.openclaw/workspace-architect/E-USAM

echo ""
echo "📥 Step 1: Force pull from GitHub..."
git fetch origin
git reset --hard origin/main
git clean -fd

echo ""
echo "📋 Current commit:"
git log --oneline -1

echo ""
echo "🗑️  Step 2: Cleaning build caches..."
cd frontend
rm -rf dist
rm -rf node_modules/.vite
rm -rf node_modules/.cache

echo ""
echo "🔨 Step 3: Fresh build..."
npm run build

echo ""
echo "📦 Step 4: Deploy to production..."
sudo rm -rf /var/www/eusam/*
sudo cp -r dist/* /var/www/eusam/

echo ""
echo "🔐 Step 5: Fix permissions..."
sudo chown -R www-data:www-data /var/www/eusam/
sudo chmod -R 755 /var/www/eusam/

echo ""
echo "⚙️  Step 6: Update Nginx config for no-cache..."
sudo tee /etc/nginx/sites-available/eusam-nocache.conf > /dev/null << 'EOF'
# Temporary no-cache config for testing
location / {
    try_files $uri $uri/ /index.html;
    add_header Cache-Control "no-cache, no-store, must-revalidate, max-age=0";
    add_header Pragma "no-cache";
    add_header Expires "0";
}
EOF

echo ""
echo "🔄 Step 7: Reload Nginx..."
sudo systemctl reload nginx

echo ""
echo "✅ DEPLOYMENT COMPLETE!"
echo ""
echo "🧪 NOW TEST:"
echo "1. Close ALL browser windows with the site"
echo "2. Clear ALL browser cache (Ctrl+Shift+Delete)"
echo "3. Open NEW incognito window (Ctrl+Shift+N)"
echo "4. Go to: https://edu.usamif.com"
echo "5. Open DevTools (F12)"
echo "6. Go to Console tab"
echo "7. Wait 5 seconds"
echo "8. Character MUST appear on bottom-right"
echo ""
echo "If character STILL doesn't appear, run this in browser console:"
echo "window.dispatchEvent(new CustomEvent('platform:character', { detail: { type: 'landing_welcome' } }));"
echo ""
echo "📊 Built files:"
ls -lh /var/www/eusam/index.html
echo ""
echo "📦 Bundle file:"
ls -lh /var/www/eusam/assets/index-*.js | tail -1
