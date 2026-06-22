# 🚀 E-USAM PLATFORM - CLINE TASKS ROADMAP

**Project:** E-USAM Educational Platform  
**Location:** M:\E-USAM  
**Date:** June 22, 2026  
**Current Status:** 65% Complete (Certificate system partially done, Docker running)

---

## 📊 PROJECT STATUS OVERVIEW

### ✅ What's Working
- Docker Compose with PostgreSQL, Redis, Backend, Frontend
- Backend: 7 apps, 35+ models, 32 ViewSets
- Frontend: 16 pages complete
- Certificate system: Models, Admin, Serializers, Views (Tasks 1-4 done)

### ⚠️ What's Missing
- Certificate integration with course completion
- Migrations not applied (0 migrations shown)
- Translation system broken (modeltranslation installed but not configured)
- 134 documented issues across infrastructure, backend, frontend

### 🎯 Goal
Launch-ready MVP with all features working, stable, and production-ready

---

## 🔴 CRITICAL PRIORITY (Blocking Launch) - 15 Tasks

These must be completed before any launch. Estimated time: 2-3 days.

---

### TASK C-1: Apply Database Migrations ⚡ URGENT

**Status:** Migrations created but not applied (0 count shown)  
**Impact:** Database empty, nothing works  
**Time:** 15 minutes

**Prompt for Cline:**
```
Do NOT read CLINE_EXECUTION_PROMPT.md

Apply all database migrations and verify database structure.

1. Check migration status: python manage.py showmigrations
2. Apply migrations: python manage.py migrate
3. Verify all tables created
4. Load initial fixtures if they exist
5. Create a superuser if none exists
6. Test database connectivity
7. Report which migrations were applied

STOP after this task and wait for confirmation.
```

---

### TASK C-2: Fix Translation System (Remove or Implement)

**Status:** modeltranslation installed but not configured  
**Impact:** Startup warnings, potential errors  
**Time:** 30 minutes

**Prompt for Cline:**
```
Do NOT read CLINE_EXECUTION_PROMPT.md

Fix the translation system issue - modeltranslation is installed but not configured.

RECOMMENDED APPROACH: Remove it for now (quickest path to launch)

1. Open config/settings/base.py
2. Comment out 'modeltranslation' from INSTALLED_APPS (line 40)
3. Run python manage.py check to verify no errors
4. Test that the app starts without warnings
5. Note: The *_ar fields in models will remain and still work for bilingual support

Alternative (if user wants full translation):
- Create translation.py files for each app
- Register models with TranslationOptions
- Run sync_translation_fields command

Choose removal approach unless I specifically request full implementation.

STOP after this task and wait for confirmation.
```

---

### TASK C-3: Complete Certificate Integration (Course Completion Trigger)

**Status:** Certificate service exists but not triggered on completion  
**Impact:** Certificates won't be generated automatically  
**Time:** 1 hour

**Prompt for Cline:**
```
Do NOT read CLINE_EXECUTION_PROMPT.md

Integrate certificate generation with course completion workflow.

Location: m:/E-USAM/backend/api/courses/views.py

Find the method that handles card completion (likely complete_card or mark_complete).

Add this logic when ALL cards in a course are completed:

1. Check if course.has_certificates is True
2. Import: from services.certificate_service import get_certificate_service
3. Generate certificate:
   ```python
   certificate_service = get_certificate_service()
   certificate = certificate_service.generate_certificate(
       user=request.user,
       course=course,
       enrollment=enrollment
   )
   ```
4. Send email notification (if certificate generated)
5. Award completion XP via GamificationService
6. Test the flow with a sample course

Files to modify:
- api/courses/views.py (add integration)
- Test that PDF is generated and saved

STOP after this task and wait for confirmation.
```

---

### TASK C-4: Create Default Certificate Template

**Status:** Template model exists but no default template in database  
**Impact:** Certificate generation will fail  
**Time:** 30 minutes

**Prompt for Cline:**
```
Do NOT read CLINE_EXECUTION_PROMPT.md

Create a default certificate template via Django admin or data migration.

Approach: Create a data migration

1. cd backend
2. python manage.py makemigrations courses --empty --name add_default_certificate_template
3. Edit the migration file to create a default CertificateTemplate:
   - name: "Default E-USAM Certificate"
   - is_default: True
   - is_active: True
   - orientation: "landscape"
   - Use default colors and text from the model
4. Run: python manage.py migrate
5. Verify template exists in admin
6. Test certificate generation uses this template

STOP after this task and wait for confirmation.
```

