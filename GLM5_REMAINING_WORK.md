# 🚨 GLM-5: COMPLETE REMAINING WORK - EXECUTION ORDER

## ⚠️ CRITICAL: READ THIS FIRST

**Current Status Check Complete:**
- ✅ **3 apps exist:** api/users, api/core, api/courses
- ✅ **9 models exist:** User, UserAddress, TimeStampedModel, CourseCategory, Course, Card, CourseEnrollment, CardProgress, CourseReview, CourseMedia
- ✅ **Basic API endpoints:** Courses, categories, cards, enrollments, reviews
- ✅ **Frontend pages:** Landing, Login, Register, Catalog, Detail, Player, MyLearning
- ❌ **MISSING:** 5 new apps, 35+ new models, 4 services, 8 jobs, 55+ new endpoints, 20+ new pages

**YOU MUST BUILD EVERYTHING BELOW FROM SCRATCH**

---

## 📋 **EXECUTION ORDER FOR GLM-5**

**Total Work:** 10 Phases, ~300 tasks  
**Estimated Time:** 46 days (1 developer) or 15-20 days (4 developers)  
**Current State:** Phase 0 not started (blocked on Docker - now resolved)

---

# PHASE 0: PRE-FLIGHT CHECKS (START HERE)

## Status: ⏸️ BLOCKED (Docker now fixed - RESUME HERE)

### Resume Point: Task 0.2

You stopped at Docker validation. Docker is now running.

**Execute these tasks in order:**

### ✅ Task 0.1: Environment Validation (DONE)
- Git branch created: implementation/phase-0-start
- Docker CLI verified: v29.4.3

### ⏳ Task 0.2: Dependency Check (RESUME HERE)
```bash
cd /m/E-USAM/backend
python --version  # Should be 3.12+
pip --version     # Should work
cd /m/E-USAM/frontend
node --version    # Should be 18+
npm --version     # Should work
```
**Expected:** All commands return versions  
**If fails:** Install missing dependency

### ⏳ Task 0.3: Database Backup
```bash
cd /m/E-USAM/backend
# Check if database exists
ls -la db.sqlite3
# If exists, create backup
cp db.sqlite3 db.sqlite3.backup.$(date +%Y%m%d_%H%M%S)
# If not exists, skip (will be created in Phase 1)
```
**Expected:** Backup created (or skipped if no db exists yet)

### ⏳ Task 0.4: Git Safety Net
```bash
cd /m/E-USAM
git status
# Should show clean or known changes only
git log --oneline -5
# Note last commit hash for rollback reference
```
**Expected:** Current state documented

### ⏳ Task 0.5: API Key Validation
```bash
cd /m/E-USAM/backend
# Check .env file exists
ls -la .env
# Check for required keys (can be placeholder for now)
grep "ANTHROPIC_API_KEY" .env || echo "ANTHROPIC_API_KEY=placeholder" >> .env
grep "SECRET_KEY" .env || echo "SECRET_KEY=dev-secret-key-change-in-production" >> .env
```
**Expected:** .env file has necessary keys (placeholders OK for now)

### ⏳ Task 0.6: Baseline Documentation
Create file: `/m/E-USAM/BASELINE_METRICS.md`
```markdown
# Baseline Metrics (Before Phase 1)

**Date:** [TODAY'S DATE]

**Existing Apps:** 3 (users, core, courses)

**Existing Models:**
- User, UserAddress (api/users)
- TimeStampedModel (api/core)
- CourseCategory, Course, Card, CourseEnrollment, CardProgress, CourseReview, CourseMedia (api/courses)
**Total:** 9 models

**Existing Migrations:**
- Check: find backend/api -path "*/migrations/*.py" | wc -l

**Existing API Endpoints:**
- Courses: GET/POST /api/v1/courses/
- Categories: GET /api/v1/categories/
- Cards: POST /api/v1/cards/<id>/<action>/
- Enrollments: GET /api/v1/enrollments/my-courses/
- Progress: GET /api/v1/my-progress/
- Reviews: POST /api/v1/reviews/
**Total:** ~6 endpoint groups

**Existing Frontend Pages:** 9
- Landing, Login, Register, Catalog, Detail, Player, MyLearning, NotFound, Index

**Database:** SQLite (db.sqlite3)

**Redis:** Running (verified)

**Docker:** Running (verified)
```
**Expected:** File created with accurate counts

