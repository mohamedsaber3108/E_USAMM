# PHASES 2-10: DETAILED BREAKDOWN

## PHASE 2: SERVICE LAYER (Days 6-8)

### Objective
Create 4 service classes to encapsulate business logic.

### Prerequisites
- Phase 1 complete (all models exist)
- Database migrated successfully

### Scope
REQ-SVC-001 to REQ-SVC-004

### Tasks

**TASK-2.1: Create services directory**
```bash
mkdir -p backend/services
touch backend/services/__init__.py
```

**TASK-2.2: Install Anthropic SDK**
Add to pyproject.toml dependencies:
```toml
"anthropic>=0.40.0"
```
Run: `pip install anthropic`

**TASK-2.3: Create AIService**
Location: backend/services/ai_service.py

Implement all 7 methods:
1. analyze_assessment(answers: dict) → dict
2. recommend_path(profile, catalog, career_goal) → dict
3. coach_respond(...) → str
4. tutor_respond(...) → str
5. evaluate_submission(...) → dict
6. generate_quiz_variants(card_content, count) → list
7. generate_reengagement(...) → dict

Key implementation notes:
- MODEL = "claude-sonnet-4-6"
- Use anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
- _call() method for text responses
- _call_json() method for JSON responses
- Strip markdown code blocks if present
- Handle json.JSONDecodeError gracefully
- Log tokens_used for cost tracking

**TASK-2.4: Create GamificationService**
Location: backend/services/gamification_service.py

Implement methods:
1. award_xp(user, source, amount, source_id, source_type, description) → dict
2. check_all_badges(user) → list
3. update_streak(user) → dict
4. get_level_for_xp(total_xp) → dict
5. _meets_criteria(user, badge) → bool (internal)

Constants:
```python
LEVEL_SYSTEM = [
    (1, 'Explorer', 0),
    (2, 'Learner', 500),
    (3, 'Practitioner', 1500),
    (4, 'Builder', 3500),
    (5, 'Specialist', 7000),
    (6, 'Expert', 12000),
    (7, 'Mentor', 20000),
    (8, 'Master', 32000),
    (9, 'Pioneer', 50000),
    (10, 'Luminary', 75000),
]

XP_REWARDS = {
    'knowledge_card': 10,
    'practice_card': 12,
    'quiz_first_try': 20,
    'quiz_retry': 10,
    'challenge_card_90': 30,
    'challenge_card_70': 20,
    'challenge_card_50': 10,
    'discussion_card': 15,
    'summary_card': 5,
    'module_complete': 75,
    'course_complete': 200,
    'bundle_complete': 500,
    'path_complete': 750,
    'roadmap_milestone': 100,
    'assignment_90': 80,
    'assignment_70': 55,
    'assignment_50': 30,
    'daily_login': 5,
    'streak_7': 50,
    'streak_14': 100,
    'streak_30': 250,
    'streak_60': 500,
    'first_card': 25,
    'first_course_done': 100,
    'first_sandbox': 30,
    'first_template': 20,
    'first_review': 25,
    'first_discussion': 15,
}
```

Use @transaction.atomic for XP awards

**TASK-2.5: Create PathService**
Location: backend/services/path_service.py

Implement methods:
1. create_ai_path(user, ai_result, career_goal) → LearningPath
2. create_bundle_path(user, bundle) → LearningPath
3. mark_course_complete_in_paths(user, course) → None
4. get_user_stats(user) → dict

Logic:
- Auto-enroll in first course of path
- Unlock next course when previous completes
- Calculate progress_pct from completed/total

**TASK-2.6: Create NotificationService**
Location: backend/services/notification_service.py

Implement methods:
1. send(user, notif_type, title, body, action_url, channel, scheduled_at) → Notification
2. send_achievement(user, badge_name, xp) → None
3. send_streak_alert(user, streak) → None
4. send_reengagement(user, days, last_course, progress, career_goal) → None

Logic:
- Create Notification record
- Enqueue deliver_notification job for async delivery
- Handle scheduled_at for future notifications

**TASK-2.7: Add ANTHROPIC_API_KEY to settings**
Location: backend/config/settings/base.py
```python
ANTHROPIC_API_KEY = os.getenv('ANTHROPIC_API_KEY')
```