---

### TASK C-5: Fix SECRET_KEY Security Issue

**Status:** Has weak default fallback  
**Impact:** Major security vulnerability  
**Time:** 15 minutes

**Prompt for Cline:**
```
Do NOT read CLINE_EXECUTION_PROMPT.md

Fix SECRET_KEY security vulnerability in settings.

File: m:/E-USAM/backend/config/settings/base.py (line 32)

Current (INSECURE):
SECRET_KEY = os.getenv("SECRET_KEY", default="secret_key")

Change to (SECURE):
SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY:
    raise ValueError("SECRET_KEY environment variable must be set")

Also verify .env file has a strong SECRET_KEY set.
If not, generate one: python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"

Test that server starts correctly with .env SECRET_KEY.

STOP after this task and wait for confirmation.
```

---

### TASK C-6: Configure Email Service (Gmail OAuth2)

**Status:** Gmail credentials already configured in .env  
**Impact:** No email notifications sent  
**Time:** 30 minutes

**Prompt for Cline:**
```
Do NOT read CLINE_EXECUTION_PROMPT.md

Configure email service using Gmail OAuth2 (already set up).

1. Verify these exist in .env:
   GMAIL_CLIENT_SECRETS_FILE=gmail_credentials.json
   GMAIL_SENDER_EMAIL=career@usamif.com
   DEFAULT_FROM_EMAIL=career@usamif.com

2. Verify gmail_credentials.json exists in M:\E-USAM\backend\

3. Update config/settings/base.py to use Gmail OAuth2 backend

4. Remove any Brevo/Anymail configuration

5. Create test management command:
   File: api/core/management/commands/test_email.py
   Send a test email to career@usamif.com to verify configuration

6. Support multi-account email management from Admin Dashboard:
   - Admin can add multiple Gmail accounts
   - Admin can enable/disable accounts
   - System rotates between active accounts

STOP after this task and wait for confirmation.
```

---

### TASK C-7: Add Certificate Notification Email Template

**Status:** Certificate emails reference non-existent template  
**Impact:** Email notifications for certificates may fail  
**Time:** 45 minutes

**Prompt for Cline:**
```
Do NOT read CLINE_EXECUTION_PROMPT.md

Create certificate earned email notification in NotificationService.

File: m:/E-USAM/backend/services/notification_service.py

Add method:
```python
def send_certificate_earned(self, user, certificate):
    """Send notification when user earns certificate"""
    subject = f"🎓 Certificate Earned: {certificate.course.title}"
    
    body = f"""
    Congratulations {user.get_full_name()}!
    
    You have successfully completed {certificate.course.title} and earned your certificate!
    
    Certificate ID: {certificate.certificate_id}
    Completion Date: {certificate.completion_date.strftime('%B %d, %Y')}
    XP Earned: {certificate.total_xp_earned}
    
    Download your certificate: {certificate.pdf_file.url if certificate.pdf_file else 'Processing...'}
    Share your achievement: {certificate.share_url}
    
    Keep up the great work!
    
    Best regards,
    The E-USAM Team
    """
    
    # Send email
    self.send_email(user.email, subject, body)
    
    # Create in-app notification
    from api.notifications.models import Notification
    Notification.objects.create(
        user=user,
        notification_type='achievement',
        title='Certificate Earned!',
        message=f'You earned a certificate for completing {certificate.course.title}',
        action_url=f'/certificates/{certificate.id}',
        metadata={'certificate_id': certificate.certificate_id}
    )
```

Test that this method exists and can be called.

STOP after this task and wait for confirmation.
```

---

### TASK C-8: Fix Import Errors in Services

**Status:** Circular import or missing imports in services/__init__.py  
**Impact:** Backend may not start properly  
**Time:** 20 minutes

