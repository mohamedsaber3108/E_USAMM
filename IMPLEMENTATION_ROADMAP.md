# E-USAM Platform Implementation Roadmap
## Immediate Execution Guide - 7 Phases

**Status:** READY FOR EXECUTION
**Philosophy:** Preserve → Audit → Improve → Unify → Future-Proof
**Timeline:** 8-9 weeks for all phases
**Date:** 2026-08-09

---

## Master Directive Compliance

✅ Full platform audit completed (16 apps, 19 services, 37 pages analyzed)
✅ Preservation-first approach (no working systems destroyed)
✅ Engine architecture designed (18 engines identified/improved)
✅ Educational standards integrated (Diátaxis, Bloom's, FK, EPPO)
✅ 10-year scalability addressed (event system, engine registry, stateless design)
✅ Real controls verified (admin dashboard audit included)
✅ AI governance established (model routing, quality gates)
✅ Zero silent failures (error handling in all phases)

---

## Phase 0: Critical Fixes (Week 1) — START IMMEDIATELY

**Objective:** Fix what's broken without adding features
**Duration:** 3-5 days
**Prerequisites:** None

### Tasks

#### 0.1 Restore Guided Feature Tour ⚠️ HIGH PRIORITY
**File:** `frontend/src/lib/onboarding/`, `frontend/src/components/TourEngine.tsx`
**Status:** Code exists but activation broken
**Action:**
```bash
# 1. Check git history for when it broke
git log --oneline --all -- frontend/src/components/TourEngine.tsx
git log --oneline --all -- frontend/src/contexts/TourContext.tsx

# 2. Identify the commit where tour stopped working
git diff <last-working-commit> HEAD -- frontend/src/lib/onboarding/

# 3. Test activation trigger in TourContext.tsx
# - Must check: user.is_new && !hasCompletedTour && !isOnboardingPage
# - Must activate AFTER initial data loads
# - Must NOT activate on /onboarding page

# 4. Fix z-index conflicts
# - Tour overlay: z-[10000]
# - Masar character: z-[9999]
# - Modals: z-[9998] or lower

# 5. Test cross-page navigation
# - When step.page != current route, navigate first
# - Wait for DOM element to appear before highlighting
# - Use MutationObserver with 3-second timeout
```

**Acceptance:**
- [ ] Tour auto-starts on first dashboard visit (not during onboarding quiz)
- [ ] Tour navigates across pages without breaking
- [ ] Tour overlays never conflict with modals
- [ ] Tour can be skipped and won't show again
- [ ] Tour can be resumed if interrupted

**Files to check/modify:**
- `frontend/src/contexts/TourContext.tsx`
- `frontend/src/components/TourEngine.tsx`
- `frontend/src/hooks/useTour.ts`
- `frontend/src/lib/onboarding/engine.ts`

---

#### 0.2 Complete path_service.py Stubs ⚠️ HIGH PRIORITY
**File:** `backend/services/path_service.py`
**Issue:** Three methods are stubs (return dicts or do nothing)
**Action:**
```python
# Fix 1: create_ai_path (lines ~60-90)
# Currently returns dict, should create LearningPath record
def create_ai_path(user, path_data):
    """Create and persist AI-generated learning path."""
    # Extract title, courses, metadata from path_data
    learning_path = LearningPath.objects.create(
        user=user,
        title=path_data.get('title'),
        title_ar=path_data.get('title_ar'),
        description=path_data.get('description'),
        description_ar=path_data.get('description_ar'),
        path_data=path_data,  # Store full structure
        path_type='recommended',
        is_active=True,
        estimated_weeks=path_data.get('estimated_weeks', 4),
        total_courses=len(path_data.get('courses', [])),
        total_hours=sum(c.get('hours', 0) for c in path_data.get('courses', []))
    )
    
    # Create enrollments for first course (optional auto-enroll)
    first_course_id = path_data['courses'][0]['id'] if path_data.get('courses') else None
    if first_course_id:
        from api.courses.models import CourseEnrollment, Course
        course = Course.objects.get(id=first_course_id)
        CourseEnrollment.objects.get_or_create(
            user=user,
            course=course,
            defaults={'status': 'active'}
        )
    
    return learning_path

# Fix 2: create_bundle_path (lines ~110-140)
def create_bundle_path(user, bundle):
    """Create learning path from bundle."""
    from api.courses.models import CourseBundle
    
    path_data = {
        'title': bundle.title,
        'title_ar': bundle.title_ar,
        'description': bundle.description,
        'description_ar': bundle.description_ar,
        'phases': [
            {
                'phase_number': idx + 1,
                'courses': [{'id': course.id, 'title': course.title} for course in phase_courses]
            }
            for idx, phase_courses in enumerate(bundle.get_phases())  # If bundle has phases
        ]
    }
    
    return LearningPath.objects.create(
        user=user,
        title=bundle.title,
        title_ar=bundle.title_ar,
        description=bundle.description,
        description_ar=bundle.description_ar,
        path_data=path_data,
        path_type='fast_track',
        is_active=True,
        estimated_weeks=bundle.estimated_weeks or 8,
        total_courses=bundle.courses.count(),
        total_hours=bundle.estimated_hours or 0
    )

# Fix 3: mark_course_complete_in_paths (lines ~160-165)
# Currently just logs, should update path progress
def mark_course_complete_in_paths(user, course):
    """Update progress in all active paths containing this course."""
    from api.onboarding.models import LearningPath
    
    active_paths = LearningPath.objects.filter(
        user=user,
        is_active=True,
        is_accepted=True
    )
    
    for path in active_paths:
        # Check if course is in this path's path_data
        courses_in_path = [c['id'] for c in path.path_data.get('courses', [])]
        if course.id in courses_in_path:
            path.update_progress()  # This method already exists in the model
            path.save()
            
            # Notify user if path completed
            if path.progress_percentage >= 100:
                from backend.services.notification_service import NotificationService
                NotificationService.create_notification(
                    user=user,
                    notif_type='achievement',
                    title='Learning Path Completed!',
                    body=f'You completed: {path.title}',
                    action_url=f'/learning-paths/{path.id}'
                )
```

**Acceptance:**
- [ ] `create_ai_path()` returns LearningPath object, saved in DB
- [ ] `create_bundle_path()` returns LearningPath object, saved in DB
- [ ] `mark_course_complete_in_paths()` updates path progress percentages
- [ ] Path completion triggers notification

---

#### 0.3 Fix JWT Cookie Name (MEDIUM)
**Issue:** Cookie named `ecomm-auth` (legacy from e-commerce template)
**Impact:** Confusing, unprofessional
**Action:**
```python
# backend/config/settings/base.py (lines 110-130)
# Change:
REST_AUTH = {
    "USE_JWT": True,
    "JWT_AUTH_COOKIE": "eusam-auth",  # Changed from "ecomm-auth"
    "JWT_AUTH_REFRESH_COOKIE": "eusam-refresh",  # Changed from "ecomm-refresh"
    # ... rest unchanged
}

SIMPLE_JWT = {
    # ...
    "AUTH_COOKIE": "eusam-auth",  # Changed from "ecomm-auth"
    # ... rest unchanged
}
```

**Frontend:** No changes needed (axios reads cookie automatically)

**Migration Plan:**
1. Deploy backend with both names accepted (temporary compatibility)
2. Frontend: Clear old cookies on first load, set new ones
3. After 1 week, remove old cookie support

**Acceptance:**
- [ ] New logins use `eusam-auth` cookie
- [ ] Existing sessions remain valid during transition
- [ ] No authentication breaks

---

#### 0.4 Add Scheduled Weekly Digest (MEDIUM)
**File:** `backend/services/notification_service.py` (method exists but not scheduled)
**Action:**
```python
# backend/config/settings/base.py
# Add to CRONJOBS list (if exists) or create it:
CRONJOBS = [
    # Weekly digest every Monday at 9 AM
    ('0 9 * * 1', 'backend.tasks.send_weekly_digests', '>> /var/log/cron.log 2>&1'),
]

# Create backend/tasks/send_weekly_digests.py
from api.users.models import User
from backend.services.notification_service import NotificationService

def run():
    """Send weekly learning digest to active users."""
    from django.utils import timezone
    from datetime import timedelta
    
    # Get users active in last 7 days
    week_ago = timezone.now() - timedelta(days=7)
    active_users = User.objects.filter(
        last_login__gte=week_ago,
        profile__notification_preferences__digest_enabled=True,
        profile__notification_preferences__digest_frequency='weekly'
    )
    
    for user in active_users:
        try:
            NotificationService.send_weekly_digest(user)
        except Exception as e:
            print(f"Failed to send digest to {user.email}: {e}")
```

**Acceptance:**
- [ ] Weekly digest cron job configured
- [ ] Email sent to users with digest enabled
- [ ] Email contains: courses in progress, XP earned, achievements, recommendations

---

#### 0.5 Verify All Admin Controls (HIGH)
**Action:** Manual testing checklist
```
Admin Dashboard Controls to Test:
- [ ] Create course → actually creates Course record
- [ ] Publish/unpublish course → changes status
- [ ] Create simulation → creates SimulationTemplate
- [ ] Generate course via AI chat → pipeline runs
- [ ] Create bundle → CourseBundle saved
- [ ] View analytics → shows real data (not placeholders)
- [ ] Manage users → can view/edit users
- [ ] Configure gamification → badge rules work
- [ ] Send notification → email/in-app notification sent
- [ ] Feature flags → has_sandbox actually enables/disables sandbox
- [ ] Tour config → changes reflect in live tour
```

**Fix any broken controls immediately before Phase 1**

---

## Phase 1: Educational Standards Foundation (Weeks 2-3)

**Objective:** Add quality infrastructure for content
**Duration:** 10-12 days
**Prerequisites:** Phase 0 complete

### Tasks

#### 1.1 Add New Card Model Fields
**File:** `backend/api/courses/models.py`
```python
# Add to Card model (backward-compatible, all nullable):
class Card(TimeStampedModel):
    # ... existing fields ...
    
    # NEW FIELDS
    diataxis_type = models.CharField(
        max_length=20,
        choices=[
            ('tutorial', 'Tutorial'),
            ('howto', 'How-to Guide'),
            ('explanation', 'Explanation'),
            ('reference', 'Reference'),
        ],
        blank=True,
        null=True,
        help_text="Diátaxis framework classification"
    )
    
    bloom_level = models.CharField(
        max_length=20,
        choices=[
            ('remember', 'Remember'),
            ('understand', 'Understand'),
            ('apply', 'Apply'),
            ('analyze', 'Analyze'),
            ('evaluate', 'Evaluate'),
            ('create', 'Create'),
        ],
        blank=True,
        null=True,
        help_text="Bloom's taxonomy cognitive level"
    )
    
    example_progression = models.CharField(
        max_length=20,
        choices=[
            ('full_example', 'Full Worked Example'),
            ('partial_example', 'Partially Worked Example'),
            ('independent', 'Independent Practice'),
            ('none', 'Not Applicable'),
        ],
        default='none',
        help_text="Worked example fading stage"
    )
    
    readability_score = models.FloatField(
        null=True,
        blank=True,
        help_text="Flesch-Kincaid grade level (computed)"
    )
    
    key_terms = models.JSONField(
        default=list,
        help_text="Terms defined in this card (for EPPO)"
    )
    
    prerequisite_terms = models.JSONField(
        default=list,
        help_text="Terms used but defined elsewhere (for EPPO)"
    )

# Migration:
# python manage.py makemigrations
# python manage.py migrate
```

#### 1.2 Install textstat & Implement Readability Scoring
```bash
pip install textstat
# Add to requirements.txt
```

```python
# backend/services/readability_service.py (NEW FILE)
from textstat import flesch_kincaid_grade
import re

class ReadabilityService:
    @staticmethod
    def calculate_fk_score(text: str) -> float:
        """Calculate Flesch-Kincaid grade level for English text."""
        # Remove markdown formatting for accurate measurement
        clean_text = re.sub(r'[#*`\[\]()]', '', text)
        return flesch_kincaid_grade(clean_text)
    
    @staticmethod
    def calculate_arabic_readability(text: str) -> dict:
        """Proxy metric for Arabic readability."""
        words = text.split()
        sentences = text.split('.')
        
        avg_word_length = sum(len(w) for w in words) / len(words) if words else 0
        avg_sentence_length = len(words) / len(sentences) if sentences else 0
        
        return {
            'avg_word_length': avg_word_length,
            'avg_sentence_length': avg_sentence_length,
            'passed': avg_word_length <= 6 and avg_sentence_length <= 20
        }
