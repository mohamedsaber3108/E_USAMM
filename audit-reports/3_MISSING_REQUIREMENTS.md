# E-USAM PLATFORM - MISSING REQUIREMENTS & FEATURES

**Date:** 2026-06-21  
**Scope:** Phase 4-10 Incomplete Features  
**Reference:** AFTER_COMPLETION_ROADMAP.md, AFTER_LAUNCH_TODO.md  

---

## EXECUTIVE SUMMARY

**Completion Status:** 30% Complete (MVP Phase 1-3 only)

**What Exists:**
- ✅ Course catalog & browsing
- ✅ Card-based learning (5 card types)
- ✅ Basic enrollment & progress tracking
- ✅ User authentication (JWT)
- ✅ Reviews & ratings

**What's Missing:**
- ❌ Career assessment & path generation (Phase 4)
- ❌ Gamification features (Phase 5)
- ❌ AI Coach & Tutor (Phase 6)
- ❌ Notifications & emails (Phase 7)
- ❌ Analytics & insights (Phase 8)
- ❌ Discussions, assignments, sandboxes (Phase 9)
- ❌ Course bundles & advanced features (Phase 10)

**Total Missing: 70% of planned features**

---

## PHASE 4: CAREER ASSESSMENT & PATH GENERATION ❌ NOT STARTED

### 4.1 Career Assessment System

**Status:** ❌ **0% Complete**

**Missing Components:**

#### A. Assessment Question Bank
```
REQUIRED:
- 50-100 assessment questions across domains
- Question types:
  - Skills self-rating (1-5 scale)
  - Interest questions (multiple choice)
  - Experience level (beginner/intermediate/advanced)
  - Time availability (hours/week)
  - Learning style preferences
```

**Database:** ❌ No `Assessment` or `AssessmentQuestion` models exist

**Expected Models:**
```python
class Assessment(models.Model):
    user = ForeignKey(User)
    submitted_at = DateTimeField()
    results = JSONField()  # Analyzed results
    skill_level = CharField()  # overall level
    
class AssessmentQuestion(models.Model):
    domain = ForeignKey(Domain)
    question_text = TextField()
    question_type = CharField()  # rating, multiple_choice, text
    options = JSONField()
    
class AssessmentAnswer(models.Model):
    assessment = ForeignKey(Assessment)
    question = ForeignKey(AssessmentQuestion)
    answer_value = CharField()
```

---

#### B. Assessment Analysis (AI-Powered)

**Status:** ⚠️ **15% Complete** (AIService has stub method)

**Existing Code:**
```python
# services/ai_service.py:69
def analyze_assessment(self, answers: dict) -> dict:
    # ✅ Method exists
    # ❌ Returns hardcoded fallback (no real analysis)
```

**Missing:**
- Proper prompt engineering for assessment analysis
- Skill gap identification algorithm
- Learning pace calculation
- Personalized recommendations

**Expected Implementation:**
```python
def analyze_assessment(self, answers: dict) -> dict:
    """
    Analyze user assessment and generate insights
    
    Args:
        answers: {question_id: answer_value}
    
    Returns:
        {
            'skill_level': 'beginner|intermediate|advanced',
            'strengths': ['Python', 'Problem Solving'],
            'gaps': ['Databases', 'Algorithms'],
            'learning_pace': 'slow|moderate|fast',
            'focus_areas': ['Backend Dev', 'API Design'],
            'recommended_hours_per_week': 10,
            'personality': 'visual|kinesthetic|auditory',
        }
    """
    # TODO: Implement with Anthropic Claude
    pass
```

---

#### C. Learning Path Generation

**Status:** ❌ **0% Complete** (PathService is empty)

**File:** `backend/services/path_service.py` - EMPTY

**Required Methods:**
```python
class PathService:
    @staticmethod
    def generate_learning_path(user, career_goal, assessment_results):
        """
        Generate personalized learning path
        
        Returns:
            {
                'roadmap_id': int,
                'estimated_completion_months': int,
                'recommended_courses': [course_ids],
                'milestones': [milestone_data],
                'skills_to_learn': ['skill1', 'skill2'],
                'current_stage': stage_id,
            }
        """
        pass
    
    @staticmethod
    def recommend_courses(user, skill_gaps, preferences):
        """Recommend courses based on skill gaps"""
        pass
    
    @staticmethod
    def get_next_milestone(user, career_goal):
        """Get user's next milestone to complete"""
        pass
    
    @staticmethod
    def update_path_progress(user, completed_course):
        """Update user's progress on career path"""
        pass
```