**Prompt for Cline:**
```
Do NOT read CLINE_EXECUTION_PROMPT.md

Fix any import errors in the services package.

1. Check m:/E-USAM/backend/services/__init__.py
2. Verify all service files have proper singleton getter functions:
   - get_ai_service()
   - get_certificate_service()
   - get_email_service()
   - get_gamification_service()
   - get_notification_service()

3. Fix any circular imports by using lazy imports where needed

4. Test imports:
   ```python
   python manage.py shell
   from services.ai_service import get_ai_service
   from services.certificate_service import get_certificate_service
   from services.email_service import get_email_service
   from services.gamification_service import get_gamification_service
   from services.notification_service import get_notification_service
   ```

5. Ensure all imports work without errors

STOP after this task and wait for confirmation.
```

---

### TASK C-9: Add Health Check Endpoint

**Status:** Docker health check references /api/v1/health/ but it may not exist  
**Impact:** Docker health checks failing  
**Time:** 20 minutes

**Prompt for Cline:**
```
Do NOT read CLINE_EXECUTION_PROMPT.md

Create health check endpoint for Docker monitoring.

1. Create file: m:/E-USAM/backend/api/core/views.py (if not exists)

Add:
```python
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from django.db import connection
from django.core.cache import cache
import redis

@api_view(['GET'])
@permission_classes([AllowAny])
def health_check(request):
    """Health check endpoint for monitoring"""
    status = {
        'status': 'healthy',
        'database': 'unknown',
        'cache': 'unknown'
    }
    
    # Check database
    try:
        connection.ensure_connection()
        status['database'] = 'connected'
    except Exception as e:
        status['database'] = f'error: {str(e)}'
        status['status'] = 'unhealthy'
    
    # Check Redis
    try:
        cache.set('health_check', 'ok', 10)
        if cache.get('health_check') == 'ok':
            status['cache'] = 'connected'
    except Exception as e:
        status['cache'] = f'error: {str(e)}'
    
    return Response(status)
```

2. Add to config/urls.py:
   path('api/v1/health/', health_check, name='health-check')

3. Test: curl http://localhost:8000/api/v1/health/

STOP after this task and wait for confirmation.
```

---

### TASK C-10: Fix CORS Configuration Split

**Status:** Dev and prod CORS in same file  
**Impact:** Security issue - dev origins exposed in production  
**Time:** 20 minutes

**Prompt for Cline:**
```
Do NOT read CLINE_EXECUTION_PROMPT.md

Split CORS configuration between dev and production settings.

1. Remove CORS_ALLOWED_ORIGINS from config/settings/base.py

2. Add to config/settings/dev.py:
```python
CORS_ALLOWED_ORIGINS = [
    "http://localhost:3000",
    "http://localhost:5173",
    "http://127.0.0.1:3000",
    "http://127.0.0.1:5173",
]
CORS_ALLOW_ALL_ORIGINS = False
```

3. Add to config/settings/production.py:
```python
CORS_ALLOWED_ORIGINS = os.getenv('CORS_ALLOWED_ORIGINS', 'https://eusam.com').split(',')
CORS_ALLOW_ALL_ORIGINS = False
CORS_ALLOW_CREDENTIALS = True
```

4. Update docker-compose.yml to set CORS_ALLOWED_ORIGINS env var

5. Test that CORS works in both environments

STOP after this task and wait for confirmation.
```

---

### TASK C-11: Add Missing Frontend API Endpoints

**Status:** analyticsApi, complete aiCoachApi endpoints missing  
**Impact:** Frontend features won't work  
**Time:** 45 minutes

**Prompt for Cline:**
```
Do NOT read CLINE_EXECUTION_PROMPT.md

Complete the frontend API client with missing endpoints.

File: m:/E-USAM/frontend/src/api/index.ts

Add these missing APIs:

1. analyticsApi:
   - getMyActivity()
   - getMyStats()

2. Complete aiCoachApi with:
   - analyzeAssessment(answers)
   - getPathRecommendation(profile, careerGoal, skillLevel)
   - getTutorHelp(question, cardContent)
   - evaluateSubmission(instructions, submission, rubric)

3. certificatesApi:
   - fetchAll()
   - fetchById(id)
   - download(id)
   - verify(verificationCode)

Reference backend endpoints:
- /api/v1/analytics/*
- /api/v1/ai-coach/*
- /api/v1/courses/certificates/*

Copy patterns from existing API methods. Use proper TypeScript types.

STOP after this task and wait for confirmation.
```

---