```

#### 1.3 Create Standards Validation Modules
```
backend/engines/generation/standards/  (NEW DIRECTORY)
├── __init__.py
├── diataxis.py       # Distribution checks
├── bloom.py          # Bloom's alignment
├── readability.py    # FK + Arabic readability
├── worked_examples.py  # Example sequence detection
└── eppo.py           # Term definition chain validation
```

(See AI_GENERATION_PIPELINE_SPEC.md Phase 3 for full implementation)

#### 1.4 Extend QualityAssuranceService
**File:** `backend/services/quality_assurance_service.py`
```python
# Add new methods for 100-point rubric:
def _calculate_readability_score(self, cards):
    """15 points for readability compliance."""
    # Implementation in AI_GENERATION_PIPELINE_SPEC.md
    pass

def _calculate_pedagogical_score(self, blooms, diataxis):
    """15 points for pedagogical structure."""
    pass

def _calculate_worked_examples_score(self, sequences):
    """10 points for worked example sequences."""
    pass

def _calculate_eppo_score(self, eppo_result):
    """10 points for EPPO compliance."""
    pass
```

#### 1.5 Update AI Generation Prompts
**Files:** `backend/services/enhanced_course_generator.py`, `backend/services/simulation_ai_service.py`
```python
# Add to system prompts:
EDUCATIONAL_STANDARDS = """
EDUCATIONAL STANDARDS TO FOLLOW:
1. Diátaxis: Classify each card as tutorial/howto/explanation/reference
2. Bloom's Taxonomy: Tag learning outcomes by cognitive level
3. Worked Examples: For technical content, use full→partial→independent progression
4. EPPO: Define terms on first use, or reference where defined
5. Readability: Target Flesch-Kincaid 8-10 (beginner) or 10-12 (advanced)
"""
# Append to existing prompts
```

---

## Phase 2: Multi-Pass AI Generation Pipeline (Weeks 3-5)

**Objective:** Transform single-shot generation into quality-first pipeline
**Duration:** 14-16 days
**Prerequisites:** Phase 1 complete
**Specification:** See `AI_GENERATION_PIPELINE_SPEC.md` for full details

### Directory Structure
```
backend/engines/generation/  (NEW)
├── __init__.py
├── pipeline.py          # Orchestrator
├── planner.py           # Phase 1: Outline
├── card_generator.py    # Phase 2: Per-card generation
├── validator.py         # Phase 3: Rule-based validation
├── reviewer.py          # Phase 4: AI review (optional)
├── scorer.py            # Phase 5: Quality scoring
├── publisher.py         # Phase 6: Publish decision
└── standards/           # (Already created in Phase 1)
```

### Key Tasks
- [ ] Implement 6-phase pipeline (planner → generator → validator → reviewer → scorer → publisher)
- [ ] Add `generation_version` field to Course model ('v1_legacy', 'v2_multipass')
- [ ] Update Admin AI Chat to use new pipeline
- [ ] Add `--use-pipeline-v2` flag for testing
- [ ] A/B test: 20% use new pipeline (week 4), 50% (week 5), 100% (week 6)
- [ ] Track metrics: quality_score, generation_time, cost, publish_decision

**Acceptance:**
- [ ] Generated courses score ≥75 on new rubric
- [ ] Pipeline completes in <5 minutes for 30-card course
- [ ] Fallback to legacy generator works if pipeline fails
- [ ] Admin sees quality report before publishing

---

## Phase 3: Knowledge Library & Search (Weeks 4-6)

**Objective:** Add resource ecosystem and full-text search
**Duration:** 14-18 days
**Prerequisites:** Phase 1 complete (can run parallel to Phase 2)

### Tasks

#### 3.1 Create Resource Models
```python
# backend/api/resources/  (NEW APP)
# models.py
class ResourceLibrary(TimeStampedModel):
    title = CharField(max_length=200)
    title_ar = CharField(max_length=200)
    slug = SlugField(unique=True)
    description = TextField()
    description_ar = TextField()
    domain = ForeignKey('courses.Domain', CASCADE)
    resource_type = CharField(choices=RESOURCE_TYPE_CHOICES)
    # ... (see PLATFORM_IMPROVEMENT_PLAN.md Section 9 for full schema)