---

#### D. Frontend Assessment UI

**Status:** ❌ **NOT STARTED**

**Missing Pages:**
```
frontend/src/pages/
├── Assessment.tsx            # ❌ Does not exist
│   - Multi-step wizard (5 steps)
│   - Progress bar
│   - Question components
│
├── AssessmentResults.tsx     # ❌ Does not exist
│   - Skill level display
│   - Strengths/gaps visualization
│   - Recommended path preview
│
└── CareerPath.tsx            # ❌ Does not exist
    - Roadmap timeline
    - Milestones progress
    - Recommended courses
```

**Estimated Pages:** 3 major pages, ~2,000 LOC

---

### 4.2 Career Goal Selection

**Status:** ⚠️ **20% Complete** (Models exist, no frontend/endpoints)

**Existing:**
- ✅ Models: CareerGoal, Roadmap, RoadmapStage, RoadmapMilestone
- ❌ No views/serializers/URLs
- ❌ No frontend page

**Missing Endpoints:**
```
GET    /api/v1/careers/goals/              # List all career goals
GET    /api/v1/careers/goals/{slug}/       # Goal detail + full roadmap
POST   /api/v1/careers/goals/{id}/select/  # User selects a goal
GET    /api/v1/careers/my-path/            # User's active career path
PUT    /api/v1/careers/my-path/progress/   # Update progress
GET    /api/v1/careers/my-path/next/       # Get next recommended action
```

**Missing Frontend:**
```
frontend/src/pages/
├── CareerGoals.tsx           # ❌ Browse career goals
├── CareerGoalDetail.tsx      # ❌ View roadmap details
└── MyCareerPath.tsx          # ❌ Track progress
```

---

### 4.3 Database Fixtures (Initial Data)

**Status:** ❌ **NONE**

**Missing Fixtures:**
```
backend/fixtures/
├── domains.json              # 12 domains (AI/ML, Programming, etc.)
├── career_goals.json         # 15 career goals (Full-Stack Dev, etc.)
├── roadmaps.json             # Roadmap for each goal
├── roadmap_stages.json       # Stages per roadmap
└── roadmap_milestones.json   # Milestones per stage
```

**Impact:** Fresh install has empty career system

**Estimated Data Needed:**
- 12 domains
- 50+ categories (already partially done)
- 15 career goals
- 15 roadmaps (1 per goal)
- ~60 roadmap stages (~4 per roadmap)
- ~300 milestones (~5 per stage)

---

## PHASE 5: GAMIFICATION ❌ 30% COMPLETE

### 5.1 XP & Leveling System

**Status:** ⚠️ **50% Complete**

**Existing:**
- ✅ UserProfile model with `total_xp`, `current_level`
- ✅ XPTransaction model for logging
- ✅ Level system config (10 levels)
- ✅ GamificationService.award_xp() method

**Missing:**
- ❌ Integration with card completion (not called)
- ❌ XP display in frontend
- ❌ Level-up animations/notifications
- ❌ XP leaderboard

**Integration Points Missing:**
```python
# courses/views.py (CardProgressViewSet)
@action(detail=True, methods=['post'])
def complete(self, request, pk=None):
    # ... complete card logic
    
    # ❌ MISSING: Award XP
    # from services import gamification_service
    # gamification_service.award_xp(
    #     request.user,
    #     source='card_complete',
    #     source_id=card.id,
    # )
```

---

### 5.2 Badge System

**Status:** ⚠️ **40% Complete**

**Existing:**
- ✅ Badge model (criteria defined)
- ✅ UserBadge model for awarded badges

**Missing:**
- ❌ Badge checking logic (service method)
- ❌ Badge awarding workflow (background job)
- ❌ Badge display in frontend
- ❌ Badge notification on earn

**Required Service Methods:**
```python
# services/gamification_service.py
def check_badge_eligibility(self, user):
    """Check if user earned any new badges"""
    pass

def award_badge(self, user, badge):
    """Award badge to user"""
    pass

def get_user_badges(self, user):
    """Get all badges for user (earned + not earned)"""
    pass
```

**Missing Background Job:**
```python
# jobs/gamification_jobs.py
@job
def check_badges_after_xp(user_id):
    """Triggered after XP award"""
    pass
```