**TASK-2.8: Test services**
Django shell tests:
```python
from services.gamification_service import GamificationService
from api.users.models import User

gamif = GamificationService()
user = User.objects.first()
result = gamif.award_xp(user, 'card', 20, description='Test XP')
print(result)  # Should show xp_awarded, new_total, leveled_up

# Test with AI (if API key available)
from services.ai_service import AIService
ai = AIService()
# Test with small call
result = ai.generate_reengagement('John', 7, 'Python Basics', 45, 'Backend Developer', 'en')
print(result)  # Should return dict with title, body, cta
```

### Expected Outcome
- 4 service classes created
- All methods implemented
- Services importable and testable
- No import errors

### Validation Criteria
- [ ] All 4 service files created
- [ ] AIService has all 7 methods
- [ ] GamificationService has all 5 methods
- [ ] PathService has all 4 methods
- [ ] NotificationService has all 4 methods
- [ ] Services importable without errors
- [ ] Test calls succeed in Django shell
- [ ] Constants defined correctly

### Exit Criteria
All validation criteria checked. Services ready for use in jobs and views.

---

## PHASE 3: BACKGROUND JOBS (Days 9-10)

### Objective
Create async job infrastructure using Django RQ.

### Prerequisites
- Phase 1 complete (models)
- Phase 2 complete (services)
- Redis running

### Scope
REQ-JOB-001 to REQ-JOB-005

### Tasks

**TASK-3.1: Update RQ settings**
Location: backend/config/settings/base.py

Add/verify:
```python
RQ_QUEUES = {
    'default': {
        'HOST': os.getenv('REDIS_HOST', 'localhost'),
        'PORT': 6379,
        'DB': 0,
        'DEFAULT_TIMEOUT': '5m',
    },
    'low': {
        'HOST': os.getenv('REDIS_HOST', 'localhost'),
        'PORT': 6379,
        'DB': 0,
        'DEFAULT_TIMEOUT': '10m',
    },
}
```

**TASK-3.2: Create tasks directory**
```bash
mkdir -p backend/tasks
touch backend/tasks/__init__.py
```

**TASK-3.3: Create ai_tasks.py**
Location: backend/tasks/ai_tasks.py

Implement 5 jobs:
```python
from django_rq import job
from services.ai_service import AIService
from services.gamification_service import GamificationService
from services.path_service import PathService
from services.notification_service import NotificationService

ai = AIService()
gamif = GamificationService()
paths = PathService()
notifs = NotificationService()

@job('default')
def process_assessment(user_id: int, answers: dict, assessment_id: int):
    # 1. AI analyzes answers
    # 2. AI recommends path
    # 3. Build LearningPath
    # 4. Update UserProfile
    # 5. Notify user
    pass

@job('default')
def evaluate_submission_async(submission_id: int, submission_type: str):
    # 'card' or 'assignment'
    # AI evaluation
    # Award XP based on score
    # Check badges
    pass

@job('default')
def update_course_rating_async(course_id: int):
    # Recalculate average rating
    pass

@job('low')
def generate_quiz_variants_async(card_id: int):
    # Background quiz generation
    pass

@job('default')
def run_reengagement_campaign():
    # Find inactive users (3, 7, 14, 30 days)
    # Generate AI messages
    # Send notifications
    pass
```

**TASK-3.4: Create notification_tasks.py**
Location: backend/tasks/notification_tasks.py

```python
from django_rq import job

@job('default')
def deliver_notification(notification_id: int):
    # Load notification
    # Send email if channel='email' or 'both'
    # Update status to 'sent'
    pass
```

**TASK-3.5: Create streak_tasks.py**
Location: backend/tasks/streak_tasks.py

```python
from django_rq import job
from services.gamification_service import GamificationService

gamif = GamificationService()

@job('default')
def process_daily_activity(user_id: int):
    # Update streak
    # Award daily XP
    # Check streak badges
    pass
```

**TASK-3.6: Create analytics_tasks.py**
Location: backend/tasks/analytics_tasks.py

```python
from django_rq import job

@job('low')
def log_user_activity(user_id: int, action: str, course_id=None, metadata: dict = None):
    # Create UserActivityLog entry
    pass
```

**TASK-3.7: Create StreakMiddleware**
Location: backend/middleware/streak_middleware.py

```python
from django_rq import enqueue
from tasks.streak_tasks import process_daily_activity
from django.utils import timezone

class StreakMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        if (request.user.is_authenticated
                and request.path.startswith('/api/')
                and hasattr(request.user, 'profile')):
            today = timezone.now().date()
            if request.user.profile.last_active_date != today:
                enqueue(process_daily_activity, request.user.id)
        return self.get_response(request)
```

**TASK-3.8: Register middleware**
Location: backend/config/settings/base.py