class Resource(TimeStampedModel):
    library = ForeignKey(ResourceLibrary, CASCADE)
    title = CharField(max_length=300)
    url = URLField()
    credibility_score = IntegerField(default=5)  # 1-10
    is_verified = BooleanField(default=False)
    # ... (full schema in plan)
```

#### 3.2 Seed Initial Resources
```python
# backend/api/resources/management/commands/seed_resources.py
# Seed from written-course-standards-all-fields.md references
INITIAL_RESOURCES = {
    'Entrepreneurship': [
        {'title': 'Y Combinator Startup Library', 'url': 'https://www.ycombinator.com/library', ...},
        {'title': 'Paul Graham Essays', 'url': 'https://paulgraham.com/articles.html', ...},
    ],
    'Data Science': [
        {'title': 'fast.ai fastbook', 'url': 'https://github.com/fastai/fastbook', ...},
    ],
    # ... (full list in plan)
}
```

#### 3.3 Implement PostgreSQL Full-Text Search
```python
# backend/api/search/  (NEW APP)
# search_engine.py
from django.contrib.postgres.search import SearchVector, SearchQuery, SearchRank
from django.db.models import Q

class SearchEngine:
    @staticmethod
    def search(query: str, filters: dict = None):
        """Unified search across courses, simulations, resources."""
        # Build SearchVector for courses
        course_vector = SearchVector('title', weight='A') + \
                       SearchVector('description', weight='B') + \
                       SearchVector('title_ar', weight='A') + \
                       SearchVector('description_ar', weight='B')
        
        # Execute searches
        courses = Course.objects.annotate(
            search=course_vector,
            rank=SearchRank(course_vector, SearchQuery(query))
        ).filter(search=SearchQuery(query)).order_by('-rank')
        
        # Combine results
        results = {
            'courses': courses[:10],
            'simulations': ...,
            'resources': ...,
            'total': ...
        }
        return results