**Missing Endpoints:**
```
GET    /api/v1/gamification/badges/           # List all badges
GET    /api/v1/gamification/my-badges/        # User's earned badges
```

**Missing Frontend:**
```
frontend/src/pages/
├── Badges.tsx                # ❌ Badge gallery
└── components/
    └── BadgeModal.tsx        # ❌ Badge details modal
```

**Initial Badge Data Needed:** 20 badges across types

---

### 5.3 Streak Tracking

**Status:** ❌ **0% Complete**

**Missing:**
- ❌ Streak calculation logic
- ❌ Daily login detection
- ❌ Midnight streak check (cron job)
- ❌ Streak warning notification
- ❌ Streak display in frontend

**Required Implementation:**
```python
# services/gamification_service.py
def update_streak(self, user):
    """Update user's learning streak"""
    profile = user.profile
    today = date.today()
    last_activity = profile.last_active_date
    
    if last_activity == today:
        return  # Already counted today
    
    if last_activity == today - timedelta(days=1):
        profile.current_streak += 1
    else:
        profile.current_streak = 1  # Streak broken
    
    profile.longest_streak = max(profile.longest_streak, profile.current_streak)
    profile.last_active_date = today
    profile.save()
    
    # Award streak badges
    if profile.current_streak in [7, 14, 30, 60, 90]:
        self.check_streak_badges(user)

# jobs/gamification_jobs.py
@job
def check_streak_warnings():
    """Run at 11 PM daily - warn users about to lose streak"""
    from api.users.models import UserProfile
    from services import notification_service
    
    profiles = UserProfile.objects.filter(
        current_streak__gte=3,
        last_active_date=date.today() - timedelta(days=1)
    )
    
    for profile in profiles:
        notification_service.send_streak_warning(profile.user)
```

**Cron Job Required:**
```python
# settings/base.py
CRONJOBS = [
    ('0 0 * * *', 'jobs.gamification_jobs.reset_daily_challenges'),  # Midnight
    ('0 23 * * *', 'jobs.gamification_jobs.check_streak_warnings'),  # 11 PM
]
```

---

### 5.4 Leaderboard

**Status:** ❌ **0% Complete**

**Missing:**
- ❌ Leaderboard model/view
- ❌ Leaderboard calculation (top users by XP)
- ❌ Filters (global, friends, course-specific)
- ❌ Frontend leaderboard page

**Required Endpoint:**
```
GET /api/v1/gamification/leaderboard/
    ?scope=global|friends|course
    &period=all_time|monthly|weekly
    &limit=50
```

**Response:**
```json
{
  "leaderboard": [
    {
      "rank": 1,
      "user": {"id": 1, "name": "John Doe", "avatar": "..."},
      "total_xp": 5000,
      "level": 5,
      "courses_completed": 3
    }
  ],
  "my_rank": 42,
  "my_xp": 850
}
```

---

### 5.5 Challenges

**Status:** ⚠️ **20% Complete** (Models only)

**Existing:**
- ✅ Challenge model
- ✅ UserChallenge model

**Missing:**
- ❌ Challenge creation workflow
- ❌ Challenge participation logic
- ❌ Challenge progress updates (service)
- ❌ Challenge completion detection
- ❌ Challenge rewards
- ❌ Frontend challenge page

**Required Service Methods:**
```python
def join_challenge(self, user, challenge):
    """User joins a challenge"""
    pass

def update_challenge_progress(self, user, challenge, action_type):
    """Update progress on active challenges"""
    pass

def check_challenge_completion(self, user, challenge):
    """Check if challenge is complete"""
    pass
```

**Initial Data Needed:** 10 challenges (daily, weekly, monthly)

---

## PHASE 6: AI COACH & TUTOR ❌ 10% COMPLETE

### 6.1 AI Career Coach

**Status:** ⚠️ **10% Complete** (Models only)

**Existing:**
- ✅ CoachSession model
- ⚠️ AIService class (partial)

**Missing:**
- ❌ Coach conversation endpoints
- ❌ Message history management
- ❌ Context loading (user profile, career goal)
- ❌ Conversation UI (frontend)
- ❌ Cost tracking
- ❌ Rate limiting (10 messages/day per user)

**Required Endpoints:**
```
POST   /api/v1/ai/coach/sessions/             # Start new session
POST   /api/v1/ai/coach/sessions/{id}/message/ # Send message
GET    /api/v1/ai/coach/sessions/{id}/         # Get session history
DELETE /api/v1/ai/coach/sessions/{id}/         # End session
```