### 🎯 Phase 0 Quality Gate

Run these checks:
```bash
cd /m/E-USAM
# 1. Python works
python --version

# 2. Node works
node --version

# 3. Git is clean
git status

# 4. Backup exists (or noted if skipped)
ls -la backend/db.sqlite3.backup* 2>&1 || echo "No backup (no db yet)"

# 5. Baseline documented
cat BASELINE_METRICS.md
```

**All checks must pass before Phase 1.**

**Report:** "Phase 0 Complete - All pre-flight checks passed. Ready to proceed to Phase 1."

---

# PHASE 1: DATABASE FOUNDATION (Days 1-5)

## 🎯 Objective: Create ALL 35+ new models

### Status: ⏳ NOT STARTED

**CRITICAL:** Create ALL models BEFORE running migrations (one big migration is safer)

---

## Day 1: New Apps + Core Models

### Task 1.1: Create 5 New Django Apps
```bash
cd /m/E-USAM/backend
python manage.py startapp careers
python manage.py startapp gamification
python manage.py startapp ai_coach
python manage.py startapp notifications
python manage.py startapp analytics

# Move to api/ directory
mv careers api/
mv gamification api/
mv ai_coach api/
mv notifications api/
mv analytics api/
```

### Task 1.2: Register Apps in Settings
**File:** `backend/config/settings/base.py`

Add to INSTALLED_APPS (after existing apps):
```python
INSTALLED_APPS = [
    # ... existing apps ...
    'api.careers',
    'api.gamification',
    'api.ai_coach',
    'api.notifications',
    'api.analytics',
]
```

### Task 1.3: Create Domain Model
**File:** `backend/api/courses/models.py`

Add BEFORE CourseCategory:
```python
class Domain(models.Model):
    """Top-level domain above categories"""
    DOMAIN_SLUGS = [
        'ai-ml', 'programming', 'business', 'marketing',
        'design', 'data', 'cybersecurity', 'soft-skills',
        'productivity', 'entrepreneurship', 'freelancing', 'personal-dev'
    ]
    
    name = models.CharField(max_length=100)
    name_ar = models.CharField(max_length=100, blank=True)
    slug = models.SlugField(unique=True)
    description = models.TextField(blank=True)
    description_ar = models.TextField(blank=True)
    icon = models.CharField(max_length=50)  # emoji or lucide icon
    color_hex = models.CharField(max_length=7, default='#3B82F6')
    display_order = models.PositiveSmallIntegerField(default=0)
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['display_order']
        verbose_name = "Domain"
        verbose_name_plural = "Domains"
    
    def __str__(self):
        return self.name
```

### Task 1.4: Add domain FK to CourseCategory
**File:** `backend/api/courses/models.py`

In existing CourseCategory class, add field:
```python
class CourseCategory(models.Model):
    # ... existing fields ...
    
    # ADD THIS:
    domain = models.ForeignKey(
        'Domain',
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='categories'
    )
```

### Task 1.5-1.9: Create Career Models
**File:** `backend/api/careers/models.py`

Copy complete models from PLAN_SECTION_2.md (REQ-DB-002):
- CareerGoal
- Roadmap  
- RoadmapStage
- RoadmapMilestone
- UserCareerGoal

### Task 1.10-1.15: Create UserProfile + Signal
**File:** `backend/api/users/models.py`

1. Add choice constants at top
2. Add UserProfile model (copy from PLAN_SECTION_2.md REQ-DB-003)

**File:** `backend/api/users/signals.py` (NEW FILE)
```python
from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import User, UserProfile

@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.create(user=instance)

@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    if hasattr(instance, 'profile'):
        instance.profile.save()
```

**File:** `backend/api/users/apps.py`

Update:
```python
class UsersConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'api.users'
    
    def ready(self):
        import api.users.signals  # ADD THIS
```

---

## Day 2: Course Extensions + Structure

### Task 1.16: Extend Course Model
**File:** `backend/api/courses/models.py`