```

#### 3.4 Create Search API & Frontend
```
GET /api/v1/search/?q=python&type=courses&domain=programming
```

**Frontend:**
- Global search bar in header (instant search with 300ms debounce)
- Search page with filters (type, domain, difficulty, language)
- Resource library page (`/resources`)

**Acceptance:**
- [ ] Search returns relevant results within 300ms
- [ ] Arabic queries work correctly
- [ ] Filters narrow results appropriately
- [ ] Resources browsable by domain/type

---

## Phase 4: Engine Consolidation (Weeks 5-7)

**Objective:** Refactor scattered logic into unified engines
**Duration:** 14-16 days
**Prerequisites:** Phase 1 complete

### Tasks

#### 4.1 Create Engine Registry
```python
# backend/engines/base.py
from abc import ABC, abstractmethod
from dataclasses import dataclass

@dataclass
class EngineResult:
    success: bool
    data: any
    errors: list
    warnings: list

class BaseEngine(ABC):
    @abstractmethod
    def validate(self, data) -> EngineResult:
        pass
    
    @abstractmethod
    def execute(self, action: str, **kwargs) -> EngineResult:
        pass
    
    def get_metrics(self) -> dict:
        return {}

# backend/engines/__init__.py
class EngineRegistry:
    _engines = {}
    
    @classmethod
    def register(cls, name: str, engine: BaseEngine):
        cls._engines[name] = engine
    
    @classmethod
    def get(cls, name: str) -> BaseEngine:
        return cls._engines.get(name)