Add to MIDDLEWARE list:
```python
MIDDLEWARE = [
    # ... existing ...
    'middleware.streak_middleware.StreakMiddleware',
]
```

**TASK-3.9: Test job execution**
```bash
# Start RQ worker in separate terminal
python manage.py rqworker default low

# In Django shell
from django_rq import enqueue
from tasks.streak_tasks import process_daily_activity
from api.users.models import User

user = User.objects.first()
job = enqueue(process_daily_activity, user.id)
print(job.id)  # Should return job ID

# Check job status
from django_rq import get_queue
queue = get_queue('default')
print(queue.count)  # Check queue depth
```

### Expected Outcome
- 4 task files created
- 8 job functions implemented
- Middleware created and registered
- Jobs enqueueable and executable
- RQ worker processes jobs

### Validation Criteria
- [ ] All task files created
- [ ] All jobs decorated with @job
- [ ] Middleware created
- [ ] Middleware registered in settings
- [ ] RQ worker starts without errors
- [ ] Can enqueue test job
- [ ] Test job executes successfully
- [ ] Job result retrievable

### Exit Criteria
All validation criteria checked. Background job infrastructure ready.

---

## PHASE 4: API LAYER (Days 11-17)

### Objective
Create 63 RESTful API endpoints.

### Prerequisites
- Phase 1 complete (models)
- Phase 2 complete (services)
- Phase 3 complete (jobs)

### Scope
REQ-API-001 to REQ-API-017 (63 endpoints total)

### High-Level Approach
1. Create serializers for all models
2. Create views (APIView, ViewSet, or function-based)
3. Wire up URL patterns
4. Test each endpoint

### Tasks by Endpoint Group

**TASK-4.1: Assessment Endpoints (3 endpoints)**

Serializers:
- UserAssessmentSerializer
- AssessmentResultSerializer

Views:
- AssessmentSubmitView (POST /api/v1/assessment/submit/)
  - Accepts answers JSON
  - Creates UserAssessment
  - Enqueues process_assessment job
  - Returns 202 Accepted
  
- AssessmentResultView (GET /api/v1/assessment/result/)
  - Returns user's latest assessment with AI results
  - 404 if no assessment done
  
- AssessmentRetakeView (POST /api/v1/assessment/retake/)
  - Allows resetting assessment
  - Creates new version

URLs: backend/api/courses/urls.py (or create api/assessment/urls.py)

**TASK-4.2: Career Endpoints (5 endpoints)**

Serializers:
- CareerGoalListSerializer (lightweight)
- CareerGoalDetailSerializer (includes roadmap)
- RoadmapSerializer (nested stages/milestones)
- UserCareerGoalSerializer

Views:
- CareerGoalListView (GET /api/v1/career-goals/)
- CareerGoalDetailView (GET /api/v1/career-goals/<slug>/)
- RoadmapView (GET /api/v1/career-goals/<slug>/roadmap/)
- UserCareerGoalView (GET /api/v1/me/career-goals/)
- SetCareerGoalView (POST /api/v1/me/career-goals/set/)

URLs: backend/api/careers/urls.py

**TASK-4.3: Learning Path Endpoints (5 endpoints)**

Serializers:
- LearningPathSerializer
- LearningPathCourseSerializer

Views:
- MyPathsView (GET /api/v1/paths/)
- ActivePathView (GET /api/v1/paths/active/)
- ReorderPathView (POST /api/v1/paths/<id>/reorder/)
- AddToPathView (POST /api/v1/paths/<id>/add/)
- RemoveFromPathView (DELETE /api/v1/paths/<id>/remove/<course_id>/)

URLs: backend/api/courses/urls.py

**TASK-4.4: Bundle Endpoints (3 endpoints)**

Serializers:
- BundleListSerializer
- BundleDetailSerializer (includes courses)

Views:
- BundleListView (GET /api/v1/bundles/)
- BundleDetailView (GET /api/v1/bundles/<slug>/)
- StartBundleView (POST /api/v1/bundles/<slug>/start/)
  - Calls PathService.create_bundle_path()

URLs: backend/api/courses/urls.py

**TASK-4.5: Domain Endpoints (3 endpoints)**

Serializers:
- DomainSerializer
- DomainDetailSerializer

Views:
- DomainListView (GET /api/v1/domains/)
- DomainDetailView (GET /api/v1/domains/<slug>/)
- DomainCoursesView (GET /api/v1/domains/<slug>/courses/)

URLs: backend/api/courses/urls.py

**TASK-4.6: Enhanced Course Endpoints (7 endpoints)**

