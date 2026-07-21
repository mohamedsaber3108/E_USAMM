# Deployment Verification Checklist

## Profile Features

### ✅ Test Profile Page
1. Navigate to: `https://edu.usamif.com/profile`
   - Should load without errors
   - Should show user info, stats, badges, certificates

### ✅ Test Edit Profile Button
1. Click "Edit Profile" button on `/profile`
   - Should navigate to `/profile/edit`
   - Should NOT show 404 error
   - Should load the same Profile page (it's the same component)

### ✅ Test Badges Page
1. Navigate to: `https://edu.usamif.com/badges`
   - Should load without errors
   - Should NOT show "c.map is not a function" error
   - Should display badges grid
   - Should show stats cards at top

### ✅ Test Connected Accounts Section
1. On `/profile` page, scroll to "Connected Accounts"
   - Should show Google and GitHub sections
   - Should show "Not connected" status
   - Should have "Connect" buttons
   - This is just UI display, no actual OAuth implemented yet

## Category Navigation

### ✅ Test Categories Page
1. Navigate to: `https://edu.usamif.com/categories`
   - Should show animated category cards ONLY
   - Should NOT show any courses directly
   - Categories should be clickable

### ✅ Test Courses Access
1. Try to navigate to: `https://edu.usamif.com/courses` (no category filter)
   - Should automatically redirect to `/categories`
   - Should NOT show a flat list of all courses

2. Click any category card
   - Should navigate to `/courses?category=X`
   - Should show ONLY courses for that category
   - Should NOT show 404 error

### ✅ Test 404 Page
1. Navigate to invalid URL: `https://edu.usamif.com/invalid-page`
   - Should show 404 page
   - "Browse Courses" button should link to `/categories` (not `/courses`)

## Common Issues & Solutions

### Issue: Still seeing 404 errors
**Solution**: Clear browser cache and service worker
```javascript
// Open browser DevTools (F12) → Application → Service Workers
// Click "Unregister" on all service workers
// Then: Application → Storage → Clear site data
// Hard refresh: Ctrl+Shift+R (Windows) or Cmd+Shift+R (Mac)
```

### Issue: "c.map is not a function" on Badges page
**Solution**: This is fixed in the latest deployment. If still seeing it:
- Check browser console for actual error
- Verify API response format (should be array or paginated object with results)

### Issue: Profile edit button still shows 404
**Solution**: Route is added. If still 404:
- Clear service worker cache (see above)
- Check that build was deployed correctly to `/var/www/eusam/`
- Verify index.html was updated with new asset hashes

## Backend API Endpoints to Verify

Make sure these endpoints are accessible:

```bash
# Test badges API
curl https://edu.usamif.com/api/v1/gamification/badges/

# Test user badges API (requires auth)
curl -H "Authorization: Bearer YOUR_TOKEN" https://edu.usamif.com/api/v1/gamification/badges/my-badges/

# Test user profile API (requires auth)
curl -H "Authorization: Bearer YOUR_TOKEN" https://edu.usamif.com/api/v1/auth/user/
```

## Deployment Commands Reference

```bash
# On server
cd ~/.openclaw/workspace-architect/E-USAM
git pull
cd frontend
npm run build
sudo cp -rf dist/* /var/www/eusam/

# Verify files were copied
ls -lah /var/www/eusam/assets/ | tail -10

# Check nginx is serving files
sudo nginx -t
sudo systemctl status nginx
```

## Files Changed in This Fix

1. **frontend/src/App.tsx** - Added `/profile/edit` route
2. **frontend/src/pages/Badges.tsx** - Fixed array handling for API response
3. **frontend/src/pages/NotFound.tsx** - Updated "Browse Courses" link to `/categories`
4. **frontend/src/pages/CourseCatalog.tsx** - Redirect to `/categories` when no filter
5. **frontend/src/components/Navbar.tsx** - Updated nav links to point to `/categories`

## Commit Reference

Latest commit: `7ecad49` - "fix: profile pages 404 errors - add /profile/edit route, fix badges data handling, update NotFound to link to /categories"