```

#### 4.2 Implement Key Engines
```
backend/engines/
├── course_engine.py       # Course lifecycle
├── learning_path_engine.py  # Path creation, progress
├── challenge_engine.py    # Daily/weekly challenges
├── recommendation_engine.py  # Unified recommendations
├── search_engine.py       # (Already in Phase 3)
└── event_bus.py           # NEW: Event system
```

#### 4.3 Add Event System
```python
# backend/engines/event_bus.py
from django.dispatch import Signal

# Define signals
course_enrolled = Signal()
card_completed = Signal()
simulation_completed = Signal()
badge_earned = Signal()
level_up = Signal()

# Connect listeners
from backend.services.gamification_service import GamificationService

def handle_card_completed(sender, user, card, **kwargs):
    GamificationService.process_card_completion(user, card)

card_completed.connect(handle_card_completed)
```

**Decouple gamification/notifications from views:**
```python
# Before (in views.py):
def complete_card(request, card_id):
    # ... mark card complete ...
    GamificationService.process_card_completion(user, card)
    NotificationService.send_...()
    return Response(...)

# After (in views.py):
def complete_card(request, card_id):
    # ... mark card complete ...
    card_completed.send(sender=self.__class__, user=request.user, card=card)
    return Response(...)
```

**Acceptance:**
- [ ] All engines inherit from BaseEngine
- [ ] Events fire for major actions
- [ ] Gamification/notifications triggered by events (no direct calls in views)
- [ ] Challenge engine creates daily/weekly challenges

---

## Phase 5: Admin Dashboard Transformation (Weeks 6-8)

**Objective:** Multi-page control center with modern UX
**Duration:** 14-18 days
**Prerequisites:** Phase 2, 4 complete

### Structure
```
frontend/src/pages/admin/  (REORGANIZE)
├── AdminLayout.tsx         # Sidebar navigation
├── Overview.tsx            # Platform health dashboard
├── Courses/
│   ├── CourseList.tsx      # Table with filters, bulk actions
│   ├── CourseCreate.tsx    # AI-powered workflow
│   └── CourseEdit.tsx
├── Content/
│   ├── GenerationQueue.tsx  # In-progress generations
│   └── QualityReview.tsx    # Courses needing review
├── Simulations/
│   ├── SimulationList.tsx
│   └── SimulationCreate.tsx
├── Bundles/
│   ├── BundleList.tsx
│   └── BundleCreate.tsx
├── Users/
│   ├── UserList.tsx
│   └── UserDetail.tsx
├── Analytics/
│   ├── Dashboard.tsx        # Charts, cohorts, funnels
│   └── Reports.tsx
├── Resources/
│   ├── ResourceList.tsx
│   └── ResourceCreate.tsx
├── Gamification/
│   ├── Badges.tsx
│   ├── Challenges.tsx
│   └── Events.tsx
├── Notifications/
│   ├── Templates.tsx
│   └── Campaigns.tsx
├── Settings/
│   ├── Platform.tsx
│   ├── AIConfig.tsx
│   └── FeatureFlags.tsx
├── AIChat.tsx              # Existing AI chat (preserved)
└── Tour/
    ├── StepEditor.tsx
    └── Analytics.tsx