**AIService Methods Needed:**
```python
# services/ai_service.py
def coach_conversation(self, user, session_id, message):
    """
    Handle coach conversation
    
    Context includes:
    - User profile (level, XP, completed courses)
    - Career goal & progress
    - Recent learning activity
    - Previous messages in session
    """
    pass

def generate_coach_system_prompt(self, user):
    """Generate personalized system prompt"""
    context = f"""
    You are a career coach for {user.get_full_name()}.
    
    User Profile:
    - Career Goal: {user.career_goals.first().title}
    - Current Level: {user.profile.current_level}
    - Completed Courses: {user.enrollments.filter(status='completed').count()}
    - Current Streak: {user.profile.current_streak} days
    
    Your role: Guide them toward their career goal with actionable advice.
    """
    return context
```

**Frontend Component:**
```
frontend/src/pages/
└── AICoach.tsx               # ❌ Chat interface
    - Message list
    - Input box
    - Typing indicator
    - Cost display (tokens used)
```

---

### 6.2 AI Tutor (Card-Level Help)

**Status:** ❌ **0% Complete**

**Missing:**
- ❌ Tutor help endpoint
- ❌ Context loading (card content, user attempt)
- ❌ Frontend help button/modal

**Required Endpoint:**
```
POST /api/v1/ai/tutor/help/
Body:
{
  "card_id": 123,
  "user_question": "I don't understand this concept",
  "previous_attempts": [...]  // If quiz card
}

Response:
{
  "explanation": "Let me break this down...",
  "hint": "Try thinking about...",
  "example": "Here's an example...",
  "related_resources": [...]
}
```

**AIService Method:**
```python
def tutor_help(self, card, user_question, context):
    """
    Provide tutoring help for a specific card
    
    Args:
        card: Card object
        user_question: User's question
        context: Previous attempts, time spent, etc.
    """
    pass
```

**Frontend Integration:**
```
frontend/src/components/
└── CardModal.tsx             # ⚠️ Exists, needs AI button
    - Add "Get AI Help" button
    - Add TutorHelpModal component
```

---

### 6.3 Assignment Grading (AI)

