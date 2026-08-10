#!/bin/bash
# Fix nginx to serve React app for /control route

echo "🔧 Adding /control route to nginx configuration..."

# Find nginx config file
NGINX_CONF=$(find /etc/nginx -name "*.conf" -type f | grep -E "(edu.usamif|default)" | head -1)

if [ -z "$NGINX_CONF" ]; then
  echo "❌ Could not find nginx config file"
  echo "Please manually add this to your nginx server block:"
  echo ""
  echo "location /control {"
  echo "  try_files \$uri /index.html;"
  echo "}"
  exit 1
fi

echo "📝 Found config: $NGINX_CONF"

# Check if /control location already exists
if grep -q "location /control" "$NGINX_CONF"; then
  echo "✅ /control location already exists in nginx config"
else
  echo "➕ Adding /control location block..."

  # Backup original config
  sudo cp "$NGINX_CONF" "${NGINX_CONF}.backup.$(date +%Y%m%d_%H%M%S)"

  # Add location block before the last closing brace
  sudo sed -i '/^}/i \
    # React admin control center\
    location /control {\
        try_files $uri /index.html;\
    }\
' "$NGINX_CONF"

  echo "✅ Added /control location block"
fi

# Test nginx config
echo "🧪 Testing nginx configuration..."
sudo nginx -t

if [ $? -eq 0 ]; then
  echo "✅ Nginx configuration is valid"
  echo "🔄 Reloading nginx..."
  sudo systemctl reload nginx
  echo "✅ Done! Visit https://edu.usamif.com/control"
else
  echo "❌ Nginx configuration test failed"
  echo "Restoring backup..."
  sudo cp "${NGINX_CONF}.backup."* "$NGINX_CONF"
  exit 1
fi
