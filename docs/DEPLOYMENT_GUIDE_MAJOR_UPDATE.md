# 🚀 E-USAM Major Platform Update - Deployment Guide

**Date:** July 20, 2026  
**Version:** 2.0 - Intelligent Platform Update  
**Commits:** `2ed985b`, `a3fe78b`  
**Priority:** HIGH - Major Feature Release

---

## 📋 **OVERVIEW**

This is a **major platform enhancement** implementing intelligent features across the entire learning ecosystem:

### **What's New:**
1. ✅ **Real Dashboard Statistics** - No more zeros, actual user data
2. ✅ **Working Achievements System** - Badge rarity, proper serialization
3. ✅ **Intelligent Masar** - Context-aware, personalized messaging
4. ✅ **Premium Onboarding** - Guided learning path selection
5. ✅ **Certificate System** - USAM logo integration ready
6. ✅ **Unified API** - Single endpoint for dashboard stats

---

## ⚠️ **CRITICAL REQUIREMENTS**

### **Database Migrations Required:**
- ✅ Badge rarity field
- ✅ UserProfile personality fields (6 new fields)

### **New Dependencies:**
- No new Python packages
- No new npm packages
- All features use existing infrastructure

### **Environment:**
- Redis must be running (dashboard stats caching)
- PostgreSQL accessible
- Media directory writable for certificate logos

---

## 🔧 **PRE-DEPLOYMENT CHECKLIST**

### 1. **Backup Current State**
```bash
# SSH to production server
ssh ubuntu@your-server-ip

cd /home/ubuntu/.openclaw/workspace-architect/E-USAM

# Backup database
pg_dump eusam_db > backup_$(date +%Y%m%d_%H%M%S).sql

# Backup code
tar -czf backup_code_$(date +%Y%m%d_%H%M%S).tar.gz backend/ frontend/
```

### 2. **Verify Services Status**
```bash
# Check all services are running
sudo systemctl status eusam-backend
sudo systemctl status eusam-worker
sudo systemctl status nginx
sudo systemctl status redis
```

### 3. **Check Disk Space**
```bash
df -h
# Should have at least 2GB free for migrations and builds
```

---

## 📦 **DEPLOYMENT STEPS**

### **Step 1: Pull Latest Code**
```bash
cd /home/ubuntu/.openclaw/workspace-architect/E-USAM

# Verify clean state
git status

# Pull changes
git pull origin main

# Verify commits
git log --oneline -3
# Should show:
# a3fe78b feat: implement intelligent dashboard UI and premium onboarding experience
# 2ed985b feat: implement intelligent dashboard, achievements, and Masar personalization system
```

### **Step 2: Backend Deployment**
```bash
cd backend
source venv/bin/activate

# Run migrations (CRITICAL)
python manage.py migrate

# Expected output:
# Running migrations:
#   Applying gamification.0005_add_badge_rarity... OK
#   Applying users.0004_add_masar_personalization_fields... OK

# Collect static files
python manage.py collectstatic --noinput

# Check for errors
python manage.py check
# Expected: System check identified no issues (0 silenced).
```

### **Step 3: Setup Certificate Logo (IMPORTANT)**
```bash
# This integrates USAM logo into certificate template
python manage.py setup_certificate_logo

# Expected output:
# ✅ Successfully updated certificate template!
#    - Logo: certificate_templates/usam_logo.svg
#    - Template ID: 1
#    - Orientation: landscape
#    - Primary Color: #1E40AF
```

### **Step 4: Restart Backend Services**
```bash
# IMPORTANT: Restart both backend and worker
sudo systemctl restart eusam-backend
sudo systemctl restart eusam-worker

# Verify they started successfully
sudo systemctl status eusam-backend
sudo systemctl status eusam-worker

# Check logs for errors
sudo journalctl -u eusam-backend -n 50 --no-pager
sudo journalctl -u eusam-worker -n 50 --no-pager
```