Update existing + add new:
- CourseListView: Add domain filter, skills filter
- CourseDetailView: Add career_goals, what_you_learn
- CourseModulesView: NEW (GET /api/v1/courses/<id>/modules/)
- CourseReviewListCreateView: Enhanced with helpful_count
- EnrollView: Keep existing
- CourseProgressView: NEW (GET /api/v1/courses/<id>/progress/)
  - Detailed progress with modules/lessons breakdown

URLs: backend/api/courses/urls.py

**TASK-4.7: Module/Lesson Endpoints (3 endpoints)**

Serializers:
- CourseModuleSerializer
- LessonSerializer (includes cards)

Views:
- LessonListView (GET /api/v1/modules/<id>/lessons/)
- LessonDetailView (GET /api/v1/lessons/<id>/)
- CompleteLessonView (POST /api/v1/lessons/<id>/complete/)
  - Updates LessonProgress
  - Awards XP if module complete

URLs: backend/api/courses/urls.py

**TASK-4.8: Card Endpoints (4 endpoints)**

Update existing + add new:
- CardListView (GET /api/v1/lessons/<lesson_id>/cards/)
- CompleteCardView (POST /api/v1/cards/<id>/complete/)
  - For knowledge/practice/summary/resource cards
  - Immediate XP award
  
- SubmitCardView (POST /api/v1/cards/<id>/submit/)
  - For challenge/action cards
  - Enqueues evaluate_submission_async
  - Returns 202 Accepted
  
- QuizCardView (POST /api/v1/cards/<id>/quiz/)
  - For quiz cards
  - Immediate feedback (no AI needed)
  - Awards XP

URLs: backend/api/courses/urls.py

**TASK-4.9: Assignment Endpoints (4 endpoints)**

Serializers:
- AssignmentSerializer
- AssignmentSubmissionSerializer

Views:
- AssignmentListView (GET /api/v1/courses/<id>/assignments/)
- AssignmentDetailView (GET /api/v1/assignments/<id>/)
- SubmitAssignmentView (POST /api/v1/assignments/<id>/submit/)
  - Enqueues evaluate_submission_async
  
- MySubmissionView (GET /api/v1/assignments/<id>/submission/)
  - Returns user's submission with feedback

URLs: backend/api/courses/urls.py

**TASK-4.10: Discussion Endpoints (6 endpoints)**

Serializers:
- DiscussionThreadSerializer
- DiscussionPostSerializer (nested for replies)

Views:
- CourseDiscussionsView (GET /api/v1/courses/<id>/discussions/)
- LessonDiscussionView (GET /api/v1/lessons/<id>/discussion/)
- ThreadPostsView (GET /api/v1/threads/<id>/posts/)
- ReplyPostView (POST /api/v1/posts/<id>/reply/)
- UpvotePostView (POST /api/v1/posts/<id>/upvote/)
- MarkSolutionView (POST /api/v1/posts/<id>/solution/)

URLs: backend/api/courses/urls.py

**TASK-4.11: AI Coach Endpoints (3 endpoints)**

Serializers:
- CoachSessionSerializer
- CoachMessageSerializer

Views:
- CoachSessionListView (GET /api/v1/coach/sessions/)
- ActiveCoachSessionView (GET /api/v1/coach/sessions/active/)
- CoachMessageView (POST /api/v1/coach/sessions/<id>/messages/)
  - Calls AIService.coach_respond()
  - Returns coach reply immediately (sync call, short timeout)

URLs: backend/api/ai_coach/urls.py

**TASK-4.12: AI Tutor Endpoints (2 endpoints)**

Serializers:
- TutorSessionSerializer
- TutorMessageSerializer

Views:
- TutorSessionView (GET /api/v1/tutor/sessions/)
- TutorMessageView (POST /api/v1/tutor/sessions/<id>/messages/)
  - Calls AIService.tutor_respond()

URLs: backend/api/ai_coach/urls.py

**TASK-4.13: Gamification Endpoints (6 endpoints)**

Serializers:
- UserStatsSerializer
- BadgeSerializer
- XPTransactionSerializer
- LeaderboardSerializer
- ChallengeSerializer

Views:
- UserStatsView (GET /api/v1/me/stats/)
- UserBadgesView (GET /api/v1/me/badges/)
- XPHistoryView (GET /api/v1/me/xp-history/)
- LeaderboardView (GET /api/v1/leaderboard/)
- ChallengeListView (GET /api/v1/challenges/)
- ChallengeProgressView (GET /api/v1/challenges/<id>/progress/)