### TASK C-12: Test Certificate Generation End-to-End

**Status:** All pieces in place but not tested together  
**Impact:** May have integration bugs  
**Time:** 1 hour

**Prompt for Cline:**
```
Do NOT read CLINE_EXECUTION_PROMPT.md

Test the complete certificate generation workflow end-to-end.

1. Ensure migrations applied and default template exists
2. Create a test course with has_certificates=True
3. Create test user and enroll in course
4. Complete all cards in the course
5. Verify:
   - Certificate record created in database
   - PDF file generated and saved
   - Email notification sent (or queued)
   - XP awarded
   - Certificate appears in user's certificates list

6. Test certificate download via API
7. Test certificate verification via public endpoint

Document any errors encountered and fix them.

Create a simple test script: backend/test_certificate_flow.py

STOP after this task and wait for confirmation.
```

---

### TASK C-13: Fix Database Indexes

**Status:** Missing indexes on frequently queried fields  
**Impact:** Slow queries as data grows  
**Time:** 30 minutes

**Prompt for Cline:**
```
Do NOT read CLINE_EXECUTION_PROMPT.md

Add missing database indexes to critical fields.

1. Add db_index=True to these fields:
   - User.email (if not already)
   - Course.slug
   - Badge.badge_type
   - Certificate.certificate_id (already done)
   - Certificate.verification_code (already done)
   - CourseEnrollment.user + course (add unique_together if not exists)

2. Create migration: python manage.py makemigrations
3. Review migration SQL: python manage.py sqlmigrate courses XXXX
4. Apply migration: python manage.py migrate

5. Verify indexes exist in PostgreSQL:
   ```sql
   SELECT * FROM pg_indexes WHERE tablename LIKE 'courses_%';
   ```

STOP after this task and wait for confirmation.
```

---

### TASK C-14: Remove Duplicate Production Settings File

**Status:** Both prod.py and production.py exist  
**Impact:** Confusion about which is active  
**Time:** 10 minutes

**Prompt for Cline:**
```
Do NOT read CLINE_EXECUTION_PROMPT.md

Consolidate production settings - remove duplicate file.

1. Check which file is more complete:
   - config/settings/prod.py
   - config/settings/production.py

2. Keep production.py (it's the standard name)

3. If prod.py has any unique settings, merge them into production.py

4. Delete config/settings/prod.py

5. Verify docker-compose.yml uses production.py:
   DJANGO_SETTINGS_MODULE=config.settings.production

6. Test that backend starts with production settings

STOP after this task and wait for confirmation.
```

---

### TASK C-15: Add Error Boundaries to Frontend

**Status:** Missing React error boundaries  
**Impact:** One error crashes entire app  
**Time:** 45 minutes

**Prompt for Cline:**
```
Do NOT read CLINE_EXECUTION_PROMPT.md

Add React error boundaries to prevent full app crashes.

1. Create: frontend/src/components/ErrorBoundary.tsx

```typescript
import React, { Component, ErrorInfo, ReactNode } from 'react';
import { AlertCircle } from 'lucide-react';

interface Props {
  children: ReactNode;
  fallback?: ReactNode;
}

interface State {
  hasError: boolean;
  error?: Error;
}

export class ErrorBoundary extends Component<Props, State> {
  constructor(props: Props) {
    super(props);
    this.state = { hasError: false };
  }

  static getDerivedStateFromError(error: Error): State {
    return { hasError: true, error };
  }

  componentDidCatch(error: Error, errorInfo: ErrorInfo) {
    console.error('Error caught by boundary:', error, errorInfo);
  }

  render() {
    if (this.state.hasError) {
      return this.props.fallback || (
        <div className="flex items-center justify-center min-h-screen">
          <div className="text-center">
            <AlertCircle className="w-16 h-16 text-red-500 mx-auto mb-4" />
            <h1 className="text-2xl font-bold mb-2">Something went wrong</h1>
            <p className="text-gray-600 mb-4">We're sorry for the inconvenience</p>
            <button 
              onClick={() => window.location.reload()}
              className="px-4 py-2 bg-blue-500 text-white rounded"
            >
              Reload Page
            </button>
          </div>
        </div>
      );
    }

    return this.props.children;
  }
}
```

2. Wrap main App in frontend/src/main.tsx with ErrorBoundary

3. Add error boundaries around major routes

STOP after this task and wait for confirmation.
```