In existing Course class, ADD these fields:
```python
class Course(TimeStampedModel):
    # ... ALL existing fields stay ...
    
    # ADD Multilingual:
    title_ar = models.CharField(max_length=200, blank=True)
    subtitle_ar = models.CharField(max_length=300, blank=True)
    description_ar = models.TextField(blank=True)
    
    # ADD Rich Metadata:
    preview_video_url = models.URLField(blank=True)
    estimated_hours = models.DecimalField(max_digits=4, decimal_places=1, default=0)
    
    # ADD Learning Design:
    what_you_learn = models.JSONField(default=list)
    what_you_learn_ar = models.JSONField(default=list)
    skills_covered = models.JSONField(default=list)
    career_goals = models.ManyToManyField('careers.CareerGoal', blank=True, related_name='courses')
    
    # ADD SEO:
    meta_description = models.CharField(max_length=160, blank=True)
    meta_description_ar = models.CharField(max_length=160, blank=True)
    
    # ADD Feature Flags:
    has_discussions = models.BooleanField(default=True)
    has_assignments = models.BooleanField(default=True)
    has_sandbox = models.BooleanField(default=False)
    has_templates = models.BooleanField(default=True)
    has_ai_tutor = models.BooleanField(default=True)
    has_certificates = models.BooleanField(default=False)
```

### Task 1.17-1.18: Create Module + Lesson Models
**File:** `backend/api/courses/models.py`

Add after Course model:
```python
class CourseModule(models.Model):
    """Section/chapter within a course"""
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='modules')
    title = models.CharField(max_length=200)
    title_ar = models.CharField(max_length=200, blank=True)
    description = models.TextField(blank=True)
    description_ar = models.TextField(blank=True)
    position = models.PositiveSmallIntegerField()
    is_free_preview = models.BooleanField(default=False)
    xp_reward = models.PositiveIntegerField(default=50)
    active = models.BooleanField(default=True)
    
    class Meta:
        ordering = ['position']
        unique_together = ['course', 'position']
    
    def __str__(self):
        return f"{self.course.title} – Module {self.position}: {self.title}"


class Lesson(models.Model):
    """Single lesson within a module"""
    LESSON_TYPES = [
        ('cards', 'Card-based Lesson'),
        ('video', 'Video Lesson'),
        ('reading', 'Reading'),
        ('exercise', 'Hands-on Exercise'),
        ('sandbox', 'Sandbox Activity'),
        ('quiz', 'Quiz'),
        ('assignment', 'Assignment'),
    ]
    
    module = models.ForeignKey(CourseModule, on_delete=models.CASCADE, related_name='lessons')
    title = models.CharField(max_length=200)
    title_ar = models.CharField(max_length=200, blank=True)
    lesson_type = models.CharField(max_length=20, choices=LESSON_TYPES, default='cards')
    position = models.PositiveSmallIntegerField()
    estimated_min = models.PositiveSmallIntegerField(default=10)
    is_free_preview = models.BooleanField(default=False)
    xp_reward = models.PositiveIntegerField(default=20)
    active = models.BooleanField(default=True)
    
    class Meta:
        ordering = ['position']
    
    def __str__(self):
        return f"{self.module.title} – Lesson {self.position}: {self.title}"
```

### Task 1.19: Extend Card Model
**File:** `backend/api/courses/models.py`

In existing Card class:

1. UPDATE CARD_TYPE_CHOICES:
```python
CARD_TYPE_CHOICES = [
    ('knowledge', _('Knowledge')),
    ('practice', _('Practice')),      # NEW
    ('quiz', _('Quiz')),
    ('challenge', _('Challenge')),    # NEW (or keep 'action')
    ('action', _('Action')),          # KEEP existing
    ('discussion', _('Discussion')),
    ('summary', _('Summary')),        # NEW
    ('resource', _('Resource')),      # NEW
    ('power', _('Power')),
]
```

2. ADD lesson FK (after course FK):
```python
lesson = models.ForeignKey(
    Lesson,
    on_delete=models.SET_NULL,
    null=True, blank=True,
    related_name='cards'
)
```