URLs: backend/api/gamification/urls.py

**TASK-4.14: Template Endpoints (5 endpoints)**

Serializers:
- LearningTemplateSerializer
- UserTemplateSubmissionSerializer

Views:
- TemplateListView (GET /api/v1/templates/)
- TemplateDetailView (GET /api/v1/templates/<id>/)
- SaveTemplateView (POST /api/v1/templates/<id>/save/)
- ExportTemplateView (POST /api/v1/templates/<id>/export/)
- MyTemplatesView (GET /api/v1/me/templates/)

URLs: backend/api/courses/urls.py

**TASK-4.15: User Hub Endpoints (7 endpoints)**

Serializers:
- UserNoteSerializer
- UserBookmarkSerializer

Views:
- UserNotesView (GET/POST /api/v1/me/notes/)
- UserNoteDetailView (GET/PUT/DELETE /api/v1/me/notes/<id>/)
- UserBookmarksView (GET /api/v1/me/bookmarks/)
- ToggleBookmarkView (POST /api/v1/me/bookmarks/toggle/)
- UserLibraryView (GET /api/v1/me/library/)
- UserActivityView (GET /api/v1/me/activity/)

URLs: backend/api/users/urls.py

**TASK-4.16: Notification Endpoints (4 endpoints)**

Serializers:
- NotificationSerializer

Views:
- NotificationListView (GET /api/v1/notifications/)
- MarkReadView (POST /api/v1/notifications/<id>/read/)
- MarkAllReadView (POST /api/v1/notifications/read-all/)
- UnreadCountView (GET /api/v1/notifications/unread-count/)

URLs: backend/api/notifications/urls.py

**TASK-4.17: Profile Endpoints (3 endpoints)**

Serializers:
- UserProfileSerializer
- UserPreferencesSerializer

Views:
- UserProfileView (GET/PUT /api/v1/me/profile/)
- UserPreferencesView (PUT /api/v1/me/preferences/)
- UserProgressSummaryView (GET /api/v1/me/progress/)

URLs: backend/api/users/urls.py

**TASK-4.18: Wire up all URLs**

Update backend/config/urls.py:
```python
urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/v1/', include('api.courses.urls')),
    path('api/v1/', include('api.users.urls')),
    path('api/v1/', include('api.careers.urls')),
    path('api/v1/', include('api.gamification.urls')),
    path('api/v1/', include('api.ai_coach.urls')),
    path('api/v1/', include('api.notifications.urls')),
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('swagger/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
]
```

**TASK-4.19: Test all endpoints**

Create Postman collection or use curl:
```bash
# Register
curl -X POST http://localhost:8000/api/v1/auth/register/ \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"test123","first_name":"Test","last_name":"User"}'

# Login
curl -X POST http://localhost:8000/api/v1/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"test123"}' \
  -c cookies.txt

# Get domains (authenticated)
curl -X GET http://localhost:8000/api/v1/domains/ \
  -b cookies.txt

# Submit assessment
curl -X POST http://localhost:8000/api/v1/assessment/submit/ \
  -H "Content-Type: application/json" \
  -b cookies.txt \
  -d '{"answers":{"phase1":"ai-ml","phase2":"get_job","phase3":"beginner","phase4":5,"phase5":[]}}'

# ... test all 63 endpoints
```

### Expected Outcome
- 63 API endpoints created
- All serializers defined
- All views implemented
- All URLs wired up
- API schema generates correctly
- Swagger UI accessible

### Validation Criteria
- [ ] Can generate API schema without errors
- [ ] Swagger UI loads at /swagger/
- [ ] All 63 endpoints listed in schema
- [ ] Can register new user via API
- [ ] Can login and receive JWT cookies
- [ ] Can enroll in course
- [ ] Can reveal card
- [ ] Can submit assessment
- [ ] Can get user stats
- [ ] Token refresh works
- [ ] Protected endpoints return 401 when not authenticated

### Exit Criteria
All validation criteria checked. API ready for frontend consumption.

---

## PHASES 5-10 SUMMARY

Due to space constraints, Phases 5-10 follow similar detailed breakdown:

**PHASE 5: Admin Dashboard (Days 18-20)**
- Register all models in Django Unfold admin
- Configure list_display, list_filter, search_fields
- Create inlines for nested objects
- Add custom analytics dashboard view
- Test full course creation workflow via admin

