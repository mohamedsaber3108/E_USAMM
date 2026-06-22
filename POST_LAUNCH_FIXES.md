# 🔧 POST-LAUNCH FIXES & OPTIMIZATIONS

**Purpose:** Issues and improvements to implement AFTER launching today  
**For:** GLM/Cline to code after real users start using the platform  
**Priority:** Critical → High → Medium → Low

---

## 🚨 CRITICAL FIXES (Fix Immediately)

These issues will likely appear within first 24 hours of launch:

### 1. Performance Issues Under Real Traffic

**Problem:** Site slows down with real users  
**GLM Task:**

```
TASK: Optimize database queries causing slowdowns

STEPS:
1. Run Django debug toolbar in production mode (temporarily)
   - Install: pip install django-debug-toolbar
   - Enable only for admin users
   - Identify N+1 queries

2. Add select_related and prefetch_related:
   
File: backend/api/courses/views.py
Add to all course list views:
```python
Course.objects.select_related('category', 'instructor').prefetch_related('modules__lessons__cards')
```

3. Add database indexes:

File: backend/api/courses/models.py
Add to Course model:
```python
class Meta:
    indexes = [
        models.Index(fields=['status', 'featured', '-created_at']),
        models.Index(fields=['category', 'difficulty']),
        models.Index(fields=['slug']),
    ]
```

Add to Card model:
```python
class Meta:
    indexes = [
        models.Index(fields=['course', 'position']),
        models.Index(fields=['card_type', 'active']),
    ]
```

4. Add Redis caching to frequently accessed data:

File: backend/api/courses/views.py
```python
from django.core.cache import cache

def get_featured_courses(self):
    cache_key = 'featured_courses'
    courses = cache.get(cache_key)
    if courses is None:
        courses = Course.objects.filter(featured=True)[:6]
        cache.set(cache_key, courses, 3600)  # 1 hour
    return courses
```

5. Optimize course catalog query:

File: backend/api/courses/views.py
Replace existing CourseListView with:
```python
class CourseListView(generics.ListAPIView):
    serializer_class = CourseListSerializer
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['category', 'difficulty', 'price', 'status']
    search_fields = ['title', 'description']
    ordering_fields = ['created_at', 'rating', 'enrolled_count']
    
    def get_queryset(self):
        return Course.objects.select_related(
            'category', 'category__domain'
        ).prefetch_related(
            'career_goals'
        ).annotate(
            enrolled_count=Count('enrollments'),
            avg_rating=Avg('reviews__rating')
        ).filter(status='published')
```

VALIDATE:
- Check Django debug toolbar (queries should be < 20 per page)
- Page load time < 2 seconds
- API response time < 300ms

REPORT: "✅ Database queries optimized, caching added"
```

---

### 2. Frontend Bundle Size Too Large

**Problem:** Slow initial load on mobile/slow connections  
**GLM Task:**

```
TASK: Reduce frontend bundle size

File: frontend/vite.config.ts
Add code splitting:
```typescript
export default defineConfig({
  build: {
    rollupOptions: {
      output: {
        manualChunks: {
          'react-vendor': ['react', 'react-dom', 'react-router-dom'],
          'ui-vendor': ['@radix-ui/react-dialog', '@radix-ui/react-dropdown-menu'],
          'chart-vendor': ['recharts'],
          'form-vendor': ['react-hook-form', 'zod'],
        },
      },
    },
    chunkSizeWarningLimit: 1000,
  },
})
```

File: frontend/src/App.tsx
Add lazy loading:
```typescript
import { lazy, Suspense } from 'react'

const CourseCatalog = lazy(() => import('./pages/CourseCatalog'))
const CourseDetail = lazy(() => import('./pages/CourseDetail'))
const CoursePlayer = lazy(() => import('./pages/CoursePlayer'))
const MyLearning = lazy(() => import('./pages/MyLearning'))
const Dashboard = lazy(() => import('./pages/Dashboard'))

// Wrap routes with Suspense
<Suspense fallback={<LoadingSpinner />}>
  <Routes>
    <Route path="/catalog" element={<CourseCatalog />} />
    {/* ... other routes */}
  </Routes>
</Suspense>
```

File: frontend/src/components/LoadingSpinner.tsx (create)
```typescript
export default function LoadingSpinner() {
  return (
    <div className="flex items-center justify-center min-h-screen">
      <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
    </div>
  )
}
```

VALIDATE:
- Run: npm run build
- Check dist/ folder size (should be < 500KB gzipped)
- Test on slow 3G connection

REPORT: "✅ Bundle size optimized with code splitting"
```

---

### 3. Mobile Layout Issues

**Problem:** Layout breaks on certain mobile devices  
**GLM Task:**

```
TASK: Fix mobile responsive issues

File: frontend/src/components/navigation/Navbar.tsx
Fix mobile menu:
```typescript
const [isMobileMenuOpen, setIsMobileMenuOpen] = useState(false)