3. ADD all new fields (copy from PLAN_SECTION_2.md REQ-DB-006):
- Multilingual fields (title_ar, content_ar)
- structured_content, structured_content_ar
- Quiz fields (quiz_question, quiz_options, correct_answer_idx, answer_explanation, quiz_variants)
- Challenge fields (time_limit_minutes, expected_output, success_criteria, rubric)
- Resource fields (resource_url, resource_type)
- Practice fields (practice_ref_card)
- Sandbox fields (has_sandbox, sandbox_type, sandbox_config)
- Template linking (linked_template)
- xp field (separate from points)

---

## Day 3: Learning Features

### Task 1.20-1.28: Create ALL Missing Course Models
**Files:** `backend/api/courses/models.py`

Add these models (copy complete code from PLAN_SECTION_2.md):
- Assignment + AssignmentSubmission (REQ-DB-007)
- DiscussionThread + DiscussionPost (REQ-DB-008)
- LearningPath + LearningPathCourse (REQ-DB-009)
- Bundle + BundleCourse (REQ-DB-010)
- UserAssessment (REQ-DB-011)
- LearningTemplate + UserTemplateSubmission (REQ-DB-014)

---

## Day 4: Gamification + AI

### Task 1.29-1.34: Create Gamification Models
**File:** `backend/api/gamification/models.py`

Add at top:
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
    # ... (copy all from PLAN_SECTION_2.md REQ-DB-012)
}
```

Then add models (copy from PLAN_SECTION_2.md):
- Badge
- UserBadge
- XPTransaction
- Challenge
- UserChallenge

### Task 1.35-1.38: Create AI Coach Models
**File:** `backend/api/ai_coach/models.py`

Copy from PLAN_SECTION_2.md (REQ-DB-013):
- CoachSession + CoachMessage
- TutorSession + TutorMessage

---

## Day 5: Supporting + Migration

### Task 1.39-1.49: Create Remaining Models

**File:** `backend/api/users/models.py`
- UserNote, UserBookmark, LessonProgress, ModuleProgress (REQ-DB-015)

**File:** `backend/api/notifications/models.py`
- NotificationTemplate, Notification (REQ-DB-016)

**File:** `backend/api/analytics/models.py`
- CourseAnalytics, UserActivityLog (REQ-DB-017)

**File:** `backend/api/courses/models.py`
In existing CourseReview, ADD:
```python
title = models.CharField(max_length=200, blank=True)
is_verified = models.BooleanField(default=False)
helpful_count = models.PositiveIntegerField(default=0)
```

### Task 1.50: Create ALL Migrations
```bash
cd /m/E-USAM/backend
python manage.py makemigrations users
python manage.py makemigrations courses
python manage.py makemigrations careers
python manage.py makemigrations gamification
python manage.py makemigrations ai_coach
python manage.py makemigrations notifications
python manage.py makemigrations analytics
```

**Expected:** Migration files created for each app

### Task 1.51: Review Migrations
```bash
# Check each migration file
ls -la api/users/migrations/
ls -la api/courses/migrations/
ls -la api/careers/migrations/
ls -la api/gamification/migrations/
ls -la api/ai_coach/migrations/
ls -la api/notifications/migrations/
ls -la api/analytics/migrations/

# Review migration plan
python manage.py migrate --plan
```

**Check for:**
- ❌ No RemoveField operations (unless intended)
- ✅ All FKs point to correct models
- ✅ No data-loss operations

**If issues found:** Fix models, delete bad migrations, re-run makemigrations

### Task 1.52: Run Migrations
```bash
python manage.py migrate
```

**Expected:** All migrations applied successfully

**If errors:** Stop, report error, propose fix, wait for approval

### Task 1.53: Create UserProfile Data Migration
```bash
python manage.py makemigrations users --empty --name create_profiles
```

Edit the migration file:
```python
from django.db import migrations

def create_profiles(apps, schema_editor):
    User = apps.get_model('users', 'User')
    UserProfile = apps.get_model('users', 'UserProfile')
    for user in User.objects.all():
        UserProfile.objects.get_or_create(user=user)

class Migration(migrations.Migration):
    dependencies = [
        ('users', '00XX_previous_migration'),
    ]
    operations = [
        migrations.RunPython(create_profiles),
    ]