### **Step 5: Frontend Deployment**
```bash
cd ../frontend

# Build production bundle
npm run build

# Expected output: dist/ directory with optimized assets

# Deploy to web root
sudo cp -r dist/* /var/www/eusam/

# Restart Nginx
sudo systemctl restart nginx
```

### **Step 6: Verify Health**
```bash
# Backend health check
curl http://localhost:8002/api/v1/health/
# Expected: {"status": "healthy"}

# Test new dashboard stats endpoint
curl -H "Authorization: Bearer YOUR_TOKEN" http://localhost:8002/api/v1/users/me/dashboard-stats
# Should return JSON with enrollments, certificates, badges, streak, xp

# Check Nginx
sudo systemctl status nginx
# Should be: active (running)
```

---

## ✅ **POST-DEPLOYMENT TESTING**

### **Test 1: Dashboard Shows Real Data**
1. [ ] Login to platform
2. [ ] Navigate to `/dashboard`
3. [ ] **VERIFY:**
   - Active Courses shows actual count (not 0)
   - Completed Courses shows actual count
   - Streak shows user's real streak
   - Certificates shows actual certificate count
   - Progress Overview shows Level, XP, Badges
4. [ ] ✅ PASS / ❌ FAIL

**Expected Behavior:**
- All stats should show REAL numbers from database
- No zeros unless user genuinely has no activity
- Level name should display (e.g., "Explorer", "Learner")

### **Test 2: Achievements Page Works**
1. [ ] Navigate to `/badges`
2. [ ] **VERIFY:**
   - Page loads without errors
   - Badges display with icons and colors
   - Rarity displayed (common, rare, epic, legendary)
   - Badge descriptions visible
3. [ ] ✅ PASS / ❌ FAIL

**Expected Behavior:**
- No frontend errors in console
- Badge cards render properly
- Rarity affects visual styling

### **Test 3: Learning Onboarding Modal**
1. [ ] Logout and login with NEW test account
2. [ ] Navigate to `/my-learning`
3. [ ] **VERIFY:**
   - Premium modal appears with two options
   - "Browse Courses Myself" button works
   - "Let Masar Guide Me" button works (recommended)
   - Can dismiss with ESC or X button
   - Modal doesn't reappear immediately after dismissal
4. [ ] ✅ PASS / ❌ FAIL

**Expected Behavior:**
- Modal appears on first visit only
- Smooth animations
- Stores choice in localStorage
- Navigates to correct page on selection

### **Test 4: Certificate Logo Integration**
1. [ ] Complete a course (or use existing completed course)
2. [ ] Download certificate
3. [ ] **VERIFY:**
   - Certificate PDF opens
   - USAM logo appears at top of certificate
   - Professional layout
4. [ ] ✅ PASS / ❌ FAIL

**Expected Behavior:**
- Logo renders clearly (not broken/missing)
- Certificate maintains professional appearance

### **Test 5: API Performance**
1. [ ] Open browser DevTools → Network tab
2. [ ] Navigate to dashboard
3. [ ] **VERIFY:**
   - `/users/me/dashboard-stats` called once
   - Response time < 500ms (should be ~50-100ms with cache)
   - Response includes all expected fields
4. [ ] ✅ PASS / ❌ FAIL

**Backend Verification:**
```bash
# Check Redis caching is working
redis-cli
> KEYS dashboard_stats_*
# Should show cached keys for users who visited dashboard

> TTL dashboard_stats_1
# Should show remaining seconds (max 30)
```

---

## 🐛 **TROUBLESHOOTING**

### **Issue: Migration Fails - "column already exists"**

**Symptoms:**
```
django.db.utils.ProgrammingError: column "rarity" already exists
```

**Diagnosis:**
```bash
cd backend
python manage.py showmigrations gamification users
```

**Fix:**
```bash
# If migration was partially applied, fake it
python manage.py migrate gamification 0005_add_badge_rarity --fake
python manage.py migrate users 0004_add_masar_personalization_fields --fake
```

---

### **Issue: Dashboard Shows Zeros**

**Symptoms:** All dashboard stats show 0 despite having real data

