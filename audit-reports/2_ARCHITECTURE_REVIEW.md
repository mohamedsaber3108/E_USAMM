# E-USAM PLATFORM - ARCHITECTURE REVIEW

**Date:** 2026-06-21  
**Review Type:** Software Architecture Analysis  
**Scope:** Backend, Frontend, Infrastructure, Data Flow  

---

## EXECUTIVE SUMMARY

**Architecture Pattern:** Monolithic Backend + SPA Frontend (Traditional REST API)  
**Verdict:** ✅ **SOUND FOUNDATION** with ⚠️ **SCALABILITY CONCERNS**

The architecture is well-structured for an MVP but needs refactoring for Phase 4+ features. The service layer is under-utilized, background jobs are not configured, and the AI integration lacks proper queuing.

---

## 1. HIGH-LEVEL ARCHITECTURE

### 1.1 System Overview

```
┌─────────────────────────────────────────────────────────────┐
│                         CLIENT TIER                          │
├─────────────────────────────────────────────────────────────┤
│  React SPA (Vite + TypeScript + TailwindCSS)               │
│  - Pages: 9 routes                                          │
│  - State: React Query + Context API                         │
│  - Auth: JWT cookies                                        │
└────────────────────┬────────────────────────────────────────┘
                     │ HTTP/REST (axios)
                     │ CORS: localhost:5173 → localhost:8000
                     ▼
┌─────────────────────────────────────────────────────────────┐
│                     APPLICATION TIER                         │
├─────────────────────────────────────────────────────────────┤
│  Django 5.2 + Django REST Framework                         │
│  ├─ API Layer (ViewSets)                                    │
│  ├─ Service Layer (Business Logic) ⚠️ INCOMPLETE            │
│  ├─ Model Layer (35 models)                                 │
│  └─ Admin Panel (Django Unfold)                             │
└────────────────────┬────────────────────────────────────────┘
                     │
        ┌────────────┼────────────┐
        │            │            │
        ▼            ▼            ▼
┌──────────────┐ ┌──────────┐ ┌──────────────┐
│ PostgreSQL   │ │  Redis   │ │ External APIs│
│ (Planned)    │ │ (Caching)│ │ - Anthropic  │
│ SQLite (Dev) │ │ (Jobs)   │ │ - Brevo      │
└──────────────┘ └──────────┘ └──────────────┘
```

---

## 2. BACKEND ARCHITECTURE ANALYSIS

### 2.1 Layer Architecture

**Pattern:** Django MTV (Model-Template-View) + DRF + Service Layer

```
┌────────────────────────────────────────────────────┐
│                 PRESENTATION LAYER                 │
│  Django REST Framework ViewSets                    │
│  - Serialization                                   │
│  - Request validation                              │
│  - Response formatting                             │
│  - Permission checks                               │
└──────────────────┬─────────────────────────────────┘
                   │
┌──────────────────▼─────────────────────────────────┐
│                  SERVICE LAYER                     │
│  Business Logic Services                           │
│  ⚠️ STATUS: PARTIALLY IMPLEMENTED                  │
│  - AIService (30% complete)                        │
│  - GamificationService (50% complete)              │
│  - NotificationService (0% - empty)                │
│  - PathService (0% - empty)                        │
└──────────────────┬─────────────────────────────────┘
                   │
┌──────────────────▼─────────────────────────────────┐
│                   MODEL LAYER                      │
│  Django ORM Models (35 models)                     │
│  - Domain logic                                    │
│  - Data validation                                 │
│  - Relationships                                   │
│  - Indexes & constraints                           │
└────────────────────────────────────────────────────┘
```

**Analysis:**
- ✅ **Good:** Clear separation of concerns
- ⚠️ **Issue:** Service layer bypassed in most views (business logic in ViewSets)
- ❌ **Problem:** No repository pattern (direct ORM access everywhere)

---

### 2.2 App Structure

**Django Apps (7 apps):**

```
api/
├── core/           # Shared utilities
│   ├── models.py   (TimeStampedModel base)
│   ├── utils.py    (CustomPagination)
│   └── views.py    (Health check)
│
├── users/          # Authentication & Profiles
│   ├── models.py   (User, UserProfile)
│   ├── views.py    (Auth endpoints)
│   ├── serializers.py
│   └── admin.py
│
├── courses/        # Course management (MVP)
│   ├── models.py   (10 models)
│   ├── views.py    (CourseViewSet, EnrollmentViewSet)
│   ├── serializers.py (6 serializers)
│   ├── filters.py  (CourseFilter)
│   ├── permissions.py (IsEnrolledOrAdmin)
│   └── admin.py    (Custom admin with inlines)
│
├── careers/        # Career paths & roadmaps
│   ├── models.py   (6 models) ✅
│   ├── views.py    ❌ MISSING
│   ├── serializers.py ❌ MISSING
│   └── admin.py    ❌ NOT REGISTERED
│
├── gamification/   # XP, badges, challenges
│   ├── models.py   (6 models) ✅
│   ├── views.py    ❌ MISSING
│   ├── serializers.py ❌ MISSING
│   └── admin.py    ❌ NOT REGISTERED
│
├── ai_coach/       # AI conversations
│   ├── models.py   (3 models) ✅
│   ├── views.py    ❌ MISSING
│   ├── serializers.py ❌ MISSING
│   └── admin.py    ❌ NOT REGISTERED
│
├── notifications/  # Notifications & emails
│   ├── models.py   (3 models) ✅
│   ├── views.py    ❌ MISSING
│   ├── serializers.py ❌ MISSING
│   └── admin.py    ❌ NOT REGISTERED
│
└── analytics/      # User & course analytics
    ├── models.py   (4 models) ✅
    ├── views.py    ❌ MISSING
    ├── serializers.py ❌ MISSING
    └── admin.py    ❌ NOT REGISTERED
```