```

Run it:
```bash
python manage.py migrate users
```

### Task 1.54-1.59: Create Fixtures

**Create directory:**
```bash
mkdir -p /m/E-USAM/backend/fixtures
```

**Create 5 fixture files** (get complete content from PLAN_SECTION_2.md):

1. `fixtures/domains.json` - 12 domains
2. `fixtures/career_goals.json` - 15+ career goals with roadmaps
3. `fixtures/badges.json` - 19 badges
4. `fixtures/bundles.json` - 15 bundles
5. `fixtures/notif_templates.json` - 9 notification templates

### Task 1.60: Load Fixtures
```bash
cd /m/E-USAM/backend
python manage.py loaddata fixtures/domains.json
python manage.py loaddata fixtures/career_goals.json
python manage.py loaddata fixtures/badges.json
python manage.py loaddata fixtures/bundles.json
python manage.py loaddata fixtures/notif_templates.json
```

### Task 1.61: Verify Database State
```bash
python manage.py shell
```

Run in shell:
```python
from api.courses.models import Domain, Course
from api.careers.models import CareerGoal
from api.gamification.models import Badge
from api.users.models import User, UserProfile

# Check counts
print(f"Domains: {Domain.objects.count()}")  # Should be 12
print(f"Career Goals: {CareerGoal.objects.count()}")  # Should be 15+
print(f"Badges: {Badge.objects.count()}")  # Should be 19
print(f"Courses: {Course.objects.count()}")  # Should match baseline
print(f"Users: {User.objects.count()}")  # Should match baseline
print(f"Profiles: {UserProfile.objects.count()}")  # Should equal Users

# Check existing data intact
original_course_count = # (from BASELINE_METRICS.md)
assert Course.objects.count() == original_course_count, "Course data lost!"

# Check new relationships
user = User.objects.first()
print(f"User has profile: {hasattr(user, 'profile')}")  # Should be True
print(f"Profile XP: {user.profile.total_xp}")  # Should be 0

exit()
```

**All checks must pass.**

### 🎯 Phase 1 Quality Gate

Run these checks:
```bash
# 1. All migrations applied
python manage.py showmigrations | grep "\[ \]"  # Should show nothing

# 2. Domain count
python manage.py shell -c "from api.courses.models import Domain; print(Domain.objects.count())"  # Should be 12

# 3. Career goals loaded
python manage.py shell -c "from api.careers.models import CareerGoal; print(CareerGoal.objects.count())"  # Should be 15+

# 4. Badges loaded
python manage.py shell -c "from api.gamification.models import Badge; print(Badge.objects.count())"  # Should be 19

# 5. All users have profiles
python manage.py shell -c "from api.users.models import User, UserProfile; print(User.objects.count() == UserProfile.objects.count())"  # Should be True

# 6. Existing data intact
python manage.py shell -c "from api.courses.models import Course; print(Course.objects.count())"  # Should match baseline

