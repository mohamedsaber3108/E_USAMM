# Debug: Why Character Not Appearing

## Check on Server

Run these commands on your server to diagnose:

```bash
# 1. Check current commit
cd ~/.openclaw/workspace-architect/E-USAM
git log --oneline -1
# Should show: 302ab56 docs: Phase 2 completion summary

# 2. Check if PlatformCharacter file exists
ls -la frontend/src/components/PlatformCharacter.tsx
# Should exist

# 3. Check if it's imported in App.tsx
grep -n "PlatformCharacter" frontend/src/App.tsx
# Should show lines 17 and 198

# 4. Check the built bundle
ls -lh /var/www/eusam/assets/index-*.js
# Note the filename

# 5. Search for character in bundle
grep -o "platform:character" /var/www/eusam/assets/index-*.js | head -5
# Should find matches

# 6. Check build date
ls -lh /var/www/eusam/index.html
# Should be recent (today)
```

## If Character Still Not Appearing

### Option 1: Force Clean Build
```bash
cd ~/.openclaw/workspace-architect/E-USAM/frontend

# Clear all caches
rm -rf node_modules/.vite
rm -rf dist

# Rebuild
npm run build

# Redeploy
sudo rm -rf /var/www/eusam/*
sudo cp -r dist/* /var/www/eusam/

# Reload nginx
sudo systemctl reload nginx
```

### Option 2: Check Browser Cache
```bash
# On the server, update Nginx cache headers
sudo nano /etc/nginx/sites-available/eusam

# Add or update:
location / {
    try_files $uri $uri/ /index.html;
    add_header Cache-Control "no-cache, no-store, must-revalidate";
}

# Reload
sudo systemctl reload nginx
```

Then in your browser:
1. Open incognito mode (Ctrl+Shift+N)
2. Go to https://edu.usamif.com
3. Open DevTools (F12)
4. Go to Network tab
5. Hard refresh (Ctrl+Shift+R)
6. Check if index-*.js is loaded fresh

### Option 3: Check if Character Component Has Errors
In browser console (F12):
```javascript
// Check if component exists
console.log('Testing character...');
window.dispatchEvent(new CustomEvent('platform:character', {
  detail: { type: 'course_completed', data: { title: 'Test' } }
}));
// Should show character if it's loaded
```

### Option 4: Check Git Status on Server
```bash
cd ~/.openclaw/workspace-architect/E-USAM

# Current commit
git log --oneline -3
# Should show:
# 302ab56 docs: Phase 2 completion summary
# 5173620 feat: Phase 2 enhancements
# b845e25 docs: add comprehensive progress summary

# Any uncommitted changes?
git status
# Should say "nothing to commit, working tree clean"

# Is remote ahead?
git fetch
git log HEAD..origin/main --oneline
# Should show nothing (up to date)
```

## Common Issues

### Issue 1: Wrong Commit Deployed
**Symptom:** Git says "Already up to date" but changes not visible

**Fix:**
```bash
# Force pull
git fetch origin
git reset --hard origin/main

# Rebuild
cd frontend
npm run build
sudo rm -rf /var/www/eusam/*
sudo cp -r dist/* /var/www/eusam/
sudo systemctl reload nginx
```

### Issue 2: Build Not Updated
**Symptom:** `npm run build` succeeds but same files

**Fix:**
```bash
# Clear everything
cd frontend
rm -rf dist node_modules/.vite

# Fresh build
npm run build

# Check file hash changed
ls -la dist/assets/index-*.js
# Filename should be different from before
```

### Issue 3: Browser Aggressive Caching
**Symptom:** Everything deployed correctly but browser shows old version

**Fix:**
1. Close ALL browser tabs with the site
2. Clear browser cache completely (Ctrl+Shift+Delete → Everything)
3. Open NEW incognito window (Ctrl+Shift+N)
4. Go to site
5. Open DevTools first (F12)
6. Check "Disable cache" in Network tab
7. Then reload page

### Issue 4: CDN/Proxy Caching
**Symptom:** Even incognito shows old version

**Fix:**
```bash
# Check if there's a CDN
curl -I https://edu.usamif.com
# Look for "X-Cache" or "CF-Cache-Status" headers

# If using Cloudflare or similar:
# - Go to dashboard
# - Purge cache for the domain
```

## Verification Steps

After fixing, verify:

1. **Check bundle hash:**
```bash
# On server
cat /var/www/eusam/index.html | grep "index-"
# Note the hash (e.g., index-CzIRxra7.js)
```

2. **Check in browser:**
- Open DevTools (F12) → Network tab
- Load page
- Find the index-*.js file
- Hash should match server file

3. **Check console errors:**
- F12 → Console tab
- Look for any red errors
- Especially React errors or import errors

4. **Force character to show:**
```javascript
// In console
window.dispatchEvent(new CustomEvent('platform:character', {
  detail: { type: 'landing_welcome' }
}));
```

## Quick Test Script

Run this on server:
```bash
#!/bin/bash
echo "=== Git Status ==="
cd ~/.openclaw/workspace-architect/E-USAM
git log --oneline -1
echo ""

echo "=== Character File Exists? ==="
ls frontend/src/components/PlatformCharacter.tsx && echo "YES" || echo "NO"
echo ""

echo "=== Imported in App.tsx? ==="
grep -c "PlatformCharacter" frontend/src/App.tsx
echo ""

echo "=== Production Files ==="
ls -lh /var/www/eusam/index.html
echo ""

echo "=== In Bundle? ==="
grep -o "platform:character" /var/www/eusam/assets/index-*.js | wc -l
echo ""
```

## If STILL Not Working

The issue is likely one of:
1. Browser cache too aggressive (use incognito + disable cache)
2. Wrong commit deployed (force git reset)
3. Build cache issue (delete dist folder)
4. React component error (check browser console)

Try the "Nuclear Option":
```bash
# On server
cd ~/.openclaw/workspace-architect/E-USAM
git fetch origin
git reset --hard origin/main
cd frontend
rm -rf dist node_modules/.vite
npm run build
sudo rm -rf /var/www/eusam/*
sudo cp -r dist/* /var/www/eusam/
sudo systemctl reload nginx
echo "Done - test in NEW incognito window"
```

Then in browser:
1. Close ALL tabs
2. Clear ALL cache (Ctrl+Shift+Delete → Everything → Clear)
3. Open NEW incognito window
4. Open DevTools (F12)
5. Go to Network tab → Check "Disable cache"
6. Visit site
7. Wait 5 seconds on landing page
8. Character MUST appear

If it still doesn't appear after this, there's a code bug we need to fix.