**PHASE 6: Frontend (Days 21-34)**
- Create all 25 pages
- Create all 60+ components
- Implement assessment wizard (5-phase)
- Implement learning view with 7 card types
- Implement gamification bar
- Implement AI Coach/Tutor interfaces
- Implement user hub
- Test complete user journeys
- Mobile responsive testing
- RTL support for Arabic

**PHASE 7: Notifications (Days 35-36)**
- Wire up all notification triggers
- Implement email sending via django-anymail
- Create daily reminder cron job
- Test in-app notifications
- Test email notifications

**PHASE 8: Analytics (Days 37-38)**
- Implement activity logging throughout app
- Create daily aggregation cron job
- Build admin analytics dashboard
- Test CSV export

**PHASE 9: Multilingual (Days 39-41)**
- Add i18n to all frontend components
- Test Arabic UI strings
- Test RTL layout
- Test language switching

**PHASE 10: Infrastructure (Days 42-46)**
- Configure AWS S3 for media
- Set up PostgreSQL
- Optimize Redis
- Environment configuration
- Deployment scripts
- Production testing

---

# SECTION 5: GLM-5 EXECUTION INSTRUCTIONS

## How to Execute This Plan

GLM-5, you will execute this plan phase by phase, task by task.

### Execution Rules

1. **Sequential Execution:** Complete phases in order. Do not skip ahead.
2. **Task-by-Task:** Within each phase, complete tasks in order.
3. **Validation First:** After each task, validate it works before proceeding.
4. **No Assumptions:** If a requirement is unclear, ask for clarification before implementing.
5. **Error Handling:** If a task fails, stop, report the error, propose a fix, wait for approval.
6. **Quality Over Speed:** Correctness is more important than completion time.
7. **Document Changes:** Keep a log of what was implemented, what was skipped, what was modified.

### Task Completion Protocol

For each task:
1. **Read:** Understand the task fully
2. **Plan:** Decide approach
3. **Execute:** Write code/create files
4. **Test:** Validate it works
5. **Report:** Confirm completion
6. **Move On:** Proceed to next task

### When Stuck

If you encounter a blocker:
1. **Stop immediately**
2. **Document the issue:** What were you trying to do? What error occurred?
3. **Propose solutions:** List 2-3 possible fixes
4. **Request decision:** Ask which solution to pursue
5. **Wait for approval:** Do not guess or skip

### Phase Completion Protocol

After completing all tasks in a phase:
1. Run the quality gate checks
2. Document results
3. If any check fails:
   - Identify root cause
   - Fix issue
   - Re-run checks
4. Once all checks pass:
   - Report phase complete
   - Request approval to proceed to next phase

---

# SECTION 6: SMART REVIEW SYSTEM

## Purpose

Minimize token consumption while ensuring quality and completeness.

## Review Levels

**Level 1: Spot Check (5% sample)**
- Used for: Low-risk, repetitive tasks
- Selects: Random 5% of changes
- Validates: Syntax, basic functionality
- Time: 1 minute per phase

**Level 2: Targeted Review (20% sample)**
- Used for: Medium-risk tasks
- Selects: Critical paths + random 20%
- Validates: Logic, error handling, edge cases
- Time: 5 minutes per phase

**Level 3: Full Review (100%)**
- Used for: High-risk tasks, migrations, API contracts
- Validates: All changes
- Time: 15 minutes per phase

## What to Review

**Phase 1 (Database):** Level 3
- All migrations
- All model definitions
- All FK relationships
- Fixture data

**Phase 2 (Services):** Level 2
- Public method signatures
- Error handling in AI calls
- XP calculation logic

**Phase 3 (Jobs):** Level 2
- Job enqueue/execute flow
- Error handling
- Middleware logic

**Phase 4 (API):** Level 3
- All endpoint responses
- Authentication requirements
- Error responses

**Phase 5 (Admin):** Level 1
- Sample 5% of admin configs
- Test course creation flow

**Phase 6 (Frontend):** Level 2
- All page routes
- Critical user flows (assessment, learning)
- Responsive layout checks

**Phase 7-9 (Enhancements):** Level 1
- Spot check functionality

**Phase 10 (Infrastructure):** Level 3
- All environment configuration
- Deployment script

## Automated Checks

Run after each phase:
```bash
# Syntax check
python -m py_compile backend/**/*.py

# Migration check
python manage.py makemigrations --check --dry-run

# Import check
python manage.py check

# Test suite
python manage.py test

# Linter
ruff check backend/

# Type check (if using mypy)
mypy backend/
```

Only review manually what automated checks can't catch.

---

# SECTION 7: QUALITY GATES (Detailed)

Each phase has specific exit criteria. All must pass before proceeding.