---

## 🟠 HIGH PRIORITY (Important for MVP) - 12 Tasks

Complete after critical tasks. Estimated time: 3-4 days.

---

### TASK H-1: Add Loading States to All API Calls

**Time:** 2 hours

**Prompt for Cline:**
```
Do NOT read CLINE_EXECUTION_PROMPT.md

Add loading states to all async operations in frontend.

1. Create a custom hook: frontend/src/hooks/useAsync.ts
2. Use it in all pages that make API calls
3. Show loading spinners or skeleton screens
4. Add error handling UI for failed requests

Focus on these pages:
- CourseCatalog
- CourseDetail
- CoursePlayer
- AICoach
- Certificates

Use consistent loading UI across all pages.

STOP after this task and wait for confirmation.
```

---

### TASK H-2: Implement Form Validation with Zod

**Time:** 2 hours

**Prompt for Cline:**
```
Do NOT read CLINE_EXECUTION_PROMPT.md

Add proper form validation using react-hook-form + zod.

1. Install: cd frontend && npm install react-hook-form zod @hookform/resolvers

2. Create validation schemas in frontend/src/lib/validations.ts

3. Update these forms:
   - Login form
   - Register form
   - Review submission
   - AI Coach input

4. Show validation errors inline
5. Disable submit while invalid
6. Add success feedback after submission

STOP after this task and wait for confirmation.
```

---

### TASK H-3: Add Certificate Display Page in Frontend

**Time:** 2 hours

**Prompt for Cline:**
```
Do NOT read CLINE_EXECUTION_PROMPT.md

Create frontend page to display user's certificates.

File: frontend/src/pages/MyCertificates.tsx

Features:
1. Grid of certificate cards
2. Show: course name, date, certificate ID, score, XP
3. Download button for each certificate
4. Share button (copy verification URL)
5. Empty state if no certificates
6. Loading and error states

Add route: /my-certificates

Add navigation link in user menu.

STOP after this task and wait for confirmation.
```

---

### TASK H-4: Add Certificate Verification Page (Public)

**Time:** 1.5 hours

**Prompt for Cline:**
```
Do NOT read CLINE_EXECUTION_PROMPT.md

Create public certificate verification page.

File: frontend/src/pages/VerifyCertificate.tsx

Features:
1. Input field for verification code
2. Call API: GET /api/v1/courses/certificates/verify/{code}
3. Show certificate details if valid:
   - User name
   - Course name
   - Completion date
   - Score
   - Status badge (Valid/Revoked)
4. Show error if certificate not found
5. Public page (no auth required)

Route: /verify/:code

Also handle /verify route with input form.

STOP after this task and wait for confirmation.
```

---

### TASK H-5: Optimize N+1 Query Issues

**Time:** 2 hours

**Prompt for Cline:**
```
Do NOT read CLINE_EXECUTION_PROMPT.md

Fix N+1 query problems in ViewSets.

Install django-silk for query profiling:
pip install django-silk

Add to INSTALLED_APPS and middleware in dev.py only.

Add select_related() and prefetch_related() to:
1. CourseViewSet (list and detail)
2. CertificateViewSet
3. EnrollmentViewSet
4. Any other ViewSets with foreign key access

Test queries with django-silk dashboard.
Document improvements in query count.

STOP after this task and wait for confirmation.
```

---

### TASK H-6: Add API Response Caching

**Time:** 1.5 hours

**Prompt for Cline:**
```
Do NOT read CLINE_EXECUTION_PROMPT.md

Add Redis caching to frequently accessed endpoints.

1. Use django-redis cache backend (already configured)

2. Add cache decorators to:
   - Course list (cache 5 minutes)
   - Course detail (cache 10 minutes)
   - Category list (cache 15 minutes)
   - Badge list (cache 30 minutes)

3. Use cache_page decorator or manual cache.get/set

4. Invalidate cache on updates (signals)

5. Test cache hits with Redis CLI:
   redis-cli KEYS "*"

STOP after this task and wait for confirmation.
```

---

### TASK H-7: Add Retry Logic for Failed API Calls

**Time:** 1 hour