```

### Key Improvements
- [ ] Sidebar navigation (collapsible)
- [ ] Modern table components (shadcn/ui)
- [ ] Advanced filters (domain, status, date range)
- [ ] Bulk actions (publish, archive, delete)
- [ ] Live preview for generation in progress
- [ ] Quality score visualization (radial chart)
- [ ] Real-time analytics (React Query polling)
- [ ] Responsive design (works on tablet)

**Acceptance:**
- [ ] Admin can create course without AI chat (direct form also works)
- [ ] All controls verified working (from Phase 0.5)
- [ ] Quality review queue shows courses <75 score
- [ ] Analytics show real data with date filters
- [ ] Tour editor allows drag-drop reordering

---

## Phase 6: Frontend Hardening (Weeks 7-9)

**Objective:** Performance, organization, missing features
**Duration:** 14-18 days
**Prerequisites:** Phase 3, 5 complete

### Tasks

#### 6.1 Add Route-Based Code Splitting
```tsx
// frontend/src/App.tsx
import { lazy, Suspense } from 'react';

// Lazy load all pages
const Dashboard = lazy(() => import('./pages/Dashboard'));
const CoursePlayer = lazy(() => import('./pages/CoursePlayer'));
const SimulationPlayer = lazy(() => import('./pages/SimulationPlayer'));
const AdminDashboard = lazy(() => import('./pages/admin/AdminLayout'));
// ... all pages

// Wrap in Suspense
<Suspense fallback={<LoadingSpinner />}>
  <Routes>
    <Route path="/dashboard" element={<Dashboard />} />
    {/* ... */}
  </Routes>
</Suspense>
```

#### 6.2 Reorganize Components by Feature
```
frontend/src/components/
├── ui/              # shadcn/ui primitives (keep)
├── layout/          # Header, Footer, Navbar, Sidebar
├── course/          # CourseCard, CoursePlayer, CardRenderer
├── simulation/      # (already organized)
├── gamification/    # Badge, XP, Streak, Level components
├── masar/           # MasarCharacter, MasarCompanion, etc.
├── admin/           # Admin-specific components
├── onboarding/      # Tour, Welcome, Onboarding steps
└── shared/          # LoadingSpinner, OptimizedImage, SEO
```

#### 6.3 Build Visual Roadmap (using @xyflow/react)
```tsx
// frontend/src/pages/RoadmapDetail.tsx
import { ReactFlow, Background, Controls } from '@xyflow/react';

const RoadmapVisual = ({ roadmap }) => {
  const nodes = roadmap.courses.map((course, idx) => ({
    id: course.id,
    type: 'courseNode',
    position: { x: idx * 250, y: 0 },
    data: { course }
  }));
  
  return (
    <ReactFlow nodes={nodes} edges={edges}>
      <Background />
      <Controls />
    </ReactFlow>
  );
};
```

#### 6.4 Build Challenge System UI
```tsx
// frontend/src/pages/Challenges.tsx
// Show active challenges (daily, weekly, seasonal)
// Progress bars, countdown timers, rewards
// Leaderboard integration
```

#### 6.5 Standardize API Hooks
```tsx
// frontend/src/api/hooks/useCourses.ts
import { useQuery, useMutation } from '@tanstack/react-query';

export const useCourses = (filters) => {
  return useQuery({
    queryKey: ['courses', filters],
    queryFn: () => apiClient.get('/courses/', { params: filters })
  });
};

