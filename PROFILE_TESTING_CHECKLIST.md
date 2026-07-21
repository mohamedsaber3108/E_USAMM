# Profile Page - Complete Testing Checklist

## Pre-Test Setup
1. **Clear Browser Cache**
   - Press `F12` → Application → Service Workers → Unregister all
   - Application → Storage → Clear site data
   - Hard refresh: `Ctrl+Shift+R`

2. **Login Required**
   - Profile page requires authentication
   - Login at: https://edu.usamif.com/login

## Feature 1: Profile Page Loads ✅
**Test:** Navigate to https://edu.usamif.com/profile

**Expected:**
- ✅ Page loads without 404 error
- ✅ Shows user avatar with initials
- ✅ Shows full name and email
- ✅ Shows level badge and XP
- ✅ Shows level progress bar

**Backend API Called:**
- `GET /api/v1/auth/user/` - User profile data
- `GET /api/v1/analytics/my-stats/` - Stats (XP, level, courses completed, streak)

---

## Feature 2: Edit Profile Button ✅
**Test:** Click "Edit Profile" button on `/profile`

**Expected:**
- ✅ Navigates to `/profile/edit`
- ✅ Does NOT show 404 error
- ✅ Loads the same Profile page component

**Note:** The `/profile/edit` route now exists in `App.tsx` and points to the same `<Profile />` component.

---

## Feature 3: Personal Information Section ✅
**Test:** Scroll to "Personal Information" section

**Expected:**
- ✅ Shows First Name
- ✅ Shows Last Name  
- ✅ Shows Email with "Verified" badge

**Data Source:** `/api/v1/auth/user/` response

---

## Feature 4: Security Section ✅
**Test:** Check "Security" section

**Expected:**
- ✅ Shows masked password (••••••••)
- ✅ "Change Password" button present
- ✅ Clicking button navigates to `/auth/password/reset`

---

## Feature 5: Connected Accounts Section ✅
**Test:** Check "Connected Accounts" section

**Expected:**
- ✅ Shows Google account option with icon
- ✅ Shows "Not connected" status
- ✅ Shows "Connect" button
- ✅ Shows GitHub account option with icon  
- ✅ Shows "Not connected" status
- ✅ Shows "Connect" button

**Note:** This is UI-only display. OAuth integration not implemented yet. Buttons are placeholders.

---

## Feature 6: Achievements Section ✅
**Test:** Check "Achievements" section

**Expected:**
- ✅ Shows 4 stat cards:
  - Total XP
  - Level number
  - Courses Completed
  - Current Streak
- ✅ Shows "Recent Badges" with badge icons
- ✅ "View All Badges" button navigates to `/badges`

**Backend APIs Called:**
- `GET /api/v1/analytics/my-stats/` - Stats data
- `GET /api/v1/gamification/my-badges/` - User's earned badges

---

## Feature 7: Learning Paths Section ✅
**Test:** Check "My Learning Paths" section

**Expected:**
- ✅ Shows enrolled bundles (if any)
- ✅ Each bundle shows:
  - Title
  - Number of courses
  - Progress bar
  - Enrolled count / Total count
- ✅ "View All Learning Paths" button navigates to `/my-learning`

**Backend API Called:**
- `GET /api/v1/courses/bundles/my-bundles/` - User's enrolled bundles

**If No Bundles:** Section doesn't appear (conditional rendering)

---

## Feature 8: Certificates Section ✅
**Test:** Check "Certificates" section

**Expected:**
- ✅ Shows earned certificates (if any)
- ✅ Each certificate shows:
  - Course title
  - Completion date
  - Share button (external link icon)
  - Download button
- ✅ Download button triggers PDF download
- ✅ Share button opens certificate in new tab

**Backend API Called:**
- `GET /api/v1/courses/certificates/` - User's certificates
- `GET /api/v1/courses/certificates/{id}/download/` - Download PDF

**If No Certificates:** Shows empty state with message

---

## Feature 9: Preferences Section ✅
**Test:** Check "Preferences" section

**Expected:**
- ✅ Language switcher shows English/العربية buttons
- ✅ Current language button is highlighted
- ✅ Clicking language button:
  - Changes UI language
  - Saves to backend
  - Shows success toast
- ✅ Dark Mode toggle shows current state
- ✅ Toggling dark mode changes theme immediately
- ✅ Email Notifications toggle shows current state
- ✅ Toggling notifications saves to backend

**Backend API Called:**
- `PATCH /api/v1/auth/user/` - Updates profile preferences

---

## Feature 10: View All Badges Link ✅
**Test:** Click "View All Badges" button

**Expected:**
- ✅ Navigates to `/badges`
- ✅ Badges page loads without errors
- ✅ Shows all available badges
- ✅ Shows earned vs locked badges
- ✅ Shows progress percentage