**Prompt for Cline:**
```
Do NOT read CLINE_EXECUTION_PROMPT.md

Add automatic retry for failed API requests in frontend.

1. Create axios instance with retry interceptor
2. Retry on network errors and 5xx errors
3. Max 3 retries with exponential backoff
4. Don't retry 4xx errors
5. Show retry count to user

Update frontend/src/api/index.ts to use this axios instance.

STOP after this task and wait for confirmation.
```

---

### TASK H-8: Add Admin Bulk Actions

**Time:** 1.5 hours

**Prompt for Cline:**
```
Do NOT read CLINE_EXECUTION_PROMPT.md

Add useful bulk actions to Django admin.

Add to these admins:
1. CourseAdmin: 
   - Bulk publish/unpublish
   - Bulk set featured
   - Bulk duplicate courses

2. CertificateAdmin:
   - Bulk regenerate (already exists, verify it works)
   - Bulk download as ZIP

3. UserAdmin:
   - Bulk activate/deactivate
   - Bulk send welcome email

Test each action works correctly.

STOP after this task and wait for confirmation.
```

---

### TASK H-9: Add Search Functionality

**Time:** 2 hours

**Prompt for Cline:**
```
Do NOT read CLINE_EXECUTION_PROMPT.md

Add search to admin and frontend.

Backend:
1. Add search_fields to all ModelAdmin classes
2. Add SearchFilter to API endpoints

Frontend:
1. Add search bar to CourseCatalog
2. Filter courses as user types
3. Debounce search input (500ms)
4. Show "No results" message

Test search across course titles, descriptions, categories.

STOP after this task and wait for confirmation.
```

---

### TASK H-10: Add Date Filters to Admin

**Time:** 1 hour

**Prompt for Cline:**
```
Do NOT read CLINE_EXECUTION_PROMPT.md

Add date hierarchy and filters to admin list views.

Add to these admins:
1. CertificateAdmin: date_hierarchy on issued_date
2. EnrollmentAdmin: date_hierarchy on enrolled_date
3. UserAdmin: date_hierarchy on date_joined
4. XPTransactionAdmin: date_hierarchy on created_at

Add list_filter for date ranges where appropriate.

Test filtering works in admin interface.

STOP after this task and wait for confirmation.
```

---

### TASK H-11: Create Management Commands

**Time:** 2 hours

**Prompt for Cline:**
```
Do NOT read CLINE_EXECUTION_PROMPT.md

Create useful management commands for common operations.

Create these commands in api/core/management/commands/:

1. cleanup_old_data.py
   - Delete old sessions, logs, expired tokens
   - Run via cron daily

2. generate_test_data.py
   - Create sample courses, users, enrollments for testing
   - Useful for demos

3. send_reminder_emails.py
   - Send reminders to inactive users
   - Run via cron weekly

4. regenerate_all_certificates.py
   - Bulk regenerate certificates with new template
   - Admin tool

Test each command runs without errors.

STOP after this task and wait for confirmation.
```

---

### TASK H-12: Add Request Logging Middleware

**Time:** 1 hour

**Prompt for Cline:**
```
Do NOT read CLINE_EXECUTION_PROMPT.md

Add middleware to log all API requests for debugging.

Create: backend/middleware/request_logging.py

Log:
- Request path, method
- User (if authenticated)
- Response status
- Duration
- Errors

Only log in development (check DEBUG setting).

Add to MIDDLEWARE in dev.py only.

Test that requests appear in logs.

STOP after this task and wait for confirmation.
```

---

## 🟡 MEDIUM PRIORITY (Nice to Have) - 8 Tasks

Complete for better UX but not blocking launch. Estimated time: 2-3 days.

---

### TASK M-1: Add Dark Mode Support

**Time:** 3 hours

**Prompt for Cline:**
```
Do NOT read CLINE_EXECUTION_PROMPT.md

Implement dark mode toggle in frontend.

1. Use Tailwind dark mode (class strategy)
2. Add toggle button in navigation
3. Save preference to localStorage
4. Apply dark classes to all components
5. Test all pages in dark mode

Add toggle: Sun/Moon icons from lucide-react.

STOP after this task and wait for confirmation.
```

---

### TASK M-2: Add SEO Metadata

**Time:** 2 hours