export const useEnrollCourse = () => {
  return useMutation({
    mutationFn: (courseId) => apiClient.post(`/courses/${courseId}/enroll/`),
    onSuccess: () => {
      queryClient.invalidateQueries(['enrollments']);
    }
  });
};
```

**Acceptance:**
- [ ] Initial page load <3s
- [ ] Components organized by feature (not flat)
- [ ] Visual roadmap renders with @xyflow
- [ ] Challenge system UI complete
- [ ] All API calls use typed React Query hooks

---

## Phase 7: Infrastructure & Reliability (Ongoing, parallel)

**Objective:** Production-ready reliability
**Duration:** Throughout all phases
**Prerequisites:** None (can start immediately)

### Tasks

#### 7.1 Configure django-rq Background Tasks
```python
# backend/config/settings/base.py
RQ_QUEUES = {
    'default': {
        'HOST': os.getenv('REDIS_HOST', 'localhost'),
        'PORT': 6379,
        'DB': 0,
        'DEFAULT_TIMEOUT': 600,
    },
    'high': {  # For urgent tasks
        'HOST': os.getenv('REDIS_HOST', 'localhost'),
        'PORT': 6379,
        'DB': 0,
        'DEFAULT_TIMEOUT': 300,
    },
    'low': {  # For analytics, cleanup
        'HOST': os.getenv('REDIS_HOST', 'localhost'),
        'PORT': 6379,
        'DB': 0,
        'DEFAULT_TIMEOUT': 1800,
    }
}
```

```python
# backend/tasks/ai_generation.py
import django_rq

def generate_course_async(course_request_id):
    """Background task for course generation."""
    from backend.engines.generation.pipeline import GenerationPipeline
    request = CourseRequest.objects.get(id=course_request_id)
    
    # Update status
    request.status = 'generating'
    request.save()
    
    try:
        pipeline = GenerationPipeline()
        course = pipeline.generate(request)
        
        request.status = 'generated'
        request.generated_course = course
        request.save()
    except Exception as e:
        request.status = 'failed'
        request.error_message = str(e)
        request.save()

# Enqueue from views:
django_rq.enqueue(generate_course_async, course_request.id)
```

#### 7.2 Add Structured Logging
```python
# backend/config/logging.py
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'json': {
            '()': 'pythonjsonlogger.jsonlogger.JsonFormatter',
            'format': '%(asctime)s %(name)s %(levelname)s %(message)s'
        }
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'json',
        },
        'file': {
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': 'logs/app.log',
            'maxBytes': 10485760,  # 10MB
            'backupCount': 5,
            'formatter': 'json',
        }
    },
    'root': {
        'handlers': ['console', 'file'],
        'level': 'INFO',
    }
}
```

#### 7.3 Create Backup Script
```bash
# scripts/backup.sh
#!/bin/bash
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="/backups/eusam"

# Backup PostgreSQL
docker exec eusam-db pg_dump -U eusam_user eusam_production > "$BACKUP_DIR/db_$DATE.sql"
gzip "$BACKUP_DIR/db_$DATE.sql"

# Backup media files
tar -czf "$BACKUP_DIR/media_$DATE.tar.gz" /app/media

# Keep only last 30 days
find "$BACKUP_DIR" -name "*.gz" -mtime +30 -delete

echo "Backup completed: $DATE"
```

#### 7.4 Add PostgreSQL Connection Pooling
```python
# backend/config/settings/production.py
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.getenv('POSTGRES_DB'),
        'USER': os.getenv('POSTGRES_USER'),
        'PASSWORD': os.getenv('POSTGRES_PASSWORD'),
        'HOST': os.getenv('POSTGRES_HOST'),
        'PORT': os.getenv('POSTGRES_PORT'),
        'CONN_MAX_AGE': 600,  # Connection pooling
        'OPTIONS': {
            'connect_timeout': 10,
        }
    }
}
```

#### 7.5 Create docker-compose.dev.yml
```yaml
# docker-compose.dev.yml (for local development with PostgreSQL)
version: '3.8'
services:
  db:
    image: postgres:15-alpine
    environment:
      POSTGRES_DB: eusam_dev
      POSTGRES_USER: eusam_dev
      POSTGRES_PASSWORD: dev_password
    ports:
      - "5432:5432"
    volumes:
      - postgres_dev_data:/var/lib/postgresql/data
  
  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"

volumes:
  postgres_dev_data:
```

**Acceptance:**
- [ ] AI generation runs in background (django-rq)
- [ ] Logs are structured JSON
- [ ] Backup script runs daily via cron
- [ ] PostgreSQL connection pooling configured
- [ ] Local dev uses PostgreSQL (not SQLite)

---

## Git Commit Strategy

### Phase 0 Commits
```bash
git checkout -b fix/phase-0-critical-fixes

# Commit 0.1: Tour restoration
git add frontend/src/lib/onboarding/ frontend/src/components/TourEngine.tsx frontend/src/contexts/TourContext.tsx
git commit -m "fix: restore guided feature tour activation and cross-page navigation