**Verdict:** 
- ✅ **Good:** Logical app separation (bounded contexts)
- ❌ **Issue:** 5 of 7 apps are incomplete (models only)

---

### 2.3 API Design

**Pattern:** RESTful API with DRF

**URL Structure:**
```
/api/v1/
├── auth/
│   ├── register/
│   ├── login/
│   ├── logout/
│   ├── user/
│   └── token/refresh/
│
├── courses/
│   ├── GET  /                     (list)
│   ├── GET  /{slug}/              (detail)
│   ├── GET  /{slug}/preview/      (preview cards)
│   ├── POST /{slug}/enroll/       (enroll)
│   └── GET  /{slug}/content/      (full content, auth)
│
├── categories/
│   └── GET  /                     (list)
│
├── cards/
│   ├── POST /{id}/reveal/
│   └── POST /{id}/complete/
│
├── enrollments/
│   └── GET  /my-courses/
│
├── reviews/
│   ├── GET  /?course={slug}
│   └── POST /
│
└── my-progress/
    └── GET  /
```

**Analysis:**
- ✅ **Good:** Consistent naming, versioned API
- ✅ **Good:** Slug-based URLs for public endpoints
- ⚠️ **Issue:** Mixing resource-based and RPC-style endpoints
  - Example: `/cards/{id}/reveal/` is RPC-style (should be PATCH `/cards/{id}/` with status)
- ❌ **Missing:** HATEOAS links (no resource discoverability)
- ❌ **Missing:** Pagination metadata in responses

---

### 2.4 Authentication Architecture

**Strategy:** JWT with HTTP-only Cookies

```
┌─────────────┐                           ┌─────────────┐
│   Client    │                           │   Server    │
│  (React)    │                           │  (Django)   │
└──────┬──────┘                           └──────┬──────┘
       │                                         │
       │ POST /api/v1/auth/login/               │
       │ { email, password }                    │
       ├────────────────────────────────────────>│
       │                                         │
       │                    ┌─────────────────┐  │
       │                    │ 1. Verify creds │  │
       │                    │ 2. Generate JWT │  │
       │                    │ 3. Set cookies  │  │
       │                    └─────────────────┘  │
       │                                         │
       │ Set-Cookie: ecomm-auth=<JWT>           │
       │ Set-Cookie: ecomm-refresh=<refresh>    │
       │ HttpOnly, Secure, SameSite=Lax         │
       │<────────────────────────────────────────│
       │                                         │
       │ GET /api/v1/courses/my-courses/        │
       │ Cookie: ecomm-auth=<JWT>               │
       ├────────────────────────────────────────>│
       │                                         │
       │                    ┌─────────────────┐  │
       │                    │ 1. Extract JWT  │  │
       │                    │ 2. Verify sig   │  │
       │                    │ 3. Check exp    │  │
       │                    └─────────────────┘  │
       │                                         │
       │ 200 OK { courses: [...] }              │
       │<────────────────────────────────────────│
```

**Configuration:**
```python
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=60),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=30),
    "ROTATE_REFRESH_TOKENS": True,  # ✅ Security best practice
    "AUTH_COOKIE_SECURE": True,      # ⚠️ Requires HTTPS
    "AUTH_COOKIE_HTTP_ONLY": True,   # ✅ XSS protection
    "AUTH_COOKIE_SAMESITE": "Lax",   # ✅ CSRF mitigation
}
```