**Prompt for Cline:**
```
Do NOT read CLINE_EXECUTION_PROMPT.md

Add SEO metadata to all pages.

1. Create SEO component with helmet
2. Add to every page:
   - Title
   - Description
   - Open Graph tags
   - Twitter cards
   - Canonical URL

3. Dynamic metadata for:
   - Course pages (use course data)
   - Certificate verification (certificate data)
   - Blog/content pages

STOP after this task and wait for confirmation.
```

---

### TASK M-3: Add Accessibility Improvements

**Time:** 2 hours

**Prompt for Cline:**
```
Do NOT read CLINE_EXECUTION_PROMPT.md

Improve accessibility (a11y) across the site.

1. Add ARIA labels to all interactive elements
2. Ensure keyboard navigation works everywhere
3. Add skip-to-content link
4. Test with screen reader (NVDA/JAWS)
5. Fix color contrast issues
6. Add focus indicators

Run axe DevTools audit and fix critical issues.

STOP after this task and wait for confirmation.
```

---

### TASK M-4: Add Progressive Web App (PWA) Support

**Time:** 2 hours

**Prompt for Cline:**
```
Do NOT read CLINE_EXECUTION_PROMPT.md

Make the frontend a Progressive Web App.

1. Add service worker
2. Create manifest.json
3. Add offline page
4. Cache static assets
5. Add install prompt
6. Test offline functionality

Use Vite PWA plugin: npm install vite-plugin-pwa

STOP after this task and wait for confirmation.
```

---

### TASK M-5: Add Animations with Framer Motion

**Time:** 2 hours

**Prompt for Cline:**
```
Do NOT read CLINE_EXECUTION_PROMPT.md

Add smooth animations to enhance UX.

Install: npm install framer-motion

Add animations to:
1. Page transitions
2. Modal open/close
3. Button hovers
4. Certificate card hover
5. Loading states
6. Success messages

Keep animations subtle and fast (< 300ms).

STOP after this task and wait for confirmation.
```

---

### TASK M-6: Add Analytics Tracking

**Time:** 2 hours

**Prompt for Cline:**
```
Do NOT read CLINE_EXECUTION_PROMPT.md

Add analytics tracking (Google Analytics or similar).

1. Add GA4 tracking code
2. Track page views
3. Track important events:
   - Course enrollment
   - Course completion
   - Certificate download
   - AI interactions

4. Respect user privacy (GDPR)
5. Add cookie consent banner

STOP after this task and wait for confirmation.
```

---

### TASK M-7: Add Image Optimization

**Time:** 1.5 hours

**Prompt for Cline:**
```
Do NOT read CLINE_EXECUTION_PROMPT.md

Optimize images for faster loading.

Backend:
1. Install Pillow optimizations
2. Auto-resize uploaded images
3. Generate thumbnails
4. Use WebP format

Frontend:
1. Use Next.js Image component patterns
2. Lazy load images
3. Add blur placeholders
4. Optimize all static images

STOP after this task and wait for confirmation.
```

---

### TASK M-8: Add Code Splitting

**Time:** 1.5 hours

**Prompt for Cline:**
```
Do NOT read CLINE_EXECUTION_PROMPT.md

Implement code splitting for smaller bundles.

1. Use React.lazy() for route-based splitting
2. Split heavy components (AICoach, CoursePlayer)
3. Use dynamic imports for libraries
4. Analyze bundle size with rollup-plugin-visualizer

Target: Reduce initial bundle to < 300KB gzipped.

STOP after this task and wait for confirmation.
```

---

## 🔵 LOW PRIORITY (Polish & Refinement) - 5 Tasks

Complete when everything else is done. Estimated time: 1-2 days.

---

### TASK L-1: Code Cleanup (Linting & Formatting)

**Time:** 2 hours

**Prompt for Cline:**
```
Do NOT read CLINE_EXECUTION_PROMPT.md

Clean up codebase with linting and formatting.

Backend:
1. Run: black backend/
2. Run: flake8 backend/
3. Fix all warnings
4. Remove unused imports
5. Add docstrings to functions

Frontend:
1. Run: npm run lint
2. Fix all errors
3. Run: prettier --write src/
4. Remove console.log statements
5. Add JSDoc comments

STOP after this task and wait for confirmation.
```

---

### TASK L-2: Add Type Hints to Python Code