// Add viewport meta check
useEffect(() => {
  const handleResize = () => {
    if (window.innerWidth > 768) {
      setIsMobileMenuOpen(false)
    }
  }
  window.addEventListener('resize', handleResize)
  return () => window.removeEventListener('resize', handleResize)
}, [])

// Add overflow hidden when menu open
useEffect(() => {
  if (isMobileMenuOpen) {
    document.body.style.overflow = 'hidden'
  } else {
    document.body.style.overflow = 'unset'
  }
}, [isMobileMenuOpen])
```

File: frontend/src/index.css
Add mobile-first breakpoints:
```css
/* Fix text overflow on mobile */
@layer utilities {
  .text-truncate-2 {
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
  }
  
  .text-truncate-3 {
    display: -webkit-box;
    -webkit-line-clamp: 3;
    -webkit-box-orient: vertical;
    overflow: hidden;
  }
}

/* Fix card grid on very small screens */
@media (max-width: 375px) {
  .course-grid {
    grid-template-columns: 1fr !important;
  }
}

/* Fix horizontal scroll issues */
body {
  overflow-x: hidden;
}

.container {
  max-width: 100vw;
  overflow-x: hidden;
}
```

File: frontend/src/components/courses/CourseCard.tsx
Fix image aspect ratio:
```typescript
<div className="relative aspect-video overflow-hidden">
  <img 
    src={course.image_url} 
    alt={course.title}
    className="w-full h-full object-cover"
    loading="lazy"
  />
</div>
```

VALIDATE:
- Test on iPhone SE (smallest screen)
- Test on iPad (tablet)
- Test landscape mode
- No horizontal scrolling

REPORT: "✅ Mobile layout issues fixed"
```

---

### 4. API Rate Limiting Not Working

**Problem:** Users can spam API calls, costing money (Anthropic AI)  
**GLM Task:**

```
TASK: Add API rate limiting

Install:
```bash
pip install django-ratelimit
```

File: backend/config/settings/base.py
Add:
```python
INSTALLED_APPS = [
    # ... existing ...
    'django_ratelimit',
]

RATELIMIT_ENABLE = True
RATELIMIT_USE_CACHE = 'default'
```

File: backend/api/ai_coach/views.py
Add rate limits to AI endpoints:
```python
from django_ratelimit.decorators import ratelimit
from django.utils.decorators import method_decorator

@method_decorator(ratelimit(key='user', rate='10/h', method='POST'), name='dispatch')
class CoachMessageView(APIView):
    """Rate limited to 10 messages per hour per user"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        # Existing code...
        pass

@method_decorator(ratelimit(key='user', rate='15/h', method='POST'), name='dispatch')
class TutorAskView(APIView):
    """Rate limited to 15 questions per hour per user"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        # Existing code...
        pass