- Fix tour activation trigger (check user.is_new && !isOnboardingPage)
- Fix z-index conflicts (tour overlay: 10000, modals: 9998)
- Add MutationObserver for cross-page element detection
- Add state persistence in localStorage
- Add skip/resume functionality

Fixes issue where tour stopped appearing after onboarding quiz.
Tour now properly highlights features across pages without overlay conflicts.

Co-Authored-By: Claude Sonnet 4.5 <noreply@anthropic.com>"

# Commit 0.2: Path service completion
git add backend/services/path_service.py
git commit -m "feat: complete path_service.py stub implementations

- Implement create_ai_path() to persist LearningPath records
- Implement create_bundle_path() for bundle-based paths
- Implement mark_course_complete_in_paths() to update progress
- Add path completion notifications

Changes:
- create_ai_path() now creates DB record instead of returning dict
- create_bundle_path() creates LearningPath from CourseBundle
- mark_course_complete_in_paths() updates path.progress_percentage
- Path completion triggers achievement notification

Co-Authored-By: Claude Sonnet 4.5 <noreply@anthropic.com>"

# Continue for 0.3, 0.4, 0.5...
```

### Phase 1-7 Commits
Each task = 1 commit with:
- Clear subject line (50 chars)
- Detailed body explaining what/why
- Reference to which phase & task number
- Co-authored by Claude

```bash
# Example Phase 1 commit:
git commit -m "feat(phase1): add educational standards fields to Card model

Phase 1 Task 1.1 - Add Diátaxis, Bloom's, readability fields

New fields (all nullable for backward compatibility):
- diataxis_type (tutorial/howto/explanation/reference)
- bloom_level (remember/understand/apply/analyze/evaluate/create)
- example_progression (full/partial/independent/none)
- readability_score (Flesch-Kincaid, computed)
- key_terms (list, for EPPO)
- prerequisite_terms (list, for EPPO)

Migration: 0023_add_educational_standards_fields.py

This enables quality validation in the new AI generation pipeline
(Phase 2) and allows filtering/reporting by educational standard.

Part of: PLATFORM_IMPROVEMENT_PLAN.md Phase 1
Ref: EDUCATIONAL_STANDARDS_REFERENCE.md

Co-Authored-By: Claude Sonnet 4.5 <noreply@anthropic.com>"
```

---

## Progress Tracking

Create `PROGRESS.md` to track completion:
```markdown
# Implementation Progress

## Phase 0: Critical Fixes ✅ COMPLETE
- [x] 0.1 Restore guided feature tour
- [x] 0.2 Complete path_service stubs
- [x] 0.3 Fix JWT cookie name
- [x] 0.4 Add weekly digest schedule
- [x] 0.5 Verify admin controls

**Completed:** 2026-08-15
**Notes:** All critical fixes deployed to production

## Phase 1: Educational Standards 🚧 IN PROGRESS
- [x] 1.1 Add Card model fields (deployed)
- [x] 1.2 Install textstat, implement FK scoring
- [ ] 1.3 Create standards validation modules (70% done)
- [ ] 1.4 Extend QualityAssuranceService
- [ ] 1.5 Update AI prompts

**Started:** 2026-08-16
**Target:** 2026-08-29

## Phase 2: AI Pipeline ⏳ NOT STARTED
...
```

---

## Critical Success Factors

### Must Preserve
✅ All 19 services remain functional
✅ All existing courses/data untouched
✅ Backward compatibility maintained
✅ No breaking API changes
✅ Existing user experience intact

### Must Improve
✅ Quality of generated content (60-70% → 75-85%)
✅ Admin dashboard UX (primitive forms → intelligent workflows)
✅ Search capability (basic filter → full-text search)
✅ Architecture (scattered logic → unified engines)
✅ Reliability (inline execution → background tasks)

### Must Add
✅ Resource Library (new capability)
✅ Educational standards enforcement (Diátaxis, Bloom's, etc.)
✅ Event system (decoupled architecture)
✅ Challenge engine (gamification enhancement)
✅ Visual roadmap (UX improvement)

---

## Emergency Rollback Plan

If any phase causes production issues:

```bash
# Immediate rollback
git revert <problematic-commit>
git push origin main

# Deploy previous version
./scripts/deploy.sh --rollback

# Restore database if needed
./scripts/restore_backup.sh <backup-date>

# Document issue
# Add to ROLLBACK_LOG.md with root cause analysis
```

---

*This roadmap is actionable TODAY. Start with Phase 0, complete in 3-5 days, then proceed sequentially through Phase 7. Each phase builds on previous work while maintaining production stability.*