**Time:** 2 hours

**Prompt for Cline:**
```
Do NOT read CLINE_EXECUTION_PROMPT.md

Add type hints to Python code for better IDE support.

1. Add type hints to all function signatures
2. Add return type annotations
3. Use typing module (List, Dict, Optional, etc.)
4. Run mypy for type checking

Focus on:
- Services (certificate_service, ai_service, etc.)
- ViewSets
- Serializers

STOP after this task and wait for confirmation.
```

---

### TASK L-3: Add Comprehensive Docstrings

**Time:** 2 hours

**Prompt for Cline:**
```
Do NOT read CLINE_EXECUTION_PROMPT.md

Add detailed docstrings to all modules, classes, and functions.

Use Google-style docstrings:
```python
def example(param1: str, param2: int) -> bool:
    """
    Brief description.
    
    Args:
        param1: Description of param1
        param2: Description of param2
        
    Returns:
        Description of return value
        
    Raises:
        ValueError: When invalid input
    """
```

Focus on public APIs and complex logic.

STOP after this task and wait for confirmation.
```

---

### TASK L-4: Create Deployment Documentation

**Time:** 2 hours

**Prompt for Cline:**
```
Do NOT read CLINE_EXECUTION_PROMPT.md

Create comprehensive deployment documentation.

Create: DEPLOYMENT.md

Include:
1. Prerequisites (Docker, domain, SSL)
2. Environment variables list
3. Step-by-step deployment guide
4. Database backup/restore
5. Troubleshooting common issues
6. Monitoring setup
7. Scaling recommendations

STOP after this task and wait for confirmation.
```

---

### TASK L-5: Create User Documentation

**Time:** 2 hours

**Prompt for Cline:**
```
Do NOT read CLINE_EXECUTION_PROMPT.md

Create user-facing documentation.

Create: USER_GUIDE.md

Include:
1. Getting started
2. Course enrollment
3. Earning certificates
4. Using AI features
5. Gamification (XP, badges, levels)
6. Career paths
7. FAQ

Add screenshots where helpful.

STOP after this task and wait for confirmation.
```

---

## 📋 TASK EXECUTION ORDER

### Week 1: Critical Tasks (Must Do First)
Day 1: C-1, C-2, C-3, C-4
Day 2: C-5, C-6, C-7, C-8
Day 3: C-9, C-10, C-11, C-12
Day 4: C-13, C-14, C-15

### Week 2: High Priority Tasks
Day 5-6: H-1 through H-6
Day 7-8: H-7 through H-12

### Week 3: Medium Priority Tasks
Day 9-10: M-1 through M-4
Day 11-12: M-5 through M-8

### Week 4: Low Priority Tasks
Day 13-14: L-1 through L-5

---

## 📊 PROGRESS TRACKING

Create a file: PROGRESS.md

Track each task with:
- [ ] Task ID
- Started: Date/Time
- Completed: Date/Time
- Issues encountered
- Resolution

Update after each task completion.

---

## 🎯 SUCCESS CRITERIA

Project is launch-ready when:
- ✅ All Critical tasks completed
- ✅ All High priority tasks completed
- ✅ Certificate system working end-to-end
- ✅ All migrations applied
- ✅ Docker containers healthy
- ✅ No critical security issues
- ✅ Frontend loads without errors
- ✅ At least 3 test users can complete full flow

---

## 📞 SUPPORT REFERENCE

If Cline encounters issues:
1. Check error logs in terminal
2. Verify Docker containers running: docker-compose ps
3. Check database: docker-compose exec backend python manage.py dbshell
4. Check Redis: docker-compose exec redis redis-cli ping
5. Review recently modified files
6. Roll back last change if needed

---

## 🚀 FINAL NOTES

- Execute tasks in order within each priority level
- Don't skip critical tasks
- Test thoroughly after each task
- Document any deviations or issues
- Keep this roadmap updated
- Celebrate progress! 🎉

**Estimated Total Time:** 8-10 days to complete all tasks
**MVP Ready:** After Week 1-2 (Critical + High tasks)
**Production Ready:** After Week 3-4 (all tasks)

---

**Last Updated:** June 22, 2026  
**Status:** Ready for execution  
**Next Task:** C-1 (Apply Database Migrations)