## Phase 1 Quality Gate

**Automated Checks:**
```bash
python manage.py check  # Must pass with 0 errors
python manage.py makemigrations --check --dry-run  # Must show "No changes detected"
python manage.py migrate --plan  # Review migration plan
python manage.py test api.users api.courses api.careers  # All tests pass
```

**Manual Checks:**
```python
# Django shell
from api.courses.models import Domain, Course
from api.users.models import User, UserProfile
from api.careers.models import CareerGoal
from api.gamification.models import Badge

# Check counts
assert Domain.objects.count() == 12
assert CareerGoal.objects.count() >= 15
assert Badge.objects.count() == 19
assert User.objects.count() == UserProfile.objects.count()

# Check existing data
original_course_count = # (from Phase 0 baseline)
assert Course.objects.count() == original_course_count

# Check relationships
user = User.objects.first()
assert hasattr(user, 'profile')
assert user.profile.total_xp == 0
```

**Exit Criteria:**
- All automated checks pass
- All manual checks pass
- No migration warnings
- Existing data intact

## Phase 2 Quality Gate

**Automated Checks:**
```bash
python -m pytest backend/services/test_*.py  # If tests written
python -c "from services.ai_service import AIService; from services.gamification_service import GamificationService"  # No import errors
```

**Manual Checks:**
```python
from services.gamification_service import GamificationService
from api.users.models import User

gamif = GamificationService()
user = User.objects.first()
result = gamif.award_xp(user, 'card', 20)
assert result['xp_awarded'] == 20
assert result['new_total'] == 20
```

**Exit Criteria:**
- All services importable
- Test XP award succeeds
- No import errors

## Phase 3 Quality Gate

**Automated Checks:**
```bash
python manage.py rqworker default --burst  # Worker starts and processes 1 job
```

**Manual Checks:**
```python
from django_rq import enqueue
from tasks.streak_tasks import process_daily_activity
from api.users.models import User

user = User.objects.first()
job = enqueue(process_daily_activity, user.id)
# Wait for job completion
import time
time.sleep(2)
# Check result
from django_rq import get_queue
queue = get_queue('default')
assert queue.count == 0  # Job processed
```

**Exit Criteria:**
- RQ worker starts without errors
- Test job enqueues
- Test job executes
- Job result available

## Phase 4 Quality Gate

**Automated Checks:**
```bash
python manage.py spectacular --validate  # Schema validation
curl http://localhost:8000/swagger/  # Returns 200
curl http://localhost:8000/api/schema/  # Returns JSON
```

**Manual Checks:**
Full user journey via API:
1. Register
2. Login
3. Get domains
4. Get courses
5. Enroll in course
6. Get course content
7. Reveal card
8. Complete card
9. Check XP updated
10. Logout

**Exit Criteria:**
- Schema generates without errors
- Swagger UI accessible
- Full user journey succeeds
- All endpoints return correct status codes

## Phase 5 Quality Gate

**Manual Checks:**
- Open admin
- Create Domain
- Create CareerGoal with Roadmap
- Create Course with Module → Lesson → Cards
- Create Bundle with courses
- Verify all inlines work
- Verify search works

**Exit Criteria:**
- Can create full course structure via admin
- No admin errors
- All new models visible

## Phase 6 Quality Gate

**Automated Checks:**
```bash
cd frontend
npm run build  # Build succeeds
npm run lint  # No linting errors
```

**Manual Checks:**
Full user journey in browser:
1. Open http://localhost:5173
2. Complete assessment
3. View generated path
4. Enroll in first course
5. Complete 1 card
6. Verify XP updates
7. Verify progress updates
8. Check mobile responsive (DevTools 375px)
9. Switch to Arabic
10. Verify RTL layout

**Exit Criteria:**
- All pages load without console errors
- Full user journey succeeds
- Mobile responsive
- RTL works

## Phases 7-10 Quality Gates

Similar detailed checks for each phase.

---

# SECTION 8: RISK MANAGEMENT

## High-Risk Areas

**1. Database Migrations (Phase 1)**
- **Risk:** Data loss, migration failures, FK constraint violations
- **Mitigation:** 
  - Full backup before starting
  - Test on copy first
  - Review all migrations before running
  - One big migration reduces risk
- **Rollback:** Migrate to zero, restore from backup

**2. Anthropic API Cost (Phase 2+)**
- **Risk:** Unlimited AI calls drain budget
- **Mitigation:**
  - Rate limits: 10 coach messages/session, 15 tutor messages/session
  - Pre-generate quiz variants (one-time cost)
  - Use fixtures for testing (no API calls)
  - Monitor daily spend