@method_decorator(ratelimit(key='user', rate='5/d', method='POST'), name='dispatch')
class AssessmentSubmitView(APIView):
    """Rate limited to 5 assessments per day per user"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        # Existing code...
        pass
```

File: backend/api/courses/views.py
Add rate limits to expensive operations:
```python
@method_decorator(ratelimit(key='user', rate='100/h', method='POST'), name='dispatch')
class CardRevealView(APIView):
    """Rate limited to 100 card reveals per hour"""
    pass

@method_decorator(ratelimit(key='user', rate='50/h', method='POST'), name='dispatch')
class QuizSubmitView(APIView):
    """Rate limited to 50 quiz submissions per hour"""
    pass
```

File: backend/middleware/rate_limit_middleware.py (create)
Add custom rate limit response:
```python
from django.http import JsonResponse

def ratelimit_error(request, exception):
    return JsonResponse({
        'error': 'Rate limit exceeded',
        'detail': 'You have made too many requests. Please try again later.',
        'retry_after': 3600  # seconds
    }, status=429)
```

File: backend/config/urls.py
Add error handler:
```python
handler429 = 'middleware.rate_limit_middleware.ratelimit_error'
```

VALIDATE:
- Try making 11 coach messages in 1 hour (should block)
- Check response is 429 status
- Verify error message is user-friendly

REPORT: "✅ API rate limiting implemented"
```

---

### 5. Email Delivery Failures

**Problem:** Users not receiving emails (verification, notifications)  
**GLM Task:**

```
TASK: Fix email delivery and add fallback

File: backend/config/settings/base.py
Update email settings:
```python
# Email Configuration
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = 'smtp-relay.brevo.com'
EMAIL_PORT = 587
EMAIL_USE_TLS = True
EMAIL_HOST_USER = os.getenv('BREVO_SMTP_USER')
EMAIL_HOST_PASSWORD = os.getenv('BREVO_API_KEY')
DEFAULT_FROM_EMAIL = os.getenv('FROM_EMAIL', 'noreply@eusam.com')
SERVER_EMAIL = DEFAULT_FROM_EMAIL

# Email retry settings
EMAIL_TIMEOUT = 10
EMAIL_MAX_RETRIES = 3
```

File: backend/services/notification_service.py
Add retry logic:
```python
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
import time

def send_email_with_retry(subject, to_email, html_content, max_retries=3):
    """Send email with retry logic"""
    for attempt in range(max_retries):
        try:
            msg = EmailMultiAlternatives(
                subject=subject,
                body=html_content,  # fallback text
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[to_email]
            )
            msg.attach_alternative(html_content, "text/html")
            msg.send(fail_silently=False)
            return True
        except Exception as e:
            if attempt < max_retries - 1:
                time.sleep(2 ** attempt)  # exponential backoff
                continue
            else:
                # Log failure
                import logging
                logger = logging.getLogger(__name__)
                logger.error(f"Email failed after {max_retries} attempts: {e}")
                return False
```

File: backend/tasks/notification_tasks.py
Update deliver_notification job:
```python
@job('default')
def deliver_notification(notification_id: int):
    try:
        notification = Notification.objects.get(id=notification_id)
        
        # Always create in-app notification
        notification.save()
        
        # Try email if user has email notifications enabled
        if notification.user.profile.email_notifications:
            success = send_email_with_retry(
                subject=notification.title,
                to_email=notification.user.email,
                html_content=render_email_template(notification)
            )
            
            if success:
                notification.sent_via_email = True
                notification.save()
            else:
                # Email failed, but in-app notification still works
                pass
                
    except Exception as e:
        # Log error but don't crash
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Notification delivery failed: {e}")
```

File: backend/.env
Add email credentials:
```bash
BREVO_SMTP_USER=your-brevo-smtp-login
BREVO_API_KEY=your-api-key
FROM_EMAIL=noreply@eusam.com
```

VALIDATE:
- Send test email to yourself
- Check spam folder
- Verify email arrives within 30 seconds
- Test with invalid email (should log error, not crash)

REPORT: "✅ Email delivery fixed with retry logic"
```

---

## 🔥 HIGH PRIORITY (Fix Within 48 Hours)

### 6. Memory Leaks in Frontend

**Problem:** Browser memory usage increases over time  
**GLM Task:**

```
TASK: Fix memory leaks in React components

File: frontend/src/hooks/useInterval.ts (create)
Add proper cleanup:
```typescript
import { useEffect, useRef } from 'react'

export function useInterval(callback: () => void, delay: number | null) {
  const savedCallback = useRef(callback)

  useEffect(() => {
    savedCallback.current = callback
  }, [callback])

  useEffect(() => {
    if (delay === null) return

    const id = setInterval(() => savedCallback.current(), delay)
    return () => clearInterval(id)
  }, [delay])
}
```

File: frontend/src/hooks/useWebSocket.ts (if exists)
Add cleanup:
```typescript
import { useEffect, useRef } from 'react'

export function useWebSocket(url: string) {
  const ws = useRef<WebSocket | null>(null)

  useEffect(() => {
    ws.current = new WebSocket(url)

    return () => {
      if (ws.current) {
        ws.current.close()
        ws.current = null
      }
    }
  }, [url])

  return ws.current
}
```

File: frontend/src/components/cards/CardPlayer.tsx
Add cleanup for event listeners:
```typescript
useEffect(() => {
  const handleKeyPress = (e: KeyboardEvent) => {
    if (e.key === 'ArrowRight') nextCard()
    if (e.key === 'ArrowLeft') prevCard()
  }

  window.addEventListener('keydown', handleKeyPress)
  
  // CLEANUP
  return () => {
    window.removeEventListener('keydown', handleKeyPress)
  }
}, [nextCard, prevCard])
```

File: frontend/src/contexts/AuthContext.tsx
Add token refresh cleanup:
```typescript
useEffect(() => {
  const interval = setInterval(() => {
    refreshToken()
  }, 14 * 60 * 1000) // 14 minutes

  // CLEANUP
  return () => clearInterval(interval)
}, [refreshToken])
```

VALIDATE:
- Open Chrome DevTools → Memory
- Take heap snapshot
- Use app for 5 minutes
- Take another snapshot
- Memory should not increase significantly

REPORT: "✅ Memory leaks fixed with proper cleanup"
```

---

### 7. CORS Issues for API Calls

**Problem:** Frontend can't call backend API from different domain  
**GLM Task:**

```
TASK: Fix CORS configuration

File: backend/config/settings/base.py
Update CORS settings:
```python
# CORS Configuration
CORS_ALLOWED_ORIGINS = [
    'http://localhost:3000',
    'http://localhost:5173',
    'https://eusam.com',
    'https://www.eusam.com',
    'https://staging.eusam.com',
]

CORS_ALLOW_CREDENTIALS = True

CORS_ALLOW_HEADERS = [
    'accept',
    'accept-encoding',
    'authorization',
    'content-type',
    'dnt',
    'origin',
    'user-agent',
    'x-csrftoken',
    'x-requested-with',
]

CORS_ALLOW_METHODS = [
    'DELETE',
    'GET',
    'OPTIONS',
    'PATCH',
    'POST',
    'PUT',
]

# Session cookie settings for cross-origin
SESSION_COOKIE_SECURE = True  # HTTPS only
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'None'  # Allow cross-origin

# CSRF settings
CSRF_COOKIE_SECURE = True
CSRF_COOKIE_HTTPONLY = False  # JavaScript needs to read this
CSRF_COOKIE_SAMESITE = 'None'
CSRF_TRUSTED_ORIGINS = [
    'https://eusam.com',
    'https://www.eusam.com',
]
```

File: frontend/src/api/client.ts
Add credentials:
```typescript
import axios from 'axios'

const client = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1',
  withCredentials: true,  // IMPORTANT: Send cookies
  headers: {
    'Content-Type': 'application/json',
  },
})

// Add CSRF token to requests
client.interceptors.request.use((config) => {
  const csrfToken = document.cookie
    .split('; ')
    .find(row => row.startsWith('csrftoken='))
    ?.split('=')[1]
    
  if (csrfToken) {
    config.headers['X-CSRFToken'] = csrfToken
  }
  
  return config
})

export default client
```

VALIDATE:
- Make API call from frontend
- Check Network tab (no CORS errors)
- Verify cookies are sent
- Test login/logout

REPORT: "✅ CORS configuration fixed"
```

---

### 8. Slow Image Loading

**Problem:** Course images load slowly  
**GLM Task:**

```
TASK: Optimize image loading

File: frontend/src/components/courses/CourseCard.tsx
Add progressive image loading:
```typescript
import { useState } from 'react'

export default function CourseCard({ course }) {
  const [imageLoaded, setImageLoaded] = useState(false)
  
  return (
    <div className="relative aspect-video overflow-hidden bg-gray-200">
      {/* Blur placeholder */}
      {!imageLoaded && (
        <div className="absolute inset-0 bg-gradient-to-br from-gray-200 to-gray-300 animate-pulse" />
      )}
      
      {/* Actual image */}
      <img
        src={course.image_url}
        alt={course.title}
        loading="lazy"
        decoding="async"
        className={`w-full h-full object-cover transition-opacity duration-300 ${
          imageLoaded ? 'opacity-100' : 'opacity-0'
        }`}
        onLoad={() => setImageLoaded(true)}
      />
    </div>
  )
}
```

File: backend/api/courses/models.py
Add image processing field:
```python
class Course(TimeStampedModel):
    # ... existing fields ...
    
    # Add thumbnail field
    thumbnail_url = models.URLField(blank=True, help_text="Optimized thumbnail (WebP, 400x225)")
    
    def save(self, *args, **kwargs):
        # If image_url exists but thumbnail doesn't, generate it
        if self.image_url and not self.thumbnail_url:
            # You can add image processing here later
            # For now, use same URL
            self.thumbnail_url = self.image_url
        super().save(*args, **kwargs)
```

File: frontend/src/components/courses/CourseCard.tsx
Use thumbnail for list view:
```typescript
<img
  src={course.thumbnail_url || course.image_url}
  alt={course.title}
  loading="lazy"
  width={400}
  height={225}
  className="w-full h-full object-cover"
/>
```

File: frontend/vite.config.ts
Add image optimization:
```typescript
import imagemin from 'vite-plugin-imagemin'

export default defineConfig({
  plugins: [
    react(),
    imagemin({
      gifsicle: { optimizationLevel: 7 },
      optipng: { optimizationLevel: 7 },
      mozjpeg: { quality: 80 },
      pngquant: { quality: [0.8, 0.9], speed: 4 },
      svgo: { plugins: [{ name: 'removeViewBox', active: false }] },
      webp: { quality: 80 },
    }),
  ],
})
```

VALIDATE:
- Images load progressively
- No layout shift when images load
- Lazy loading works (images only load when scrolled into view)
- Total image size reduced

REPORT: "✅ Image loading optimized"
```

---

### 9. SEO Issues (Not Indexable)

**Problem:** Google can't index your pages  
**GLM Task:**

```
TASK: Add SEO meta tags and sitemap

File: frontend/index.html
Add base meta tags:
```html
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  
  <!-- SEO Meta Tags -->
  <meta name="description" content="E-USAM - Learn AI, Programming, Business and more with gamification, AI coaching, and personalized learning paths." />
  <meta name="keywords" content="online learning, courses, AI tutor, gamification, career development" />
  <meta name="author" content="E-USAM" />
  <meta name="robots" content="index, follow" />
  
  <!-- Open Graph -->
  <meta property="og:title" content="E-USAM - Career & Learning Platform" />
  <meta property="og:description" content="Transform your career with AI-powered learning" />
  <meta property="og:image" content="/og-image.jpg" />
  <meta property="og:url" content="https://eusam.com" />
  <meta property="og:type" content="website" />
  
  <!-- Twitter Card -->
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="E-USAM - Career & Learning Platform" />
  <meta name="twitter:description" content="Transform your career with AI-powered learning" />
  <meta name="twitter:image" content="/og-image.jpg" />
  
  <title>E-USAM - Career & Learning Platform</title>
</head>
<body>
  <div id="root"></div>
  <script type="module" src="/src/main.tsx"></script>
</body>
</html>
```

File: frontend/src/components/SEO.tsx (create)
```typescript
import { Helmet } from 'react-helmet-async'

interface SEOProps {
  title?: string
  description?: string
  image?: string
  url?: string
}

export default function SEO({ title, description, image, url }: SEOProps) {
  const defaultTitle = 'E-USAM - Career & Learning Platform'
  const defaultDescription = 'Transform your career with AI-powered learning'
  const defaultImage = '/og-image.jpg'
  const baseUrl = 'https://eusam.com'

  const seoTitle = title ? `${title} | E-USAM` : defaultTitle
  const seoDescription = description || defaultDescription
  const seoImage = image || defaultImage
  const seoUrl = url ? `${baseUrl}${url}` : baseUrl

  return (
    <Helmet>
      <title>{seoTitle}</title>
      <meta name="description" content={seoDescription} />
      
      <meta property="og:title" content={seoTitle} />
      <meta property="og:description" content={seoDescription} />
      <meta property="og:image" content={seoImage} />
      <meta property="og:url" content={seoUrl} />
      
      <meta name="twitter:title" content={seoTitle} />
      <meta name="twitter:description" content={seoDescription} />
      <meta name="twitter:image" content={seoImage} />
      
      <link rel="canonical" href={seoUrl} />
    </Helmet>
  )
}
```

Install react-helmet:
```bash
cd frontend
npm install react-helmet-async
```

File: frontend/src/App.tsx
Wrap with Helmet provider:
```typescript
import { HelmetProvider } from 'react-helmet-async'

function App() {
  return (
    <HelmetProvider>
      {/* existing app code */}
    </HelmetProvider>
  )
}
```

File: frontend/src/pages/CourseDetail.tsx
Use SEO component:
```typescript
import SEO from '@/components/SEO'

export default function CourseDetail() {
  const { course } = useCourse()
  
  return (
    <>
      <SEO
        title={course.title}
        description={course.description}
        image={course.image_url}
        url={`/courses/${course.slug}`}
      />
      {/* rest of component */}
    </>
  )
}
```

File: backend/api/courses/views.py
Add sitemap:
```python
from django.contrib.sitemaps import Sitemap
from django.urls import reverse

class CourseSitemap(Sitemap):
    changefreq = "daily"
    priority = 0.8

    def items(self):
        return Course.objects.filter(status='published')

    def lastmod(self, obj):
        return obj.updated_at

    def location(self, obj):
        return f'/courses/{obj.slug}'
```

File: backend/config/urls.py
Add sitemap URL:
```python
from django.contrib.sitemaps.views import sitemap
from api.courses.views import CourseSitemap

sitemaps = {
    'courses': CourseSitemap,
}

urlpatterns = [
    # ... existing ...
    path('sitemap.xml', sitemap, {'sitemaps': sitemaps}),
]
```

File: frontend/public/robots.txt (create)
```
User-agent: *
Allow: /
Sitemap: https://eusam.com/sitemap.xml
```

VALIDATE:
- Check view source (meta tags present)
- Test with Google Rich Results Test
- Verify sitemap.xml accessible
- Check robots.txt

REPORT: "✅ SEO meta tags and sitemap added"
```

---

### 10. Broken Links After Deployment

**Problem:** Some internal links return 404  
**GLM Task:**

```
TASK: Fix routing and add 404 fallback

File: frontend/src/App.tsx
Add catch-all route:
```typescript
import NotFound from './pages/NotFound'

<Routes>
  {/* ... existing routes ... */}
  
  {/* Catch-all route for 404 */}
  <Route path="*" element={<NotFound />} />
</Routes>
```

File: frontend/src/pages/NotFound.tsx
Create 404 page:
```typescript
import { Link } from 'react-router-dom'
import { Home, Search } from 'lucide-react'

export default function NotFound() {
  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-50 to-indigo-100">
      <div className="text-center px-4">
        <h1 className="text-9xl font-bold text-blue-600">404</h1>
        <h2 className="text-3xl font-semibold text-gray-800 mt-4">
          Page Not Found
        </h2>
        <p className="text-gray-600 mt-2 mb-8">
          The page you're looking for doesn't exist or has been moved.
        </p>
        
        <div className="flex gap-4 justify-center">
          <Link
            to="/"
            className="flex items-center gap-2 px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition"
          >
            <Home size={20} />
            Go Home
          </Link>
          
          <Link
            to="/catalog"
            className="flex items-center gap-2 px-6 py-3 border border-blue-600 text-blue-600 rounded-lg hover:bg-blue-50 transition"
          >
            <Search size={20} />
            Browse Courses
          </Link>
        </div>
      </div>
    </div>
  )
}
```

File: backend/config/settings/prod.py
Add URL configuration:
```python
# Ensure trailing slash consistency
APPEND_SLASH = True

# URL redirection
PREPEND_WWW = False
```

File: nginx.conf (if using Nginx)
Add fallback to index.html for SPA:
```nginx
location / {
    try_files $uri $uri/ /index.html;
}
```

VALIDATE:
- Visit non-existent page (/asdfasdf)
- Should show 404 page (not blank)
- Click "Go Home" button
- Should navigate to homepage

REPORT: "✅ 404 handling and routing fixed"
```

---

## ⚡ MEDIUM PRIORITY (Fix Within 1 Week)

### 11. Accessibility Issues

**Problem:** Screen readers can't navigate properly  
**GLM Task:**

```
TASK: Add ARIA labels and keyboard navigation

File: frontend/src/components/navigation/Navbar.tsx
Add accessibility:
```typescript
<nav role="navigation" aria-label="Main navigation">
  <button
    aria-label="Toggle menu"
    aria-expanded={isMobileMenuOpen}
    onClick={() => setIsMobileMenuOpen(!isMobileMenuOpen)}
  >
    <Menu />
  </button>
</nav>
```

File: frontend/src/components/courses/CourseCard.tsx
Add proper labeling:
```typescript
<article aria-label={`Course: ${course.title}`}>
  <Link
    to={`/courses/${course.slug}`}
    aria-label={`View details for ${course.title}`}
  >
    <img
      src={course.image_url}
      alt={`${course.title} course thumbnail`}
    />
  </Link>
</article>
```

File: frontend/src/components/cards/CardFlip.tsx
Add keyboard support:
```typescript
<div
  role="button"
  tabIndex={0}
  aria-label="Flip card to reveal content"
  onKeyDown={(e) => {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault()
      handleFlip()
    }
  }}
  onClick={handleFlip}
>
  {/* card content */}
</div>
```

VALIDATE:
- Use keyboard only (Tab, Enter, Space)
- Test with screen reader (NVDA/JAWS)
- Run Lighthouse accessibility audit

REPORT: "✅ Accessibility improvements added"
```

---

### 12. Analytics Tracking Not Working

**Problem:** Can't track user behavior  
**GLM Task:**

```
TASK: Add analytics tracking

File: frontend/src/lib/analytics.ts (create)
```typescript
// Simple privacy-focused analytics
export const analytics = {
  page: (path: string) => {
    // Track page view
    if (window.plausible) {
      window.plausible('pageview', { url: path })
    }
  },
  
  event: (name: string, props?: Record<string, any>) => {
    // Track custom event
    if (window.plausible) {
      window.plausible(name, { props })
    }
  },
  
  // Specific events
  courseEnrolled: (courseId: string, courseTitle: string) => {
    analytics.event('Course Enrolled', { courseId, courseTitle })
  },
  
  cardCompleted: (cardType: string, courseId: string) => {
    analytics.event('Card Completed', { cardType, courseId })
  },
  
  badgeEarned: (badgeId: string, badgeName: string) => {
    analytics.event('Badge Earned', { badgeId, badgeName })
  },
  
  assessmentCompleted: (result: string) => {
    analytics.event('Assessment Completed', { result })
  },
}

// TypeScript declaration
declare global {
  interface Window {
    plausible?: (event: string, options?: any) => void
  }
}
```

File: frontend/index.html
Add Plausible script:
```html
<head>
  <!-- ... other tags ... -->
  
  <!-- Plausible Analytics (privacy-friendly) -->
  <script defer data-domain="eusam.com" src="https://plausible.io/js/script.js"></script>
</head>
```

File: frontend/src/App.tsx
Track page views:
```typescript
import { useEffect } from 'react'
import { useLocation } from 'react-router-dom'
import { analytics } from '@/lib/analytics'

function App() {
  const location = useLocation()
  
  useEffect(() => {
    analytics.page(location.pathname)
  }, [location])
  
  return (
    // ... app code
  )
}
```

File: frontend/src/pages/CourseDetail.tsx
Track enrollments:
```typescript
const handleEnroll = async () => {
  await enrollInCourse(courseId)
  analytics.courseEnrolled(course.id, course.title)
}
```

VALIDATE:
- Visit pages (check Plausible dashboard)
- Complete actions (enroll, complete card)
- Verify events tracked

REPORT: "✅ Analytics tracking added"
```

---

### 13. Payment Processing Issues (If Applicable)

**Problem:** Stripe payments failing or not completing  
**GLM Task:**

```
TASK: Fix payment flow and add webhook handling

File: backend/api/payments/views.py
Add proper error handling:
```python
import stripe
from django.conf import settings
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

stripe.api_key = settings.STRIPE_SECRET_KEY

class CreateCheckoutSessionView(APIView):
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        try:
            course_id = request.data.get('course_id')
            course = Course.objects.get(id=course_id)
            
            # Create checkout session
            session = stripe.checkout.Session.create(
                payment_method_types=['card'],
                line_items=[{
                    'price_data': {
                        'currency': 'usd',
                        'unit_amount': int(course.price * 100),  # cents
                        'product_data': {
                            'name': course.title,
                            'description': course.subtitle,
                            'images': [course.image_url] if course.image_url else [],
                        },
                    },
                    'quantity': 1,
                }],
                mode='payment',
                success_url=f'{settings.FRONTEND_URL}/payment/success?session_id={{CHECKOUT_SESSION_ID}}',
                cancel_url=f'{settings.FRONTEND_URL}/payment/cancel',
                client_reference_id=str(request.user.id),
                metadata={
                    'course_id': str(course.id),
                    'user_id': str(request.user.id),
                },
            )
            
            return Response({'session_id': session.id})
            
        except Course.DoesNotExist:
            return Response(
                {'error': 'Course not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        except stripe.error.StripeError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            return Response(
                {'error': 'Payment initialization failed'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class StripeWebhookView(APIView):
    """Handle Stripe webhooks"""
    permission_classes = []  # No authentication for webhooks
    
    def post(self, request):
        payload = request.body
        sig_header = request.META.get('HTTP_STRIPE_SIGNATURE')
        
        try:
            event = stripe.Webhook.construct_event(
                payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
            )
        except ValueError:
            return Response(status=400)
        except stripe.error.SignatureVerificationError:
            return Response(status=400)
        
        # Handle the event
        if event['type'] == 'checkout.session.completed':
            session = event['data']['object']
            
            # Enroll user in course
            user_id = session['metadata']['user_id']
            course_id = session['metadata']['course_id']
            
            user = User.objects.get(id=user_id)
            course = Course.objects.get(id=course_id)
            
            # Create enrollment
            CourseEnrollment.objects.create(
                user=user,
                course=course,
                status='active',
                payment_status='paid',
                amount_paid=session['amount_total'] / 100  # cents to dollars
            )
            
            # Send confirmation email
            send_enrollment_confirmation_email(user, course)
        
        return Response(status=200)
```

File: backend/config/settings/base.py
Add Stripe settings:
```python
STRIPE_PUBLIC_KEY = os.getenv('STRIPE_PUBLIC_KEY')
STRIPE_SECRET_KEY = os.getenv('STRIPE_SECRET_KEY')
STRIPE_WEBHOOK_SECRET = os.getenv('STRIPE_WEBHOOK_SECRET')
```

File: frontend/src/pages/payment/CheckoutPage.tsx
Add proper error handling:
```typescript
import { loadStripe } from '@stripe/stripe-js'

const stripePromise = loadStripe(import.meta.env.VITE_STRIPE_PUBLIC_KEY)

export default function CheckoutPage() {
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)
  
  const handleCheckout = async (courseId: string) => {
    setLoading(true)
    setError(null)
    
    try {
      const { data } = await api.post('/payments/create-checkout-session', {
        course_id: courseId,
      })
      
      const stripe = await stripePromise
      if (!stripe) throw new Error('Stripe not loaded')
      
      const { error } = await stripe.redirectToCheckout({
        sessionId: data.session_id,
      })
      
      if (error) {
        setError(error.message)
      }
    } catch (err: any) {
      setError(err.response?.data?.error || 'Payment failed')
    } finally {
      setLoading(false)
    }
  }
  
  return (
    <div>
      {error && (
        <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded mb-4">
          {error}
        </div>
      )}
      
      <button
        onClick={() => handleCheckout(courseId)}
        disabled={loading}
        className="..."
      >
        {loading ? 'Processing...' : 'Checkout'}
      </button>
    </div>
  )
}
```

VALIDATE:
- Test payment with test card (4242 4242 4242 4242)
- Verify enrollment created
- Check webhook received
- Test failed payment handling

REPORT: "✅ Payment processing fixed"
```

---

## 📝 LOW PRIORITY (Nice to Have)

### 14. Add Dark Mode

```
TASK: Implement dark mode toggle

File: frontend/src/contexts/ThemeContext.tsx (create)
```typescript
import { createContext, useContext, useEffect, useState } from 'react'

type Theme = 'light' | 'dark'

const ThemeContext = createContext<{
  theme: Theme
  toggleTheme: () => void
}>({
  theme: 'light',
  toggleTheme: () => {},
})

export function ThemeProvider({ children }: { children: React.ReactNode }) {
  const [theme, setTheme] = useState<Theme>(() => {
    const saved = localStorage.getItem('theme')
    return (saved as Theme) || 'light'
  })
  
  useEffect(() => {
    document.documentElement.classList.toggle('dark', theme === 'dark')
    localStorage.setItem('theme', theme)
  }, [theme])
  
  const toggleTheme = () => {
    setTheme(prev => prev === 'light' ? 'dark' : 'light')
  }
  
  return (
    <ThemeContext.Provider value={{ theme, toggleTheme }}>
      {children}
    </ThemeContext.Provider>
  )
}

export const useTheme = () => useContext(ThemeContext)
```

File: frontend/tailwind.config.ts
Enable dark mode:
```typescript
export default {
  darkMode: 'class',
  // ... rest of config
}
```

File: frontend/src/index.css
Add dark mode styles:
```css
@layer base {
  :root {
    --background: 0 0% 100%;
    --foreground: 222.2 84% 4.9%;
  }
  
  .dark {
    --background: 222.2 84% 4.9%;
    --foreground: 210 40% 98%;
  }
}
```

File: frontend/src/components/navigation/Navbar.tsx
Add toggle button:
```typescript
import { Moon, Sun } from 'lucide-react'
import { useTheme } from '@/contexts/ThemeContext'

export default function Navbar() {
  const { theme, toggleTheme } = useTheme()
  
  return (
    <nav>
      {/* ... other nav items ... */}
      
      <button
        onClick={toggleTheme}
        aria-label="Toggle dark mode"
        className="p-2 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-800"
      >
        {theme === 'dark' ? <Sun size={20} /> : <Moon size={20} />}
      </button>
    </nav>
  )
}
```

VALIDATE:
- Toggle works
- Theme persists on reload
- All pages look good in dark mode

REPORT: "✅ Dark mode added"
```

---

### 15. Add PWA Support (Install on Mobile)

```
TASK: Make app installable as PWA

File: frontend/public/manifest.json (create)
```json
{
  "name": "E-USAM - Career & Learning Platform",
  "short_name": "E-USAM",
  "description": "Transform your career with AI-powered learning",
  "start_url": "/",
  "display": "standalone",
  "background_color": "#ffffff",
  "theme_color": "#2563eb",
  "orientation": "portrait",
  "icons": [
    {
      "src": "/icon-192.png",
      "sizes": "192x192",
      "type": "image/png"
    },
    {
      "src": "/icon-512.png",
      "sizes": "512x512",
      "type": "image/png"
    }
  ]
}
```

File: frontend/index.html
Link manifest:
```html
<head>
  <link rel="manifest" href="/manifest.json" />
  <meta name="theme-color" content="#2563eb" />
  <link rel="apple-touch-icon" href="/icon-192.png" />
</head>
```

Install PWA plugin:
```bash
npm install vite-plugin-pwa -D
```

File: frontend/vite.config.ts
Add PWA:
```typescript
import { VitePWA } from 'vite-plugin-pwa'

export default defineConfig({
  plugins: [
    react(),
    VitePWA({
      registerType: 'autoUpdate',
      includeAssets: ['favicon.ico', 'icon-192.png', 'icon-512.png'],
      manifest: {
        name: 'E-USAM',
        short_name: 'E-USAM',
        description: 'Career & Learning Platform',
        theme_color: '#2563eb',
      },
      workbox: {
        globPatterns: ['**/*.{js,css,html,ico,png,svg,woff2}'],
        runtimeCaching: [
          {
            urlPattern: /^https:\/\/api\.eusam\.com\/.*/i,
            handler: 'NetworkFirst',
            options: {
              cacheName: 'api-cache',
              expiration: {
                maxEntries: 50,
                maxAgeSeconds: 300, // 5 minutes
              },
            },
          },
        ],
      },
    }),
  ],
})
```

VALIDATE:
- "Install app" prompt appears on mobile
- Can install to home screen
- Works offline (basic pages)

REPORT: "✅ PWA support added"
```

---

## 🎯 SUMMARY FOR GLM/CLINE

Copy this message to send to GLM/Cline after launch:

```
I need to implement post-launch fixes and optimizations for E-USAM platform that went live today.

WORKING DIRECTORY: M:\E-USAM

PRIORITY LEVELS:
1. CRITICAL (0-24 hours): Tasks 1-5
2. HIGH (24-48 hours): Tasks 6-10
3. MEDIUM (1 week): Tasks 11-13
4. LOW (nice to have): Tasks 14-15

EXECUTION PROTOCOL:
1. Read POST_LAUNCH_FIXES.md
2. Start with CRITICAL tasks (1-5)
3. Execute each task in order
4. Validate after each task
5. Report: "✅ Task [number] complete - [what was done]"
6. Move to HIGH priority after CRITICAL done
7. Stop if any task fails and report error

START WITH: Task 1 (Database query optimization)

Ready to begin. Awaiting "GO" signal.
```

---

## ✅ CHECKLIST FOR YOU

After launching today, monitor these:

**First 24 Hours:**
- [ ] Check Sentry for errors
- [ ] Monitor server load (CPU, RAM)
- [ ] Check API response times
- [ ] Verify emails delivering
- [ ] Test on mobile devices
- [ ] Check user signups working
- [ ] Monitor Anthropic API costs
- [ ] Respond to user issues

**When Issues Appear:**
- [ ] Copy message above to GLM/Cline
- [ ] Reply "GO"
- [ ] Let GLM fix critical issues first
- [ ] Test fixes before approving

**After Critical Fixes:**
- [ ] Continue with HIGH priority
- [ ] Then MEDIUM priority
- [ ] LOW priority when time permits

---

**This document covers 95% of common post-launch issues!**

**Give it to GLM/Cline as soon as issues appear!** 🚀