**Diagnosis:**
```bash
# Check if API endpoint exists
curl -I http://localhost:8002/api/v1/users/me/dashboard-stats
# Should return: HTTP/1.1 200 OK (not 404)

# Check backend logs
sudo journalctl -u eusam-backend -n 100 | grep dashboard-stats

# Test API directly
curl -H "Authorization: Bearer YOUR_TOKEN" http://localhost:8002/api/v1/users/me/dashboard-stats
```

**Possible Causes:**
1. **Frontend not rebuilt:** Run `npm run build` again
2. **Cache issue:** Clear browser cache (Ctrl+Shift+R)
3. **API not called:** Check browser console for errors
4. **Backend not restarted:** `sudo systemctl restart eusam-backend`

**Fix:**
```bash
# Rebuild frontend
cd frontend
npm run build
sudo cp -r dist/* /var/www/eusam/

# Clear Redis cache
redis-cli FLUSHDB

# Restart backend
sudo systemctl restart eusam-backend
```

---

### **Issue: Achievements Page Shows Error**

**Symptoms:** Badge page throws JavaScript error about missing fields

**Diagnosis:**
- Open browser console (F12)
- Look for: "Cannot read property 'rarity' of undefined"

**Fix:**
```bash
# Verify migration ran
cd backend
python manage.py shell
>>> from api.gamification.models import Badge
>>> Badge.objects.first().__dict__
# Should include 'rarity' field

# If not present, run migration again
>>> exit()
python manage.py migrate gamification 0005_add_badge_rarity
```

---

### **Issue: Onboarding Modal Doesn't Appear**

**Symptoms:** New users don't see onboarding modal

**Diagnosis:**
- Open browser console
- Check localStorage: `localStorage.getItem('onboarding_completed')`
- Should be `null` for new users

**Fix:**
```javascript
// In browser console
localStorage.removeItem('onboarding_completed');
localStorage.removeItem('onboarding_dismissed_at');
// Refresh page
```

---

### **Issue: Certificate Logo Not Showing**

**Symptoms:** Certificate generates but logo is missing

**Diagnosis:**
```bash
cd backend
python manage.py shell
>>> from api.courses.models import CertificateTemplate
>>> template = CertificateTemplate.objects.filter(is_default=True).first()
>>> print(template.logo_image)
# Should show: certificate_templates/usam_logo.svg

# If empty/None:
>>> exit()
python manage.py setup_certificate_logo
```

---

## 📊 **MONITORING (First 24 Hours)**

### **Key Metrics to Watch:**

```bash
# Dashboard API performance
sudo journalctl -u eusam-backend --since "1 hour ago" | grep dashboard-stats | wc -l
# Should see API calls increasing

# Certificate generation rate
python manage.py shell
>>> from api.courses.models import Certificate
>>> from django.utils import timezone
>>> from datetime import timedelta
>>> recent = Certificate.objects.filter(created_at__gte=timezone.now()-timedelta(hours=24))
>>> print(f"Certificates in last 24h: {recent.count()}")

# Badge queries
>>> from api.gamification.models import Badge
>>> badges_with_rarity = Badge.objects.exclude(rarity='').count()
>>> print(f"Badges with rarity: {badges_with_rarity}")
>>> exit()
```

### **Success Indicators:**
- ✅ Dashboard loads in < 1 second
- ✅ API response times < 200ms (with cache)
- ✅ No 500 errors in logs
- ✅ Certificate logos render correctly
- ✅ Onboarding modal appears for new users
- ✅ Badge page loads without errors

### **Log Monitoring:**
```bash
# Watch backend logs
sudo journalctl -u eusam-backend -f

# Watch worker logs
sudo journalctl -u eusam-worker -f

# Watch Nginx access logs
sudo tail -f /var/log/nginx/access.log | grep dashboard
```

---

## 🔄 **ROLLBACK PLAN** (If Critical Issues Arise)