# 7. No migration warnings
python manage.py check  # Should show "System check identified no issues"
```

**ALL checks must pass.**

**Report:** "Phase 1 Complete - All 35+ models created, migrations applied, fixtures loaded, data verified. Ready for Phase 2."

---

# PHASE 2: SERVICE LAYER (Days 6-8)

## 🎯 Objective: Create 4 service classes

### Status: ⏳ NOT STARTED

**Complete instructions in:** PLAN_PHASES_2_10.md (Phase 2 section)

**Summary:**
- Task 2.1: Create services/ directory
- Task 2.2: Install anthropic SDK
- Task 2.3: Create AIService (7 methods)
- Task 2.4: Create GamificationService (5 methods)
- Task 2.5: Create PathService (4 methods)
- Task 2.6: Create NotificationService (4 methods)
- Task 2.7: Add ANTHROPIC_API_KEY to settings
- Task 2.8: Test services in Django shell

**Quality Gate:** All services importable, test XP award succeeds

---

# PHASE 3: BACKGROUND JOBS (Days 9-10)

## 🎯 Objective: Create async job infrastructure

### Status: ⏳ NOT STARTED

**Complete instructions in:** PLAN_PHASES_2_10.md (Phase 3 section)

**Summary:**
- Create tasks/ directory
- Create ai_tasks.py (5 jobs)
- Create notification_tasks.py
- Create streak_tasks.py
- Create analytics_tasks.py
- Create StreakMiddleware
- Register middleware

**Quality Gate:** RQ worker starts, test job executes

---

# PHASE 4: API LAYER (Days 11-17)

## 🎯 Objective: Create 63 API endpoints

### Status: ⏳ NOT STARTED

**Complete instructions in:** PLAN_PHASES_2_10.md (Phase 4 section)

**Summary:** Create 17 endpoint groups:
- Assessment (3), Career (5), Paths (5), Bundles (3), Domains (3)
- Enhanced Courses (7), Modules/Lessons (3), Cards (4)
- Assignments (4), Discussions (6)
- AI Coach (3), AI Tutor (2)
- Gamification (6), Templates (5)
- User Hub (7), Notifications (4), Profile (3)

**Quality Gate:** Full user journey via API succeeds, Swagger accessible

---

# PHASE 5: ADMIN DASHBOARD (Days 18-20)

## 🎯 Objective: Register all models in admin

### Status: ⏳ NOT STARTED

**Summary:**
- Register 35+ new models in Django Unfold admin
- Configure list_display, list_filter, search_fields
- Create inlines for nested objects
- Custom analytics dashboard view

**Quality Gate:** Can create full course via admin, no errors

---

# PHASE 6: FRONTEND (Days 21-34)

## 🎯 Objective: Create 25+ pages, 60+ components

### Status: ⏳ NOT STARTED

**Summary:**
- Assessment wizard (5-phase)
- AI Coach/Tutor interfaces
- Gamification components (XP bar, badges, level display)
- User hub pages
- Learning path visualizations
- All card type modals

**Quality Gate:** Full user journey in browser succeeds, mobile responsive, RTL works

---

# PHASES 7-10 (Days 35-46)

**Phase 7:** Notifications (2 days)  
**Phase 8:** Analytics (2 days)  
**Phase 9:** Multilingual (3 days)  
**Phase 10:** Infrastructure (4 days)

**Complete instructions in:** PLAN_PHASES_2_10.md

---

# 📊 TRACKING PROGRESS

## Checklist

- [ ] Phase 0: Pre-Flight (1 day)
- [ ] Phase 1: Database (5 days) - **35+ models, migrations, fixtures**
- [ ] Phase 2: Services (3 days) - **4 service classes, 23 methods**
- [ ] Phase 3: Jobs (2 days) - **8 background jobs**
- [ ] Phase 4: API (7 days) - **63 endpoints**
- [ ] Phase 5: Admin (3 days) - **35+ registrations**
- [ ] Phase 6: Frontend (14 days) - **25+ pages, 60+ components**
- [ ] Phase 7: Notifications (2 days)
- [ ] Phase 8: Analytics (2 days)
- [ ] Phase 9: Multilingual (3 days)
- [ ] Phase 10: Infrastructure (4 days)
- [ ] Final Audit

---

# 🚀 START COMMAND FOR GLM-5

**Copy-paste this to GLM-5:**

```
You are GLM-5. Your mission: Complete E-USAM platform implementation.

READ THESE FILES IN ORDER:
1. M:\E-USAM\GLM5_REMAINING_WORK.md (this file - your execution checklist)
2. M:\E-USAM\PLAN_SECTION_3_4.md (detailed Phase 0-1 instructions)
3. M:\E-USAM\PLAN_PHASES_2_10.md (detailed Phase 2-10 instructions)
4. M:\E-USAM\PLAN_SECTION_2.md (requirement details reference)

CURRENT STATUS:
- Phase 0: Task 0.2 (Docker now working, resume from dependency check)
- All subsequent phases: NOT STARTED

EXECUTION RULES:
1. Complete phases 0→1→2→...→10 in order
2. Complete tasks within each phase in order
3. Validate after every task
4. Run quality gate after every phase
5. If stuck: STOP, report issue, propose fixes, wait for approval
6. Never skip tasks or phases
7. Report after each task: "Task X.Y complete - [what was done]"

YOUR WORKING DIRECTORY: M:\E-USAM\

START NOW:
Resume from Phase 0, Task 0.2 (Dependency Check).
Follow GLM5_REMAINING_WORK.md task-by-task.

Report: "Ready to resume Phase 0 from Task 0.2" and wait for "GO" signal.
```

---

**END OF REMAINING WORK DOCUMENT**