- **Rollback:** Disable AI features, use placeholder responses

**3. Frontend Bundle Size (Phase 6)**
- **Risk:** Large bundle affects performance
- **Mitigation:**
  - Code splitting by route
  - Lazy load heavy components
  - Tree shaking
  - Analyze bundle with webpack-bundle-analyzer
- **Rollback:** Remove non-critical features

**4. Production Deployment (Phase 10)**
- **Risk:** Downtime, data loss, misconfiguration
- **Mitigation:**
  - Deploy to staging first
  - Blue-green deployment
  - Database backup before migration
  - Rollback plan ready
- **Rollback:** Switch back to previous version

## Dependency Risks

**External Services:**
- Anthropic API: May change pricing/limits
- AWS S3: May have outages
- Redis: May crash
- PostgreSQL: May have connection limits

**Mitigation:** Graceful degradation, fallbacks, error handling

---

# SECTION 9: FINAL SYSTEM AUDIT

Before declaring project complete, run full audit:

## Functionality Audit

**All 200+ Requirements:**
- [ ] Every REQ-DB-* implemented and tested
- [ ] Every REQ-SVC-* implemented and tested
- [ ] Every REQ-JOB-* implemented and tested
- [ ] Every REQ-API-* implemented and tested
- [ ] Every REQ-ADMIN-* implemented and tested
- [ ] Every REQ-FE-* implemented and tested
- [ ] Every REQ-NOTIF-* implemented and tested
- [ ] Every REQ-ANALYTICS-* implemented and tested
- [ ] Every REQ-I18N-* implemented and tested
- [ ] Every REQ-INFRA-* implemented and tested

## Regression Testing

**Existing Features Still Work:**
- [ ] Can create user
- [ ] Can login
- [ ] Can browse courses
- [ ] Can view course detail
- [ ] Can enroll in course
- [ ] Existing cards still work
- [ ] Card progress tracking works
- [ ] Course completion works

## Integration Testing

**End-to-End Flows:**
- [ ] Registration → Assessment → Path Reveal → Enroll → Learn → Complete
- [ ] Card flip → XP award → Progress update → Badge earned → Level up
- [ ] Discussion post → Reply → Upvote → Mark solution
- [ ] Assignment submit → AI evaluation → Feedback received
- [ ] Coach chat → Response → Recommendation → Action
- [ ] Template fill → Save → Export

## Performance Testing

**Response Times:**
- [ ] API endpoints < 500ms (p95)
- [ ] Page load < 3s (p95)
- [ ] No N+1 queries (use Django Debug Toolbar)

## Security Audit

**Authentication:**
- [ ] JWT cookies HTTP-only
- [ ] CSRF protection enabled
- [ ] Password hashing works
- [ ] Token refresh works

**Authorization:**
- [ ] Protected endpoints require auth
- [ ] Users can only access their own data
- [ ] Admins have elevated permissions

## Scalability Check

**Feature Inheritance:**
- [ ] Create new course via admin
- [ ] Verify it automatically has: discussions, assignments, AI tutor, gamification, notifications, analytics
- [ ] No manual enablement needed

**Data Volume:**
- [ ] Test with 100 courses
- [ ] Test with 1000 users
- [ ] Test with 10000 cards
- [ ] Check query performance

## Documentation Completeness

- [ ] All models documented (docstrings)
- [ ] All services documented
- [ ] All API endpoints in Swagger
- [ ] README updated
- [ ] PLAN.md exists and is accurate
- [ ] Environment variables documented

## Deployment Readiness

- [ ] All environment variables set
- [ ] Database backed up
- [ ] S3 configured
- [ ] Redis configured
- [ ] PostgreSQL configured
- [ ] Email configured
- [ ] Deployment script tested
- [ ] Staging environment works
- [ ] Can deploy to production

---

# CONCLUSION

This plan provides GLM-5 with:
- Complete understanding of current state
- Detailed requirements (200+ items)
- Clear execution strategy (10 phases)
- Task-by-task instructions (300+ tasks)
- Validation criteria for each phase
- Quality gates to ensure correctness
- Risk management strategies
- Final audit checklist

**Estimated Timeline:** 46 days (6.5 weeks) with 1 developer, or 15-20 days with optimal team.

**Success Criteria:** All 200+ requirements implemented, all quality gates passed, all user journeys working, system scalable from 1 to 1000 courses with zero code changes.

GLM-5: Begin with Phase 0 when ready.