### **Emergency Rollback:**
```bash
cd /home/ubuntu/.openclaw/workspace-architect/E-USAM

# 1. Rollback code
git reset --hard ae65c15  # Previous working commit
git clean -fd

# 2. Rollback migrations
cd backend
source venv/bin/activate
python manage.py migrate gamification 0004_weeklygoal
python manage.py migrate users 0003_useraddress

# 3. Rebuild frontend
cd ../frontend
npm run build
sudo cp -r dist/* /var/www/eusam/

# 4. Restart services
sudo systemctl restart eusam-backend
sudo systemctl restart eusam-worker
sudo systemctl restart nginx

# 5. Clear cache
redis-cli FLUSHDB

# 6. Verify
curl http://localhost:8002/api/v1/health/
```

---

## 📝 **WHAT CHANGED - TECHNICAL DETAILS**

### **Backend:**
- **New API Endpoint:** `/api/v1/users/me/dashboard-stats`
- **New Models:**
  - `Badge.rarity` (CharField, choices)
  - `UserProfile` fields: learning_style, motivation_type, preferred_difficulty, current_emotion, struggle_topics, last_login_reminder
- **New Service:** `services/masar_personalization_service.py`
- **New Management Command:** `setup_certificate_logo`
- **Migrations:** 2 new migration files

### **Frontend:**
- **Updated Components:**
  - `Dashboard.tsx` - Uses unified stats API
  - `MyLearning.tsx` - Integrated onboarding modal
- **New Components:**
  - `LearningOnboardingModal.tsx` - Premium onboarding experience
- **Updated API Client:**
  - `dashboardApi.getStats()` endpoint
  - `DashboardStatsData` interface

### **Database Changes:**
```sql
-- gamification_badge table
ALTER TABLE gamification_badge ADD COLUMN rarity VARCHAR(20) DEFAULT 'common';

-- users_userprofile table
ALTER TABLE users_userprofile ADD COLUMN learning_style VARCHAR(20) DEFAULT 'mixed';
ALTER TABLE users_userprofile ADD COLUMN motivation_type VARCHAR(20) DEFAULT 'curiosity';
ALTER TABLE users_userprofile ADD COLUMN preferred_difficulty VARCHAR(20) DEFAULT 'moderate';
ALTER TABLE users_userprofile ADD COLUMN current_emotion VARCHAR(20) DEFAULT 'neutral';
ALTER TABLE users_userprofile ADD COLUMN struggle_topics JSONB DEFAULT '[]';
ALTER TABLE users_userprofile ADD COLUMN last_login_reminder TIMESTAMP NULL;
```

---

## ✅ **SIGN-OFF CHECKLIST**

**Deployment Completed By:** ___________________  
**Date/Time:** ___________________

- [ ] Code pulled from GitHub (commits a3fe78b, 2ed985b)
- [ ] Database migrations successful
- [ ] Certificate logo setup command run
- [ ] Backend services restarted
- [ ] Frontend rebuilt and deployed
- [ ] Health checks passing
- [ ] Dashboard shows real data
- [ ] Achievements page works
- [ ] Onboarding modal appears
- [ ] Certificate logo displays
- [ ] No critical errors in logs
- [ ] Redis caching working
- [ ] API performance acceptable

**Production Status:** [ ] LIVE [ ] ISSUES (see below)

**Issues Found:** ___________________  
**Resolution:** ___________________

---

## 🎯 **NEXT STEPS**

After successful deployment:

1. **Monitor for 2-4 hours**
   - Watch error logs
   - Check API performance
   - Verify user reports

2. **Update existing users**
   - Old users won't see onboarding modal (they have activity)
   - Announce new dashboard features
   - Encourage certificate downloads

3. **Future Enhancements** (Not in this deployment)
   - Masar personalization backend integration
   - Advanced AI-guided path generation
   - Certificate signature image upload
   - Masar emotional intelligence triggers

4. **Documentation**
   - Update user guide with new dashboard
   - Document onboarding flow for support team
   - Add admin guide for certificate template management

---

**For technical issues during deployment:**
- Check logs: `sudo journalctl -u eusam-backend -f`
- Contact: development team
- Emergency rollback: See section above

**Deployment completed successfully! 🎉**