**Status:** ❌ **NOT STARTED** (Assignment system doesn't exist yet)

**Dependencies:**
- Phase 9: Assignment models
- Phase 9: Assignment submission endpoint

**Required Once Assignments Exist:**
```python
def grade_assignment(self, assignment, submission):
    """
    AI-powered assignment grading
    
    Returns:
        {
            'score': 85,  # Out of 100
            'feedback': "Your solution demonstrates...",
            'strengths': ["Good code structure", ...],
            'improvements': ["Consider edge cases", ...],
            'suggestions': ["Try using...", ...]
        }
    """
    pass
```

---

## PHASE 7: NOTIFICATIONS & EMAILS ❌ 0% COMPLETE

### 7.1 Notification System

**Status:** ⚠️ **20% Complete** (Models only)

**Existing:**
- ✅ Notification model
- ✅ NotificationPreference model

**Missing:**
- ❌ NotificationService implementation (EMPTY FILE)
- ❌ Notification creation logic
- ❌ Notification endpoints
- ❌ Frontend notification center
- ❌ Real-time notifications (WebSocket/polling)

**Required Service Methods:**
```python
# services/notification_service.py
class NotificationService:
    @staticmethod
    def send_notification(user, notif_type, title, body, action_url='', **kwargs):
        """Create in-app notification"""
        pass
    
    @staticmethod
    def send_email(user, subject, template, context):
        """Send email via Brevo"""
        pass
    
    @staticmethod
    def send_push_notification(user, title, body):
        """Send push notification (future: mobile apps)"""
        pass
    
    @staticmethod
    def check_preferences(user, notif_type):
        """Check if user wants this notification type"""
        pass
```

**Required Endpoints:**
```
GET    /api/v1/notifications/               # List user notifications
POST   /api/v1/notifications/{id}/mark-read/ # Mark as read
POST   /api/v1/notifications/mark-all-read/ # Mark all as read
DELETE /api/v1/notifications/{id}/          # Delete notification
GET    /api/v1/notifications/preferences/   # Get preferences
PUT    /api/v1/notifications/preferences/   # Update preferences
GET    /api/v1/notifications/unread-count/  # Unread count (for badge)
```

**Frontend Components:**
```
frontend/src/components/
├── NotificationCenter.tsx    # ❌ Dropdown with notifications
├── NotificationBell.tsx      # ❌ Header bell icon with badge
└── NotificationItem.tsx      # ❌ Individual notification
```

---

### 7.2 Email Notifications

**Status:** ⚠️ **30% Complete** (Brevo configured, no templates)

**Existing:**
- ✅ Email backend configured (Brevo SMTP)
- ✅ EmailLog model for tracking

**Missing:**
- ❌ Email templates (HTML/text)
- ❌ Email sending in NotificationService
- ❌ Email queue (background jobs)
- ❌ Email preferences enforcement

**Email Templates Needed:**
```
backend/templates/emails/
├── welcome.html              # ❌ Welcome email
├── assessment_complete.html  # ❌ Assessment results
├── badge_earned.html         # ❌ Badge achievement
├── streak_warning.html       # ❌ Streak about to break
├── course_reminder.html      # ❌ Continue learning reminder
├── weekly_digest.html        # ❌ Weekly summary
└── course_complete.html      # ❌ Course completion
```

**Background Job Needed:**
```python
# jobs/notification_jobs.py
@job
def send_email_async(user_id, template, context):
    """Queue email sending"""
    pass

@job
def send_weekly_digests():
    """Send weekly digest to all opted-in users"""
    pass
```

---

### 7.3 Notification Triggers

**Missing:** Automatic notification creation on events

**Required Triggers:**
```python
# Trigger locations:

# 1. On enrollment (courses/views.py:enroll)
notification_service.send_notification(
    user=request.user,
    notif_type='course',
    title=f'Enrolled in {course.title}',
    body='Start learning now!',
    action_url=f'/learn/{course.slug}'
)

# 2. On card completion
notification_service.send_notification(
    user=request.user,
    notif_type='achievement',
    title='Card Completed!',
    body=f'You earned {xp} XP',
    action_url=f'/learn/{course.slug}'
)

# 3. On badge earned (gamification service)
notification_service.send_notification(
    user=user,
    notif_type='achievement',
    title=f'Badge Earned: {badge.title}',
    body=badge.description,
    action_url='/profile/badges'
)

# 4. On streak milestone
notification_service.send_notification(
    user=user,
    notif_type='streak',
    title=f'{streak}-Day Streak!',
    body='Keep up the great work!',
    action_url='/profile'
)

# 5. On course completion
notification_service.send_notification(
    user=request.user,
    notif_type='course',
    title='Course Completed!',
    body=f'Congratulations on completing {course.title}',
    action_url=f'/courses/{course.slug}/certificate'  # Future: certificates
)
```

**Estimated Integration Points:** 15+ locations across codebase

---

## PHASE 8: ANALYTICS & INSIGHTS ❌ 0% COMPLETE

### 8.1 User Activity Tracking

**Status:** ⚠️ **10% Complete** (Model exists)

**Existing:**
- ✅ UserActivity model

**Missing:**
- ❌ Activity logging middleware/decorator
- ❌ Activity aggregation logic
- ❌ Analytics dashboard data

**Required Middleware:**
```python
# api/core/middleware.py
class ActivityTrackingMiddleware:
    def __call__(self, request):
        response = self.get_response(request)
        
        if request.user.is_authenticated:
            # Log activity
            UserActivity.objects.create(
                user=request.user,
                activity_type=self._get_activity_type(request),
                related_type=self._get_related_type(request),
                related_id=self._get_related_id(request),
                session_id=request.session.session_key,
                platform='web',
                device_type=self._get_device_type(request),
            )
        
        return response
```

**Activity Types to Track:**
- Login/logout
- Course view
- Card reveal/complete
- Quiz attempt
- Search
- Profile update
- Badge view
- Coach message

---

### 8.2 Analytics Dashboard

**Status:** ❌ **0% Complete**

**Missing:**
- ❌ Dashboard endpoint
- ❌ Analytics calculations
- ❌ Frontend dashboard page

**Required Endpoint:**
```
GET /api/v1/analytics/dashboard/
Response:
{
  "overview": {
    "total_xp": 1250,
    "current_level": 3,
    "courses_enrolled": 5,
    "courses_completed": 2,
    "current_streak": 14,
    "longest_streak": 21
  },
  "activity": {
    "this_week": {
      "cards_completed": 25,
      "time_spent_minutes": 180,
      "xp_earned": 350
    },
    "last_week": { ... }
  },
  "progress": {
    "career_goal_progress": 35,  // %
    "next_milestone": "Complete Module 3",
    "recommended_courses": [...]
  },
  "learning_heatmap": {
    "2026-06-15": 5,  // Activity count
    "2026-06-16": 8,
    ...
  },
  "top_skills": [
    {"skill": "Python", "level": 3, "courses": 2},
    ...
  ]
}
```

**Frontend Page:**
```
frontend/src/pages/
└── Dashboard.tsx             # ❌ Analytics dashboard
    - Overview cards
    - Activity chart (7-day)
    - Learning heatmap (GitHub-style)
    - Progress ring charts
    - Skill badges
```

---

### 8.3 Course Analytics (Instructor View)

**Status:** ⚠️ **10% Complete** (CourseAnalytics model exists)

**Missing:**
- ❌ Analytics calculation logic
- ❌ Background job for aggregation
- ❌ Instructor dashboard

**Required Background Job:**
```python
# jobs/analytics_jobs.py
@job
def aggregate_course_analytics(course_id):
    """Update course analytics (run hourly)"""
    from api.courses.models import Course, CourseEnrollment
    from api.analytics.models import CourseAnalytics
    
    course = Course.objects.get(id=course_id)
    enrollments = course.enrollments.all()
    
    analytics, _ = CourseAnalytics.objects.get_or_create(course=course)
    
    analytics.total_enrollments = enrollments.count()
    analytics.active_enrollments = enrollments.filter(status='active').count()
    analytics.completion_rate = (
        enrollments.filter(status='completed').count() / 
        enrollments.count() * 100
    ) if enrollments.count() > 0 else 0
    
    # Calculate average time to complete
    completed = enrollments.filter(status='completed', completed_at__isnull=False)
    if completed.exists():
        total_time = sum([
            (e.completed_at - e.enrolled_at).total_seconds() / 60 
            for e in completed
        ])
        analytics.avg_time_to_complete = int(total_time / completed.count())
    
    analytics.save()
```

**Cron Job:**
```python
CRONJOBS = [
    ('0 * * * *', 'jobs.analytics_jobs.aggregate_all_courses'),  # Hourly
]
```

---

### 8.4 AI Insights

**Status:** ❌ **0% Complete**

**Missing:**
- ❌ Insight generation logic
- ❌ Insight display in frontend

**Required AIService Method:**
```python
def generate_user_insights(self, user):
    """
    Generate personalized learning insights
    
    Analyzes:
    - Learning patterns (time of day, frequency)
    - Skill progression
    - Struggle points (cards failed multiple times)
    - Recommendations
    
    Returns:
        [
            {
                'type': 'strength',
                'title': 'Python Mastery',
                'description': 'You excel at Python challenges',
                'confidence': 85,
                'action_suggested': 'Try advanced Python course',
            },
            {
                'type': 'gap',
                'title': 'Database Knowledge',
                'description': 'You struggle with SQL queries',
                'confidence': 92,
                'action_suggested': 'Take SQL Fundamentals',
            }
        ]
    """
    pass
```

---

## PHASE 9: ADVANCED LEARNING FEATURES ❌ 0% COMPLETE

### 9.1 Discussion Forums

**Status:** ❌ **NOT STARTED**

**Missing Models:**
```python
class DiscussionThread(models.Model):
    course = ForeignKey(Course)
    lesson = ForeignKey(Lesson, null=True)  # Optional: lesson-specific
    author = ForeignKey(User)
    title = CharField(max_length=200)
    content = TextField()
    is_pinned = BooleanField(default=False)
    is_answered = BooleanField(default=False)
    view_count = PositiveIntegerField(default=0)
    created_at = DateTimeField(auto_now_add=True)

class DiscussionPost(models.Model):
    thread = ForeignKey(DiscussionThread)
    author = ForeignKey(User)
    content = TextField()
    is_answer = BooleanField(default=False)  # Marked by instructor/OP
    upvotes = ManyToManyField(User, related_name='upvoted_posts')
    created_at = DateTimeField(auto_now_add=True)
```

**Required Endpoints:**
```
GET    /api/v1/discussions/?course={slug}   # List threads
POST   /api/v1/discussions/                 # Create thread
GET    /api/v1/discussions/{id}/            # Thread detail + posts
POST   /api/v1/discussions/{id}/reply/      # Reply to thread
POST   /api/v1/discussions/{id}/upvote/     # Upvote thread
POST   /api/v1/discussions/posts/{id}/upvote/  # Upvote post
POST   /api/v1/discussions/posts/{id}/mark-answer/  # Mark as answer
```

**Frontend Pages:**
```
frontend/src/pages/
├── Discussions.tsx           # ❌ Thread list (course-specific)
├── DiscussionThread.tsx      # ❌ Thread detail + posts
└── components/
    ├── DiscussionForm.tsx    # ❌ Create thread form
    └── PostForm.tsx          # ❌ Reply form
```

**Estimated Work:** 3-4 days (models, endpoints, frontend)

---

### 9.2 Assignments

**Status:** ❌ **NOT STARTED**

**Missing Models:**
```python
class Assignment(models.Model):
    course = ForeignKey(Course)
    lesson = ForeignKey(Lesson, null=True)
    title = CharField(max_length=200)
    instructions = TextField()
    max_points = PositiveIntegerField(default=100)
    due_date = DateTimeField(null=True)
    rubric = JSONField()  # Grading criteria
    requires_file_upload = BooleanField(default=False)
    requires_text_submission = BooleanField(default=True)

class AssignmentSubmission(models.Model):
    assignment = ForeignKey(Assignment)
    user = ForeignKey(User)
    submitted_text = TextField(blank=True)
    submitted_file = FileField(upload_to='assignments/')
    submitted_at = DateTimeField(auto_now_add=True)
    
    # Grading
    score = PositiveIntegerField(null=True)
    feedback = TextField(blank=True)
    graded_at = DateTimeField(null=True)
    graded_by_ai = BooleanField(default=False)
```

**Required Endpoints:**
```
GET    /api/v1/assignments/?course={slug}   # List assignments
GET    /api/v1/assignments/{id}/            # Assignment detail
POST   /api/v1/assignments/{id}/submit/     # Submit assignment
GET    /api/v1/assignments/{id}/submission/ # Get user's submission
POST   /api/v1/assignments/{id}/grade/      # AI grade (async job)
GET    /api/v1/assignments/{id}/feedback/   # Get grading feedback
```

**AIService Integration:**
```python
# services/ai_service.py
def grade_assignment(self, assignment, submission):
    """
    AI-powered grading
    
    Uses rubric + submission content to generate:
    - Score (0-100)
    - Detailed feedback
    - Strengths & improvements
    """
    pass
```

**Estimated Work:** 4-5 days

---

### 9.3 Code Sandboxes

**Status:** ❌ **NOT STARTED**

**Requirements:**
- In-browser code editor (Monaco/CodeMirror)
- Code execution environment (sandboxed)
- Multiple language support
- Output display

**Options for Sandbox Execution:**
1. **Judge0 API** (external service)
2. **Piston API** (open source)
3. **Self-hosted Docker containers** (complex but secure)

**Missing Models:**
```python
class Sandbox(models.Model):
    course = ForeignKey(Course)
    lesson = ForeignKey(Lesson, null=True)
    title = CharField(max_length=200)
    language = CharField(max_length=20)  # python, javascript, etc.
    starter_code = TextField()
    test_cases = JSONField()  # Expected outputs
    instructions = TextField()

class SandboxSubmission(models.Model):
    sandbox = ForeignKey(Sandbox)
    user = ForeignKey(User)
    code = TextField()
    output = TextField()
    passed_tests = PositiveIntegerField(default=0)
    total_tests = PositiveIntegerField()
    submitted_at = DateTimeField(auto_now_add=True)
```

**Required Endpoints:**
```
GET    /api/v1/sandboxes/{id}/              # Get sandbox
POST   /api/v1/sandboxes/{id}/run/          # Execute code
POST   /api/v1/sandboxes/{id}/submit/       # Submit solution
GET    /api/v1/sandboxes/{id}/submissions/  # User's submissions
```

**Frontend Component:**
```
frontend/src/components/
└── CodeSandbox.tsx           # ❌ Monaco editor + execution
```

**Estimated Work:** 5-7 days (complex integration)

---

### 9.4 Templates & Resources

**Status:** ❌ **NOT STARTED**

**Missing Models:**
```python
class Template(models.Model):
    course = ForeignKey(Course)
    title = CharField(max_length=200)
    description = TextField()
    template_type = CharField(max_length=50)  # resume, project, etc.
    template_data = JSONField()  # Form fields
    file_url = URLField(blank=True)  # If downloadable file

class UserTemplateInstance(models.Model):
    user = ForeignKey(User)
    template = ForeignKey(Template)
    filled_data = JSONField()
    created_at = DateTimeField(auto_now_add=True)
    updated_at = DateTimeField(auto_now=True)
```

**Examples:**
- Resume builder
- Business plan template
- Project proposal template
- Cover letter generator

**Estimated Work:** 2-3 days (simple CRUD)

---

## PHASE 10: BUNDLES & SUBSCRIPTIONS ❌ 0% COMPLETE

### 10.1 Course Bundles

**Status:** ❌ **NOT STARTED**

**Missing Models:**
```python
class CourseBundle(models.Model):
    title = CharField(max_length=200)
    description = TextField()
    courses = ManyToManyField(Course)
    price = DecimalField(max_digits=10, decimal_places=2)
    discount_percentage = PositiveIntegerField()  # vs buying individually
    is_active = BooleanField(default=True)

class BundlePurchase(models.Model):
    user = ForeignKey(User)
    bundle = ForeignKey(CourseBundle)
    purchased_at = DateTimeField(auto_now_add=True)
    amount_paid = DecimalField(max_digits=10, decimal_places=2)
```

**Required Endpoints:**
```
GET    /api/v1/bundles/                     # List bundles
GET    /api/v1/bundles/{id}/                # Bundle detail
POST   /api/v1/bundles/{id}/purchase/       # Buy bundle (Stripe)
```

**Estimated Work:** 2 days (+ Stripe integration)

---

### 10.2 Payment Integration (Stripe)

**Status:** ❌ **NOT STARTED**

**Dependencies:**
- Stripe account
- Stripe SDK integration
- Webhook handling

**Required:**
```bash
pip install stripe
```

**Configuration:**
```python
# settings/base.py
STRIPE_PUBLIC_KEY = os.getenv('STRIPE_PUBLIC_KEY')
STRIPE_SECRET_KEY = os.getenv('STRIPE_SECRET_KEY')
STRIPE_WEBHOOK_SECRET = os.getenv('STRIPE_WEBHOOK_SECRET')
```

**Endpoints:**
```
POST   /api/v1/payments/create-checkout/    # Create Stripe session
POST   /api/v1/payments/webhook/            # Stripe webhook
GET    /api/v1/payments/history/            # Purchase history
```

**Models:**
```python
class Payment(models.Model):
    user = ForeignKey(User)
    course = ForeignKey(Course, null=True)
    bundle = ForeignKey(CourseBundle, null=True)
    amount = DecimalField(max_digits=10, decimal_places=2)
    stripe_payment_intent = CharField(max_length=100)
    status = CharField(max_length=20)  # pending, succeeded, failed
    created_at = DateTimeField(auto_now_add=True)
```

**Estimated Work:** 3-4 days

---

## SUMMARY OF MISSING WORK

### Breakdown by Phase:

| Phase | Completion | Estimated Days | Priority |
|-------|-----------|----------------|----------|
| Phase 4: Career System | 15% | 10-12 days | 🔴 HIGH |
| Phase 5: Gamification | 30% | 6-8 days | 🔴 HIGH |
| Phase 6: AI Features | 10% | 8-10 days | 🔥 CRITICAL |
| Phase 7: Notifications | 20% | 4-5 days | 🔴 HIGH |
| Phase 8: Analytics | 5% | 5-6 days | ⚠️ MEDIUM |
| Phase 9: Advanced Features | 0% | 15-20 days | ⚠️ MEDIUM |
| Phase 10: Payments | 0% | 5-6 days | 🟡 LOW |

**Total Estimated Work: 53-67 days** (assuming single developer)

With proper parallelization (2-3 developers): **20-25 days**

---

## CONCLUSION

The E-USAM platform has a solid MVP (30% complete) but **70% of advertised features are missing**. The backend has excellent model scaffolding but lacks:
- Service layer implementations
- Background job infrastructure
- API endpoints for 80% of models
- Frontend pages for advanced features

**Recommended Approach:**
1. ✅ Fix critical issues (4 days)
2. ⚠️ Complete Phase 4-5 (core features) (18 days)
3. ⚠️ Implement Phase 6-7 (AI + notifications) (15 days)
4. 🟡 Defer Phase 8-10 to post-launch (25 days)

**Realistic Launch Timeline:** 6-8 weeks from today

---

**Document Status:** ✅ COMPLETE  
**Next Steps:** Prioritize Phase 4-5 implementation  
**Prepared By:** Senior Software Architect  
**Date:** 2026-06-21