**Backend APIs Called:**
- `GET /api/v1/gamification/badges/` - All available badges
- `GET /api/v1/gamification/my-badges/` - User's earned badges

---

## Common Issues & Solutions

### Issue 1: Profile page shows 404
**Cause:** Old service worker serving cached route configuration

**Solution:**
```
1. F12 → Application → Service Workers → Unregister all
2. Clear site data
3. Hard refresh (Ctrl+Shift+R)
```

### Issue 2: "c.map is not a function" on Badges page
**Status:** FIXED in latest deployment

**Cause:** API response was object instead of array

**Solution:** Updated `Badges.tsx` to handle both formats:
```typescript
const allBadges = Array.isArray(allBadgesRaw) ? allBadgesRaw : (allBadgesRaw as any)?.results || [];
```

### Issue 3: Stats not showing or showing 0
**Possible Causes:**
1. User has no activity yet (new account)
2. Backend API not returning data
3. Analytics data not being tracked

**Debug:**
```bash
# Check backend API directly
curl -H "Authorization: Bearer YOUR_TOKEN" \
  https://edu.usamif.com/api/v1/analytics/my-stats/
```

### Issue 4: Badges not appearing
**Possible Causes:**
1. No badges earned yet
2. Backend API error
3. Badge system not configured

**Debug:**
```bash
# Check if badges exist in system
curl https://edu.usamif.com/api/v1/gamification/badges/

# Check user's badges (requires auth)
curl -H "Authorization: Bearer YOUR_TOKEN" \
  https://edu.usamif.com/api/v1/gamification/my-badges/
```

### Issue 5: Certificates not loading
**Possible Causes:**
1. No courses completed yet
2. Certificate generation not configured
3. API endpoint error

**Debug:**
```bash
# Check certificates (requires auth)
curl -H "Authorization: Bearer YOUR_TOKEN" \
  https://edu.usamif.com/api/v1/courses/certificates/
```

---

## Backend API Endpoints Summary

All these endpoints should be accessible:

| Endpoint | Method | Purpose | Auth Required |
|----------|--------|---------|---------------|
| `/api/v1/auth/user/` | GET | User profile data | ✅ |
| `/api/v1/auth/user/` | PATCH | Update preferences | ✅ |
| `/api/v1/analytics/my-stats/` | GET | User stats (XP, level, etc) | ✅ |
| `/api/v1/gamification/badges/` | GET | All badges | ❌ |
| `/api/v1/gamification/my-badges/` | GET | User's earned badges | ✅ |
| `/api/v1/courses/certificates/` | GET | User's certificates | ✅ |
| `/api/v1/courses/certificates/{id}/download/` | GET | Download PDF | ✅ |
| `/api/v1/courses/bundles/my-bundles/` | GET | User's enrolled bundles | ✅ |

---

## Files Modified (Latest Changes)

1. `frontend/src/App.tsx` - Added `/profile/edit` route
2. `frontend/src/pages/Badges.tsx` - Fixed array handling
3. `frontend/src/pages/NotFound.tsx` - Updated link to `/categories`
4. `frontend/src/pages/CourseCatalog.tsx` - Redirect to `/categories`
5. `frontend/src/components/Navbar.tsx` - Updated nav links

---

## Deployment Verification

After deployment, verify these files exist on server:

```bash
# Check latest build
ls -lah /var/www/eusam/index.html
ls -lah /var/www/eusam/assets/ | tail -20

# Verify nginx is serving correctly
curl -I https://edu.usamif.com/profile
# Should return 200 OK (not 404)

# Check service worker
curl https://edu.usamif.com/sw.js
# Should exist
```

---

## Test Results Template

Copy this and fill in your results:

```
✅ = Works | ❌ = Broken | ⚠️ = Partially works

[ ] Feature 1: Profile page loads
[ ] Feature 2: Edit Profile button works (no 404)
[ ] Feature 3: Personal information displays
[ ] Feature 4: Security section displays
[ ] Feature 5: Connected Accounts section displays
[ ] Feature 6: Achievements section displays stats
[ ] Feature 7: Learning Paths section displays (if enrolled)
[ ] Feature 8: Certificates section displays (if earned)
[ ] Feature 9: Preferences section works (language, theme, notifications)
[ ] Feature 10: "View All Badges" link works

Notes:
(Add any errors or issues you encounter)
```

---

## Contact for Issues

If any features are still not working after following this checklist:

1. **Check browser console** (F12 → Console) for errors
2. **Check network tab** (F12 → Network) for failed API calls
3. **Provide specific error messages** when reporting issues
4. **Include screenshots** of the error if possible