**Verdict:**
- ✅ **Excellent:** Secure configuration (HTTP-only, Secure, SameSite)
- ✅ **Good:** Token rotation prevents reuse attacks
- ⚠️ **Issue:** No token blacklist (logout doesn't invalidate tokens server-side)
  - Fix: `rest_framework_simplejwt.token_blacklist` is installed but not used

---

### 2.5 Data Access Patterns

**Current Approach:** Direct ORM queries in ViewSets

**Example (courses/views.py:45):**
```python
def get_queryset(self):
    return Course.objects.filter(
        status='published'
    ).select_related(
        'category', 'category__domain', 'instructor'
    ).prefetch_related(
        'career_goals'
    ).annotate(
        enrolled_count=models.Count('enrollments'),
        avg_rating=models.Avg('reviews__rating')
    )
```

**Analysis:**
- ✅ **Good:** Uses `select_related` and `prefetch_related` (optimized)
- ✅ **Good:** Annotation reduces separate queries
- ❌ **Problem:** Query logic in view layer (should be in service/repository)
- ❌ **Problem:** No query result caching
- ❌ **Problem:** No database query monitoring (N+1 detection)

**Recommendation:** Introduce Repository Pattern

```python
# NEW: repositories/course_repository.py
class CourseRepository:
    @staticmethod
    def get_published_courses():
        return Course.objects.filter(
            status='published'
        ).select_related(
            'category', 'category__domain', 'instructor'
        ).prefetch_related('career_goals')
    
    @staticmethod
    @cache_result(timeout=3600, key='featured_courses')
    def get_featured_courses(limit=6):
        return CourseRepository.get_published_courses().filter(
            is_featured=True
        )[:limit]
```

---

### 2.6 Background Jobs Architecture

**Configured:** Django-RQ (Redis Queue)  
**Status:** ⚠️ INSTALLED BUT NOT USED

**Missing Job Definitions:**

```python
# NEEDED: jobs/gamification_jobs.py
@job
def check_daily_streaks():
    """Run at midnight to check all user streaks"""
    pass

@job
def award_daily_login_xp(user_id):
    """Award XP for daily login"""
    pass

@job
def check_badge_eligibility(user_id):
    """Check if user earned new badges"""
    pass

# NEEDED: jobs/notification_jobs.py
@job
def send_streak_warning_email(user_id):
    """Send email if streak about to break"""
    pass

@job
def send_weekly_digest(user_id):
    """Send weekly learning digest"""
    pass

# NEEDED: jobs/analytics_jobs.py
@job('high')
def aggregate_course_analytics(course_id):
    """Update course analytics"""
    pass

@job('low')
def aggregate_platform_metrics():
    """Update platform-wide metrics"""
    pass
```

**Configuration Needed:**

```python
# settings/base.py
RQ_QUEUES = {
    'default': {
        'URL': os.getenv('REDIS_URL', 'redis://127.0.0.1:6379/0'),
        'DEFAULT_TIMEOUT': 300,
    },
    'high': {
        'URL': os.getenv('REDIS_URL', 'redis://127.0.0.1:6379/0'),
        'DEFAULT_TIMEOUT': 180,
    },
    'low': {
        'URL': os.getenv('REDIS_URL', 'redis://127.0.0.1:6379/0'),
        'DEFAULT_TIMEOUT': 600,
    },
}

# Scheduled jobs (crontab)
CRONJOBS = [
    ('0 0 * * *', 'jobs.gamification_jobs.check_daily_streaks'),  # Midnight
    ('0 8 * * 1', 'jobs.notification_jobs.send_weekly_digests'), # Monday 8am
    ('0 * * * *', 'jobs.analytics_jobs.aggregate_platform_metrics'), # Hourly
]
```

**Critical Issue:** Without background jobs, these features will not work:
- Streak tracking
- Badge awarding
- Email notifications
- Analytics aggregation
- Re-engagement campaigns

---

### 2.7 External Service Integration

#### **Anthropic Claude API**

**Integration Point:** `services/ai_service.py`

**Current Implementation:**
```python
class AIService:
    def __init__(self):
        self.api_key = getattr(settings, 'ANTHROPIC_API_KEY', '')
        self.model = 'claude-sonnet-4-6'
        self._client = None  # Lazy init
    
    def _call_api(self, prompt: str, max_tokens: int = 1000) -> str:
        response = self.client.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            messages=[{"role": "user", "content": prompt}]
        )
        return response.content[0].text
```

**Issues:**
1. ❌ **No error handling** - API failures crash the request
2. ❌ **No retries** - Transient failures not handled
3. ❌ **No timeout** - Can hang indefinitely
4. ❌ **No rate limiting** - Can exceed quota
5. ❌ **No cost tracking** - Cannot monitor expenses
6. ❌ **Synchronous calls** - Blocks request thread (should be async)

**Recommended Architecture:**

```python
from anthropic import Anthropic, APIError
import backoff
import logging

class AIService:
    def __init__(self):
        self.client = Anthropic(
            api_key=settings.ANTHROPIC_API_KEY,
            timeout=30.0,  # 30 sec timeout
        )
        self.model = settings.AI_MODEL
        self.cost_tracker = CostTracker()
    
    @backoff.on_exception(
        backoff.expo,
        (APIError, httpx.TimeoutException),
        max_tries=3
    )
    @ratelimit(key='user', rate='10/m')  # 10 calls per minute per user
    def _call_api(self, prompt: str, max_tokens: int = 1000) -> str:
        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                messages=[{"role": "user", "content": prompt}]
            )
            
            # Track costs
            self.cost_tracker.log(
                model=self.model,
                input_tokens=response.usage.input_tokens,
                output_tokens=response.usage.output_tokens,
            )
            
            return response.content[0].text
            
        except APIError as e:
            logger.error(f"Anthropic API error: {e}")
            raise ServiceUnavailableError("AI service temporarily unavailable")
```

**Better:** Move AI calls to background jobs

```python
# views.py
@action(detail=False, methods=['post'])
def ask_coach(self, request):
    job = django_rq.enqueue(
        'services.ai_service.process_coach_message',
        user_id=request.user.id,
        message=request.data['message']
    )
    return Response({'job_id': job.id, 'status': 'processing'})

# Client polls for result
@action(detail=False, methods=['get'])
def coach_response(self, request, job_id):
    job = django_rq.get_queue().fetch_job(job_id)
    if job.is_finished:
        return Response({'response': job.result})
    return Response({'status': 'processing'}, status=202)
```

---

#### **Brevo Email Service**

**Integration:** django-anymail + Brevo backend

**Configuration (settings/base.py:258):**
```python
ANYMAIL = {
    "BREVO_API_KEY": os.getenv("BREVO_API_KEY"),
    "BREVO_SENDER": os.getenv("DEFAULT_FROM_EMAIL", "donotreply@yourdomain.com"),
}

EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = 'smtp-relay.brevo.com'
EMAIL_PORT = 587
EMAIL_USE_TLS = True
EMAIL_TIMEOUT = 10
```

**Issues:**
1. ⚠️ **Mixed backends** - Both anymail and SMTP configured (choose one)
2. ❌ **No email queue** - Sending emails blocks request thread
3. ❌ **No failure handling** - Failed emails lost
4. ❌ **No tracking** - Cannot see delivery/open rates
5. ❌ **No templates** - HTML email templates not configured

**Recommendation:**

```python
# Use Anymail only (simpler)
EMAIL_BACKEND = 'anymail.backends.brevo.EmailBackend'

# Queue emails in background
from django_rq import job

@job('default')
def send_email_async(subject, body, recipient_list, template_id=None):
    from django.core.mail import send_mail
    
    try:
        send_mail(
            subject=subject,
            message=body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=recipient_list,
            fail_silently=False,
        )
        
        # Log success
        EmailLog.objects.create(
            recipient_email=recipient_list[0],
            subject=subject,
            status='sent',
            template_id=template_id,
        )
        
    except Exception as e:
        # Log failure
        EmailLog.objects.create(
            recipient_email=recipient_list[0],
            subject=subject,
            status='failed',
            error_message=str(e),
        )
        raise
```

---

## 3. FRONTEND ARCHITECTURE ANALYSIS

### 3.1 Application Structure

```
frontend/src/
├── api/
│   ├── client.ts           # Axios instance with interceptors
│   └── index.ts            # API functions (getCourses, enrollCourse, etc.)
│
├── contexts/
│   └── AuthContext.tsx     # Auth state management
│
├── pages/                  # 9 route components
│   ├── Landing.tsx         (24KB - largest file)
│   ├── CourseCatalog.tsx   (8KB)
│   ├── CourseDetail.tsx    (12KB)
│   ├── CoursePlayer.tsx    (20KB - card flip logic)
│   ├── MyLearning.tsx      (6KB)
│   ├── Login.tsx           (3KB)
│   ├── Register.tsx        (3KB)
│   ├── Index.tsx           (7KB - catalog alias)
│   └── NotFound.tsx        (2KB)
│
├── components/
│   ├── Header.tsx
│   ├── Footer.tsx
│   ├── Navbar.tsx
│   ├── GameCard.tsx        # 3D flip card component
│   ├── CardModal.tsx       # Card detail modal
│   ├── CategoryFilter.tsx
│   ├── CourseOverview.tsx
│   ├── LoadingSpinner.tsx
│   ├── SEO.tsx
│   └── ui/                 # shadcn/ui components (60+)
│
└── App.tsx                 # Router configuration
```

**Analysis:**
- ✅ **Good:** Clear separation (pages vs components)
- ⚠️ **Issue:** Large page files (20KB+) should be split
- ❌ **Missing:** Hooks directory (custom hooks scattered in pages)
- ❌ **Missing:** Utils directory (helper functions inline)
- ❌ **Missing:** Types directory (types scattered or inline)

---

### 3.2 State Management

**Pattern:** React Query + Context API

**Data Fetching (React Query):**
```typescript
// Example: CourseCatalog.tsx
const { data: courses, isLoading } = useQuery({
  queryKey: ['courses', filters],
  queryFn: () => api.getCourses(filters),
  staleTime: 5 * 60 * 1000, // 5 min
});
```

**Auth State (Context):**
```typescript
// contexts/AuthContext.tsx
export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  
  // Load user on mount
  useEffect(() => {
    api.getCurrentUser()
      .then(setUser)
      .catch(() => setUser(null))
      .finally(() => setIsLoading(false));
  }, []);
  
  return (
    <AuthContext.Provider value={{ user, isLoading }}>
      {children}
    </AuthContext.Provider>
  );
};
```

**Analysis:**
- ✅ **Good:** React Query handles caching, refetching
- ✅ **Good:** Minimal global state (only auth)
- ⚠️ **Issue:** No optimistic updates (UX could be smoother)
- ❌ **Missing:** Global loading state (no top-level loading bar)
- ❌ **Missing:** Error boundary (crashes show blank screen)

---

### 3.3 Routing

**Pattern:** React Router v7

```typescript
// App.tsx
function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route path="/" element={<Landing />} />
          <Route path="/courses" element={<CourseCatalog />} />
          <Route path="/courses/:slug" element={<CourseDetail />} />
          <Route path="/learn/:slug" element={<ProtectedRoute><CoursePlayer /></ProtectedRoute>} />
          <Route path="/my-learning" element={<ProtectedRoute><MyLearning /></ProtectedRoute>} />
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
          <Route path="*" element={<NotFound />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}
```

**Analysis:**
- ✅ **Good:** Simple, clear routes
- ✅ **Good:** Protected routes wrapper
- ⚠️ **Issue:** No lazy loading (all pages loaded at once)
- ❌ **Missing:** Nested routes (no layout wrapper)
- ❌ **Missing:** Route-based code splitting

**Recommended:**
```typescript
import { lazy, Suspense } from 'react';

const CourseDetail = lazy(() => import('./pages/CourseDetail'));
const CoursePlayer = lazy(() => import('./pages/CoursePlayer'));

<Route 
  path="/courses/:slug" 
  element={
    <Suspense fallback={<LoadingSpinner />}>
      <CourseDetail />
    </Suspense>
  } 
/>
```

---

### 3.4 API Client

**Implementation (api/client.ts):**
```typescript
import axios from 'axios';

const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_URL || '/api/v1',
  withCredentials: true,  // Send cookies
  headers: {
    'Content-Type': 'application/json',
  },
});

// Response interceptor for token refresh
apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    if (error.response?.status === 401) {
      // Try to refresh token
      try {
        await axios.post('/api/v1/auth/token/refresh/', {}, {
          withCredentials: true,
        });
        // Retry original request
        return apiClient(error.config);
      } catch {
        // Refresh failed, logout
        window.location.href = '/login';
      }
    }
    return Promise.reject(error);
  }
);
```

**Analysis:**
- ✅ **Excellent:** Automatic token refresh
- ✅ **Good:** Centralized error handling
- ⚠️ **Issue:** No request retry logic (only for 401)
- ❌ **Missing:** Request timeout configuration
- ❌ **Missing:** Offline detection

---

## 4. DATA FLOW ANALYSIS

### 4.1 Course Enrollment Flow

```
┌─────────────────────────────────────────────────────────────────┐
│                         USER ACTION                             │
│  "Click Enroll Button on /courses/find-your-why"              │
└──────────────────────┬──────────────────────────────────────────┘
                       │
                       ▼
┌──────────────────────────────────────────────────────────────────┐
│ FRONTEND: CourseDetail.tsx                                       │
│ onClick={() => enrollMutation.mutate()}                         │
└──────────────────────┬───────────────────────────────────────────┘
                       │ POST /api/v1/courses/find-your-why/enroll/
                       │ Cookie: ecomm-auth=<JWT>
                       ▼
┌──────────────────────────────────────────────────────────────────┐
│ BACKEND: courses/views.py:CourseViewSet.enroll()                │
│ 1. Verify JWT (DRF auth)                                        │
│ 2. Check if already enrolled                                    │
│ 3. Create CourseEnrollment(user, course)                        │
│ 4. Update course.enrollment_count += 1                          │
│ 5. (MISSING) Award "first_course" XP                            │
│ 6. (MISSING) Create notification                                │
│ 7. (MISSING) Send welcome email                                 │
│ 8. Return enrollment data                                       │
└──────────────────────┬───────────────────────────────────────────┘
                       │ 201 Created
                       │ { enrollment: {...}, progress: 0% }
                       ▼
┌──────────────────────────────────────────────────────────────────┐
│ FRONTEND: React Query cache update                              │
│ - Invalidate 'my-courses' query                                 │
│ - Update course detail data                                     │
│ - Show success toast                                            │
│ - Navigate to /learn/find-your-why                             │
└──────────────────────────────────────────────────────────────────┘
```

**Issues in Flow:**
1. No XP awarding (gamification service not called)
2. No notification creation (service empty)
3. No email sending (not implemented)
4. No analytics event tracking

---

### 4.2 Card Completion Flow (with Gamification)

**CURRENT (Incomplete):**
```
User reveals card
  ↓
POST /api/v1/cards/{id}/reveal/
  ↓
CardProgress.is_revealed = True
  ↓
Update enrollment.progress_percentage
  ↓
Return 200 OK
```

**SHOULD BE:**
```
User completes card (quiz/action)
  ↓
POST /api/v1/cards/{id}/complete/
  ↓
┌─────────────────────────────────┐
│ Transaction Start               │
│ 1. Update CardProgress          │
│ 2. Update enrollment progress   │
│ 3. Award XP (gamification svc)  │
│    ├─ Check level up            │
│    ├─ Check badges              │
│    └─ Update streak             │
│ 4. Create notification          │
│ 5. Queue analytics event        │
│ Transaction Commit              │
└─────────────────────────────────┘
  ↓
Background Jobs Triggered:
  - Check badge eligibility
  - Send achievement notification
  - Update course analytics
  ↓
Return { xp_awarded, leveled_up, badges_earned, new_progress }
```

**Missing Implementation:** Steps 3-5 do not exist

---

## 5. SCALABILITY ANALYSIS

### 5.1 Current Bottlenecks

#### **1. Synchronous AI Calls**
- **Problem:** AI API calls block request thread (30-60 sec)
- **Impact:** Server can handle only N concurrent users = N workers
- **Solution:** Move to background jobs with job queuing

#### **2. No Database Query Optimization**
- **Problem:** No query monitoring, potential N+1 issues
- **Example:** Fetching course with all cards loads each card individually
- **Solution:** Use `django-silk` or `django-debug-toolbar` to profile

#### **3. No Caching Strategy**
- **Cached:** Featured courses (1 hour)
- **Not Cached:** Course list, categories, user progress
- **Solution:** Cache course lists by filter (5 min), categories (1 day)

#### **4. No CDN for Static Assets**
- **Problem:** Images served from Django (slow)
- **Solution:** Move to S3 + CloudFront

#### **5. SQLite in Development**
- **Problem:** SQLite has file locking issues under concurrent writes
- **Solution:** Use PostgreSQL even in dev (docker-compose)

---

### 5.2 Scaling Recommendations

**Current Capacity (estimated):**
- Concurrent users: 50-100
- API requests/sec: 20-30
- Database connections: 10 (default)

**To Scale to 1,000 users:**

```
┌───────────────────────────────────────────────────────────────┐
│                        LOAD BALANCER                          │
│                   (nginx or AWS ALB)                          │
└────────────┬──────────────────────────────┬───────────────────┘
             │                              │
       ┌─────▼─────┐                  ┌─────▼─────┐
       │ Django 1  │                  │ Django 2  │
       │ Gunicorn  │                  │ Gunicorn  │
       │ 4 workers │                  │ 4 workers │
       └─────┬─────┘                  └─────┬─────┘
             │                              │
             └──────────────┬───────────────┘
                            │
                ┌───────────┼───────────┐
                │           │           │
           ┌────▼────┐ ┌────▼────┐ ┌───▼────┐
           │ Postgres│ │  Redis  │ │   S3   │
           │ Primary │ │ Cluster │ │ Media  │
           └─────────┘ └─────────┘ └────────┘
```

**Changes Needed:**
1. Move to PostgreSQL with connection pooling (PgBouncer)
2. Add Redis cluster for caching + job queue
3. Deploy 2+ app servers behind load balancer
4. Move media files to S3
5. Add CDN for static assets
6. Separate RQ workers (4+ worker processes)

---

## 6. SECURITY ARCHITECTURE

### 6.1 Authentication Flow (Detailed)

**Current Flow:**
```
┌─────────────────────────────────────────────────────────────────┐
│ 1. User submits login (email + password)                       │
└──────────────────────┬──────────────────────────────────────────┘
                       │ POST /api/v1/auth/login/
                       │ { email, password }
                       ▼
┌──────────────────────────────────────────────────────────────────┐
│ 2. Django verifies credentials                                   │
│    - Check email exists                                          │
│    - Verify password hash                                        │
│    - Check account active                                        │
└──────────────────────┬───────────────────────────────────────────┘
                       │ ✅ Valid
                       ▼
┌──────────────────────────────────────────────────────────────────┐
│ 3. Generate JWT tokens                                           │
│    Access Token:                                                 │
│      - Payload: { user_id, email, exp: now + 60min }           │
│      - Signed with: SECRET_KEY (HS256)                          │
│    Refresh Token:                                                │
│      - Payload: { user_id, exp: now + 30days, jti: UUID }      │
│      - Signed with: SECRET_KEY (HS256)                          │
│      - Stored in DB (token blacklist table)                     │
└──────────────────────┬───────────────────────────────────────────┘
                       │
                       ▼
┌──────────────────────────────────────────────────────────────────┐
│ 4. Set HTTP-only cookies                                         │
│    Set-Cookie: ecomm-auth=<access_jwt>; HttpOnly; Secure;      │
│                SameSite=Lax; Max-Age=3600; Path=/               │
│    Set-Cookie: ecomm-refresh=<refresh_jwt>; HttpOnly; Secure;  │
│                SameSite=Lax; Max-Age=2592000; Path=/            │
└──────────────────────┬───────────────────────────────────────────┘
                       │ 200 OK
                       │ { user: {...} }
                       ▼
┌──────────────────────────────────────────────────────────────────┐
│ 5. Frontend stores user state (React Context)                   │
│    - No token in localStorage (secure!)                         │
│    - Cookies sent automatically on subsequent requests          │
└──────────────────────────────────────────────────────────────────┘
```

**Security Analysis:**
- ✅ **Excellent:** HTTP-only cookies prevent XSS token theft
- ✅ **Good:** SameSite=Lax prevents CSRF
- ✅ **Good:** Secure flag requires HTTPS
- ✅ **Good:** Refresh token rotation prevents reuse
- ⚠️ **Issue:** Logout doesn't blacklist access token (valid until expiry)
- ❌ **Missing:** Failed login attempt tracking (brute-force prevention)
- ❌ **Missing:** Device fingerprinting

---

### 6.2 Authorization Model

**Permission Classes Used:**
- `IsAuthenticated` - User must be logged in
- `IsAuthenticatedOrReadOnly` - Read public, write auth
- `AllowAny` - Public access
- `IsEnrolledOrAdmin` - Custom: user enrolled in course or admin
- `IsOwnerOrReadOnly` - Custom: user owns resource

**Object-Level Permissions:**
```python
# courses/permissions.py
class IsEnrolledOrAdmin(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        if request.user.is_staff:
            return True
        return CourseEnrollment.objects.filter(
            user=request.user,
            course=obj
        ).exists()
```

**Analysis:**
- ✅ **Good:** Custom permissions for business logic
- ⚠️ **Issue:** Query on every request (should cache enrollment check)
- ❌ **Missing:** Role-based permissions (admin, instructor, student)
- ❌ **Missing:** Permission groups (no Django groups used)

---

## 7. ERROR HANDLING & RESILIENCE

### 7.1 Current Error Handling

**Backend:**
```python
# Example: courses/views.py
def enroll(self, request, slug=None):
    course = self.get_object()
    enrollment, created = CourseEnrollment.objects.get_or_create(
        user=request.user,
        course=course
    )
    if not created:
        return Response(
            {'detail': 'Already enrolled'},
            status=status.HTTP_400_BAD_REQUEST
        )
    return Response(EnrollmentSerializer(enrollment).data)
```

**Issues:**
- ❌ No try/except blocks (database errors crash request)
- ❌ No validation error normalization
- ❌ No error logging (no context for debugging)

**Frontend:**
```typescript
// Example: CourseDetail.tsx
const enrollMutation = useMutation({
  mutationFn: () => api.enrollCourse(slug),
  onSuccess: () => {
    toast.success('Enrolled successfully!');
    navigate(`/learn/${slug}`);
  },
  onError: (error) => {
    toast.error('Enrollment failed');  // Generic message
  },
});
```

**Issues:**
- ❌ Error messages not specific (user doesn't know why it failed)
- ❌ No retry logic
- ❌ No fallback UI

---

### 7.2 Recommended Error Handling

**Backend:**
```python
from rest_framework.exceptions import APIException
import logging

logger = logging.getLogger(__name__)

class CourseEnrollmentError(APIException):
    status_code = 400
    default_detail = 'Unable to enroll in course'

@action(detail=True, methods=['post'])
def enroll(self, request, slug=None):
    try:
        course = self.get_object()
        
        # Check if course allows enrollment
        if course.pricing_type != 'free' and not has_purchased(request.user, course):
            return Response(
                {'detail': 'Course requires purchase', 'code': 'PAYMENT_REQUIRED'},
                status=status.HTTP_402_PAYMENT_REQUIRED
            )
        
        # Create enrollment
        enrollment, created = CourseEnrollment.objects.get_or_create(
            user=request.user,
            course=course
        )
        
        if not created:
            return Response(
                {'detail': 'Already enrolled', 'code': 'ALREADY_ENROLLED'},
                status=status.HTTP_409_CONFLICT
            )
        
        # Award XP (handle failure gracefully)
        try:
            gamification_service.award_xp(
                request.user,
                source='course_enroll',
                source_id=course.id,
            )
        except Exception as e:
            logger.error(f"Failed to award XP on enrollment: {e}")
            # Continue (don't fail enrollment)
        
        return Response(
            EnrollmentSerializer(enrollment).data,
            status=status.HTTP_201_CREATED
        )
        
    except CourseEnrollmentError as e:
        logger.warning(f"Enrollment failed for {request.user.id}: {e}")
        raise
    except Exception as e:
        logger.exception(f"Unexpected error in enrollment: {e}")
        raise APIException("An unexpected error occurred")
```

**Frontend:**
```typescript
const enrollMutation = useMutation({
  mutationFn: () => api.enrollCourse(slug),
  retry: 2,  // Retry twice on failure
  onSuccess: () => {
    toast.success('Enrolled successfully!');
    queryClient.invalidateQueries(['my-courses']);
    navigate(`/learn/${slug}`);
  },
  onError: (error: AxiosError) => {
    const code = error.response?.data?.code;
    const message = error.response?.data?.detail || 'Enrollment failed';
    
    if (code === 'PAYMENT_REQUIRED') {
      toast.error('This course requires payment');
      navigate(`/checkout/${slug}`);
    } else if (code === 'ALREADY_ENROLLED') {
      toast.info('You are already enrolled in this course');
      navigate(`/learn/${slug}`);
    } else {
      toast.error(message);
    }
  },
});
```

---

## 8. MONITORING & OBSERVABILITY

### 8.1 Current State ❌ NONE

**Missing:**
- No error tracking (Sentry)
- No APM (Application Performance Monitoring)
- No log aggregation (ELK, CloudWatch)
- No uptime monitoring (Pingdom, UptimeRobot)
- No analytics (Google Analytics, Mixpanel)

---

### 8.2 Recommended Monitoring Stack

```
┌─────────────────────────────────────────────────────────────┐
│                    MONITORING LAYERS                        │
├─────────────────────────────────────────────────────────────┤
│ 1. Error Tracking                                           │
│    - Sentry (backend + frontend)                            │
│    - Captures exceptions, stack traces, user context        │
│                                                             │
│ 2. Performance Monitoring                                   │
│    - Django Silk (dev) - query profiling                    │
│    - New Relic / DataDog (prod) - APM                       │
│    - Web Vitals (frontend) - LCP, FID, CLS                  │
│                                                             │
│ 3. Logging                                                  │
│    - Structured logs (JSON format)                          │
│    - CloudWatch / ELK stack                                 │
│    - Log levels: DEBUG, INFO, WARNING, ERROR, CRITICAL      │
│                                                             │
│ 4. Uptime Monitoring                                        │
│    - UptimeRobot (free) - every 5 min                       │
│    - Health check endpoint: /api/health/                    │
│    - Alerts: Email + SMS                                    │
│                                                             │
│ 5. User Analytics                                           │
│    - Plausible / Google Analytics (frontend)                │
│    - Track: page views, enrollments, completions           │
│                                                             │
│ 6. Business Metrics Dashboard                               │
│    - Grafana + Prometheus                                   │
│    - Metrics: active users, API latency, DB queries         │
└─────────────────────────────────────────────────────────────┘
```

---

## 9. DEPLOYMENT ARCHITECTURE

### 9.1 Current Docker Setup

**docker-compose.yml:**
```yaml
services:
  backend:
    build: ./backend
    ports: ["8000:8000"]
    volumes:
      - backend-media:/app/media
      - backend-db:/app  # SQLite in volume
    environment:
      - SECRET_KEY=change-me-in-production-please  ⚠️
  
  frontend:
    build: ./frontend
    ports: ["80:80"]
    depends_on: [backend]
```

**Issues:**
1. ❌ No PostgreSQL service
2. ❌ No Redis service
3. ⚠️ Insecure defaults
4. ❌ No health checks
5. ❌ No restart policies

---

### 9.2 Recommended Production Architecture

```
                          INTERNET
                             │
                             │
                   ┌─────────▼────────┐
                   │   CloudFlare     │
                   │   (CDN + DDoS)   │
                   └─────────┬────────┘
                             │
                   ┌─────────▼────────┐
                   │  AWS ALB / nginx │
                   │  (Load Balancer) │
                   └─────────┬────────┘
                             │
              ┌──────────────┼──────────────┐
              │              │              │
         ┌────▼────┐    ┌────▼────┐   ┌────▼────┐
         │Django 1 │    │Django 2 │   │Django 3 │
         │Gunicorn │    │Gunicorn │   │Gunicorn │
         │4 workers│    │4 workers│   │4 workers│
         └────┬────┘    └────┬────┘   └────┬────┘
              │              │              │
              └──────────────┼──────────────┘
                             │
              ┌──────────────┼──────────────┐
              │              │              │
         ┌────▼────┐    ┌────▼────┐   ┌────▼────┐
         │Postgres │    │  Redis  │   │   S3    │
         │ RDS     │    │ Cluster │   │ Bucket  │
         │Read Rep.│    │ Primary │   │         │
         └─────────┘    │ Replica │   └─────────┘
                        └─────────┘

       Background Workers (separate containers):
       ┌────────────────────────────────────┐
       │ RQ Worker 1 (high priority)        │
       │ RQ Worker 2 (default)              │
       │ RQ Worker 3 (low priority)         │
       └────────────────────────────────────┘
```

**Infrastructure as Code:**
```yaml
# docker-compose.prod.yml
services:
  postgres:
    image: postgres:16-alpine
    environment:
      POSTGRES_DB: eusam
      POSTGRES_USER: ${DB_USER}
      POSTGRES_PASSWORD: ${DB_PASSWORD}
    volumes:
      - postgres-data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ${DB_USER}"]
      interval: 10s
      timeout: 5s
      retries: 5
  
  redis:
    image: redis:7-alpine
    volumes:
      - redis-data:/data
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 3s
      retries: 5
  
  backend:
    build: ./backend
    command: gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 4
    environment:
      - DATABASE_URL=postgres://${DB_USER}:${DB_PASSWORD}@postgres:5432/eusam
      - REDIS_URL=redis://redis:6379/0
      - SECRET_KEY=${SECRET_KEY}
      - DJANGO_SETTINGS_MODULE=config.settings.prod
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_healthy
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/api/health/"]
      interval: 30s
      timeout: 10s
      retries: 3
    deploy:
      replicas: 2
      resources:
        limits:
          cpus: '1'
          memory: 1G
  
  rq-worker:
    build: ./backend
    command: python manage.py rqworker default
    environment:
      - DATABASE_URL=postgres://${DB_USER}:${DB_PASSWORD}@postgres:5432/eusam
      - REDIS_URL=redis://redis:6379/0
    depends_on:
      - postgres
      - redis
    deploy:
      replicas: 3
  
  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf
      - ./ssl:/etc/nginx/ssl
    depends_on:
      - backend
```

---

## 10. RECOMMENDATIONS SUMMARY

### 10.1 Critical Architecture Changes

1. **Implement Service Layer Properly**
   - Move business logic from views to services
   - Complete empty services (notification, path)
   - Add repository pattern for data access

2. **Setup Background Job Processing**
   - Configure Django-RQ queues
   - Implement job definitions
   - Setup crontab for scheduled tasks

3. **Make AI Calls Asynchronous**
   - Move to background jobs
   - Add job status polling endpoints
   - Implement cost tracking

4. **Add Proper Error Handling**
   - Try/except blocks in all views
   - Structured error responses
   - Frontend error boundaries

5. **Implement Caching Strategy**
   - Redis for data caching
   - Query result caching
   - API response caching

### 10.2 Short-term Improvements

6. Split large frontend components
7. Add lazy loading for routes
8. Implement proper logging
9. Add health check endpoints
10. Setup monitoring (Sentry minimum)

### 10.3 Medium-term Refactoring

11. Introduce repository pattern
12. Add comprehensive tests
13. Setup CI/CD pipeline
14. Migrate to PostgreSQL (even in dev)
15. Move media files to S3

---

## CONCLUSION

**Architecture Grade: B-** (Good foundation, needs completion)

The E-USAM architecture is **well-designed for an MVP** but has **significant gaps** in the service layer and background processing. The frontend is solid, but the backend needs substantial work to support Phase 4-10 features.

**Key Strengths:**
- ✅ Clean separation of concerns
- ✅ Secure authentication (JWT cookies)
- ✅ Modern tech stack
- ✅ Scalable database schema

**Key Weaknesses:**
- ❌ Incomplete service layer
- ❌ No background job processing
- ❌ Synchronous AI calls
- ❌ Limited error handling
- ❌ No monitoring

**Next Steps:**
1. Complete service implementations
2. Configure background jobs
3. Add error handling + logging
4. Setup monitoring
5. Write tests

---

**Document Status:** ✅ COMPLETE  
**Next Review:** After service layer implementation  
**Architect:** Senior Software Architect  
**Date:** 2026-06-21
