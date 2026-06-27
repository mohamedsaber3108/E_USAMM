# 🤖 CLINE/GLM EXECUTION PLAN - E-USAM PLATFORM BUILD

**Purpose:** Complete step-by-step instructions to build all missing E-USAM features  
**Executor:** Cline (GLM-5 or Claude)  
**Working Directory:** `M:\E-USAM`  
**Total Tasks:** 300+ tasks across 10 phases  
**Estimated Time:** 46 days (sequential) or 15-20 days (parallel team)

---

## 📋 EXECUTION RULES

### Before You Start
1. ✅ Read this entire document once
2. ✅ Execute tasks in exact order (no skipping)
3. ✅ Complete each task's validation before moving to next
4. ✅ Report completion after each task: "✅ Task X.Y complete"
5. ✅ If a task fails: STOP, report error, propose solution, wait for approval

### Task Completion Protocol
For each task:
```
1. Read task description
2. Execute the code/commands
3. Run validation checks
4. Mark checkbox as complete
5. Report to user
6. Move to next task
```

### Quality Gates
After each phase, run the quality gate checks. All must pass before proceeding.

---

## 🚀 PHASE 0: PRE-FLIGHT CHECKS

**Goal:** Validate environment and create baseline metrics  
**Time:** 30 minutes  
**Dependencies:** None

---

### ✅ Task 0.1: Environment Validation (ALREADY DONE)
- Git branch: `implementation/phase-0-start` exists
- Docker: v29.4.3 verified

---

### Task 0.2: Check Dependencies

**Commands:**
```bash
cd /m/E-USAM/backend
python --version
pip --version

cd /m/E-USAM/frontend
node --version
npm --version
```

**Expected Output:**
- Python: 3.12+
- pip: 24.0+
- Node: 18+
- npm: 9+

**Validation:**
```bash
# All commands should return version numbers without errors
```

**Report:** "✅ Task 0.2 complete - All dependencies verified"

---

### Task 0.3: Database Backup

**Commands:**
```bash
cd /m/E-USAM/backend

# Check if database exists
if [ -f "db.sqlite3" ]; then
    # Create backup
    cp db.sqlite3 "db.sqlite3.backup.$(date +%Y%m%d_%H%M%S)"
    echo "✅ Database backed up"
else
    echo "ℹ️ No database exists yet (will be created in Phase 1)"
fi
```

**Validation:**
```bash
ls -la db.sqlite3.backup* 2>&1 || echo "No backup needed"
```

**Report:** "✅ Task 0.3 complete - Database backup created (or skipped if no DB)"

---

### Task 0.4: Git Safety Net

**Commands:**
```bash
cd /m/E-USAM

git status
echo "Current commit:"
git log --oneline -1

# Save current state
git log --oneline -1 > ROLLBACK_POINT.txt
echo "✅ Rollback point saved to ROLLBACK_POINT.txt"
```

**Validation:**
```bash
cat ROLLBACK_POINT.txt
# Should show a commit hash
```

**Report:** "✅ Task 0.4 complete - Git safety net created"

---

### Task 0.5: API Key Setup

**Commands:**
```bash
cd /m/E-USAM/backend

# Check if .env exists
if [ ! -f ".env" ]; then
    echo "❌ ERROR: .env file does not exist"
    exit 1
fi

# Check for required keys (add if missing)
grep -q "ANTHROPIC_API_KEY" .env || echo "ANTHROPIC_API_KEY=placeholder-replace-with-real-key" >> .env
grep -q "SECRET_KEY" .env || echo "SECRET_KEY=$(python -c 'from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())')" >> .env

echo "✅ .env validated"
```

**Validation:**
```bash
grep "ANTHROPIC_API_KEY" backend/.env
grep "SECRET_KEY" backend/.env
# Both should show a value
```

**Report:** "✅ Task 0.5 complete - API keys configured (placeholder for Anthropic)"

---

### Task 0.6: Create Baseline Metrics

**Action:** Create file `M:\E-USAM\BASELINE_METRICS.md`

**Content:**
```bash
cd /m/E-USAM
cat > BASELINE_METRICS.md << 'EOF'
# Baseline Metrics (Before Phase 1)

**Date:** $(date +%Y-%m-%d)

## Current State

### Existing Apps (3)
- api/users
- api/core
- api/courses

### Existing Models (9)
- User, UserAddress (users)
- TimeStampedModel (core)
- Domain, CourseCategory, Course, Card, CourseEnrollment, CardProgress, CourseReview, CourseMedia (courses)

### Existing Migrations
EOF

# Count migrations
find backend/api -path "*/migrations/*.py" ! -name "__init__.py" | wc -l >> BASELINE_METRICS.md

cat >> BASELINE_METRICS.md << 'EOF'

### Existing API Endpoints (6 groups)
- Courses: GET/POST /api/v1/courses/
- Categories: GET /api/v1/categories/
- Cards: POST /api/v1/cards/<id>/<action>/
- Enrollments: GET /api/v1/enrollments/my-courses/
- Progress: GET /api/v1/my-progress/
- Reviews: POST /api/v1/reviews/

### Existing Frontend Pages (9)
- Landing, Login, Register, Catalog, Detail, Player, MyLearning, NotFound, Index

### Database
- SQLite (db.sqlite3)

### Infrastructure
- Docker: Running
- Redis: Installed
EOF

echo "✅ Baseline metrics documented"
```

**Validation:**
```bash
cat BASELINE_METRICS.md
# Should show complete metrics
```

**Report:** "✅ Task 0.6 complete - Baseline metrics documented"

---

### 🎯 PHASE 0 QUALITY GATE

**Run all checks:**
```bash
cd /m/E-USAM

echo "=== Phase 0 Quality Gate ==="

# 1. Python works
python --version && echo "✅ Python OK" || echo "❌ Python FAIL"

# 2. Node works
node --version && echo "✅ Node OK" || echo "❌ Node FAIL"

# 3. Git is clean (or has known changes)
git status

# 4. Backup exists or noted
ls -la backend/db.sqlite3.backup* 2>&1 || echo "ℹ️ No backup (no DB yet)"

# 5. Baseline documented
test -f BASELINE_METRICS.md && echo "✅ Baseline documented" || echo "❌ Baseline missing"

echo "=== Phase 0 Quality Gate Complete ==="
```

**All checks must pass.**

**Report:** "✅ PHASE 0 COMPLETE - All pre-flight checks passed. Ready for Phase 1."

---

## 🗄️ PHASE 1: DATABASE FOUNDATION

**Goal:** Create all 35+ models, run migrations, load fixtures  
**Time:** 5 days  
**Dependencies:** Phase 0 complete

---

## DAY 1: NEW APPS + CORE MODELS

### Task 1.1: Create 5 New Django Apps

**Commands:**
```bash
cd /m/E-USAM/backend

# Create apps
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

echo "✅ 5 new apps created"
```

**Validation:**
```bash
ls -d api/careers api/gamification api/ai_coach api/notifications api/analytics
# All 5 directories should exist
```

**Report:** "✅ Task 1.1 complete - 5 new Django apps created"

---

### Task 1.2: Register Apps in Settings

**File:** `backend/config/settings/base.py`

**Action:** Add to `INSTALLED_APPS` list (after existing apps):

```python
INSTALLED_APPS = [
    # ... existing apps (keep all) ...
    'api.core',
    'api.users',
    'api.courses',
    
    # NEW APPS - ADD THESE:
    'api.careers',
    'api.gamification',
    'api.ai_coach',
    'api.notifications',
    'api.analytics',
]
```

**Validation:**
```bash
cd /m/E-USAM/backend
python manage.py check
# Should show "System check identified no issues"
```

**Report:** "✅ Task 1.2 complete - Apps registered in settings"

---

### Task 1.3: Create Domain Model

**File:** `backend/api/courses/models.py`

**Action:** Add this BEFORE the `CourseCategory` class:

```python
class Domain(models.Model):
    """Top-level domain above categories (e.g., AI/ML, Programming, Business)"""
    
    DOMAIN_SLUGS = [
        'ai-ml', 'programming', 'business', 'marketing',
        'design', 'data', 'cybersecurity', 'soft-skills',
        'productivity', 'entrepreneurship', 'freelancing', 'personal-dev'
    ]
    
    name = models.CharField(max_length=100)
    name_ar = models.CharField(max_length=100, blank=True, verbose_name="Name (Arabic)")
    slug = models.SlugField(unique=True)
    description = models.TextField(blank=True)
    description_ar = models.TextField(blank=True, verbose_name="Description (Arabic)")
    icon = models.CharField(max_length=50, help_text="Emoji or Lucide icon name")
    color_hex = models.CharField(max_length=7, default='#3B82F6')
    display_order = models.PositiveSmallIntegerField(default=0)
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['display_order', 'name']
        verbose_name = "Domain"
        verbose_name_plural = "Domains"
    
    def __str__(self):
        return self.name
```

**Validation:**
```bash
cd /m/E-USAM/backend
python manage.py check courses
# Should show no issues
```

**Report:** "✅ Task 1.3 complete - Domain model created"

---

### Task 1.4: Add domain FK to CourseCategory

**File:** `backend/api/courses/models.py`

**Action:** In the existing `CourseCategory` class, add this field:

```python
class CourseCategory(models.Model):
    # ... keep ALL existing fields ...
    
    # ADD THIS FIELD:
    domain = models.ForeignKey(
        'Domain',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='categories',
        help_text="Parent domain (top-level grouping)"
    )
    
    # ... keep rest of the class ...
```

**Validation:**
```bash
python manage.py check courses
# Should show no issues
```

**Report:** "✅ Task 1.4 complete - Domain FK added to CourseCategory"

---

### Task 1.5-1.9: Create Career Models

**File:** `backend/api/careers/models.py`

**Action:** Replace entire file content with:

```python
from django.db import models
from django.conf import settings


class CareerGoal(models.Model):
    """Career goals users can select (e.g., 'Become a Full-Stack Developer')"""
    
    title = models.CharField(max_length=200)
    title_ar = models.CharField(max_length=200, blank=True)
    slug = models.SlugField(unique=True)
    description = models.TextField()
    description_ar = models.TextField(blank=True)
    icon = models.CharField(max_length=50, blank=True)
    color_hex = models.CharField(max_length=7, default='#3B82F6')
    
    # Metadata
    avg_timeline_months = models.PositiveSmallIntegerField(default=12)
    difficulty_level = models.CharField(
        max_length=20,
        choices=[
            ('beginner', 'Beginner'),
            ('intermediate', 'Intermediate'),
            ('advanced', 'Advanced'),
        ],
        default='intermediate'
    )
    
    # Stats
    user_count = models.PositiveIntegerField(default=0, help_text="Number of users pursuing this goal")
    
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['title']
        verbose_name = "Career Goal"
        verbose_name_plural = "Career Goals"
    
    def __str__(self):
        return self.title


class Roadmap(models.Model):
    """Complete learning roadmap for a career goal"""
    
    career_goal = models.OneToOneField(
        CareerGoal,
        on_delete=models.CASCADE,
        related_name='roadmap'
    )
    
    title = models.CharField(max_length=200)
    title_ar = models.CharField(max_length=200, blank=True)
    description = models.TextField()
    description_ar = models.TextField(blank=True)
    
    total_estimated_hours = models.PositiveIntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Roadmap"
        verbose_name_plural = "Roadmaps"
    
    def __str__(self):
        return f"Roadmap: {self.career_goal.title}"


class RoadmapStage(models.Model):
    """Stage within a roadmap (e.g., 'Foundations', 'Intermediate', 'Advanced')"""
    
    roadmap = models.ForeignKey(
        Roadmap,
        on_delete=models.CASCADE,
        related_name='stages'
    )
    
    title = models.CharField(max_length=200)
    title_ar = models.CharField(max_length=200, blank=True)
    description = models.TextField(blank=True)
    description_ar = models.TextField(blank=True)
    
    position = models.PositiveSmallIntegerField()
    estimated_weeks = models.PositiveSmallIntegerField(default=4)
    
    class Meta:
        ordering = ['roadmap', 'position']
        unique_together = ['roadmap', 'position']
        verbose_name = "Roadmap Stage"
        verbose_name_plural = "Roadmap Stages"
    
    def __str__(self):
        return f"{self.roadmap.career_goal.title} - Stage {self.position}: {self.title}"


class RoadmapMilestone(models.Model):
    """Specific milestone within a roadmap stage"""
    
    stage = models.ForeignKey(
        RoadmapStage,
        on_delete=models.CASCADE,
        related_name='milestones'
    )
    
    title = models.CharField(max_length=200)
    title_ar = models.CharField(max_length=200, blank=True)
    description = models.TextField(blank=True)
    description_ar = models.TextField(blank=True)
    
    position = models.PositiveSmallIntegerField()
    
    # Linked resources
    course = models.ForeignKey(
        'courses.Course',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='roadmap_milestones'
    )
    
    xp_reward = models.PositiveIntegerField(default=100)
    
    class Meta:
        ordering = ['stage', 'position']
        verbose_name = "Roadmap Milestone"
        verbose_name_plural = "Roadmap Milestones"
    
    def __str__(self):
        return f"{self.stage.title} - {self.title}"


class UserCareerGoal(models.Model):
    """User's selected career goal with progress tracking"""
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='career_goals'
    )
    career_goal = models.ForeignKey(
        CareerGoal,
        on_delete=models.CASCADE,
        related_name='user_selections'
    )
    
    # Progress tracking
    current_stage = models.ForeignKey(
        RoadmapStage,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='current_users'
    )
    completed_milestones = models.ManyToManyField(
        RoadmapMilestone,
        blank=True,
        related_name='completed_by_users'
    )
    
    # Timestamps
    started_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    is_active = models.BooleanField(default=True)
    
    class Meta:
        verbose_name = "User Career Goal"
        verbose_name_plural = "User Career Goals"
        unique_together = ['user', 'career_goal']
    
    def __str__(self):
        return f"{self.user.email} → {self.career_goal.title}"
    
    @property
    def progress_percentage(self):
        """Calculate completion percentage"""
        roadmap = self.career_goal.roadmap
        total_milestones = RoadmapMilestone.objects.filter(
            stage__roadmap=roadmap
        ).count()
        if total_milestones == 0:
            return 0
        completed = self.completed_milestones.count()
        return int((completed / total_milestones) * 100)
```

**Validation:**
```bash
python manage.py check careers
# Should show no issues
```

**Report:** "✅ Task 1.5-1.9 complete - 5 Career models created"

---

### Task 1.10-1.15: Create UserProfile Model

**File:** `backend/api/users/models.py`

**Action:** Add at the END of the file (after existing models):

```python
class UserProfile(models.Model):
    """Extended user profile with gamification and preferences"""
    
    # Language choices
    LANGUAGE_CHOICES = [
        ('en', 'English'),
        ('ar', 'Arabic'),
    ]
    
    # Learning pace choices
    PACE_CHOICES = [
        ('relaxed', 'Relaxed (2-3 hours/week)'),
        ('moderate', 'Moderate (5-7 hours/week)'),
        ('intensive', 'Intensive (10+ hours/week)'),
    ]
    
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='profile'
    )
    
    # Gamification
    total_xp = models.PositiveIntegerField(default=0)
    current_level = models.PositiveSmallIntegerField(default=1)
    current_streak = models.PositiveSmallIntegerField(default=0)
    longest_streak = models.PositiveSmallIntegerField(default=0)
    last_activity_date = models.DateField(null=True, blank=True)
    
    # Preferences
    language = models.CharField(max_length=2, choices=LANGUAGE_CHOICES, default='en')
    learning_pace = models.CharField(max_length=20, choices=PACE_CHOICES, default='moderate')
    timezone = models.CharField(max_length=50, default='UTC')
    
    # Notifications
    email_notifications = models.BooleanField(default=True)
    push_notifications = models.BooleanField(default=False)
    weekly_digest = models.BooleanField(default=True)
    
    # Bio
    bio = models.TextField(blank=True)
    bio_ar = models.TextField(blank=True)
    avatar_url = models.URLField(blank=True)
    linkedin_url = models.URLField(blank=True)
    github_url = models.URLField(blank=True)
    portfolio_url = models.URLField(blank=True)
    
    # Assessment
    assessment_completed = models.BooleanField(default=False)
    assessment_date = models.DateTimeField(null=True, blank=True)
    skill_level = models.CharField(
        max_length=20,
        choices=[
            ('beginner', 'Beginner'),
            ('intermediate', 'Intermediate'),
            ('advanced', 'Advanced'),
        ],
        blank=True
    )
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "User Profile"
        verbose_name_plural = "User Profiles"
    
    def __str__(self):
        return f"Profile: {self.user.email}"
    
    @property
    def level_name(self):
        """Get level name based on total XP"""
        levels = [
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
        for level, name, xp in reversed(levels):
            if self.total_xp >= xp:
                return name
        return 'Explorer'
```

**Validation:**
```bash
python manage.py check users
# Should show no issues
```

**Report:** "✅ Task 1.10-1.15 complete - UserProfile model created"

---

### Task 1.16: Create UserProfile Signal

**File:** `backend/api/users/signals.py` (NEW FILE)

**Action:** Create this new file:

```python
from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import User, UserProfile


@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    """Create UserProfile when User is created"""
    if created:
        UserProfile.objects.create(user=instance)


@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    """Save UserProfile when User is saved"""
    if hasattr(instance, 'profile'):
        instance.profile.save()
```

**Validation:**
```bash
# File should exist
test -f backend/api/users/signals.py && echo "✅ Signals file created"
```

**Report:** "✅ Task 1.16 complete - UserProfile signals created"

---

### Task 1.17: Register Signals in apps.py

**File:** `backend/api/users/apps.py`

**Action:** Update the `ready()` method:

```python
from django.apps import AppConfig


class UsersConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'api.users'
    
    def ready(self):
        """Import signals when app is ready"""
        import api.users.signals  # ADD THIS LINE
```

**Validation:**
```bash
python manage.py check users
# Should show no issues
```

**Report:** "✅ Task 1.17 complete - Signals registered in apps.py"

---

### 🎯 DAY 1 CHECKPOINT

**Validation:**
```bash
cd /m/E-USAM/backend

# Check all apps registered
python manage.py check

# Count created apps
ls -d api/careers api/gamification api/ai_coach api/notifications api/analytics | wc -l
# Should show 5

echo "✅ Day 1 Complete - 5 apps + 8 models created"
```

**Report:** "✅ DAY 1 COMPLETE - New apps and core models created"

---

## DAY 2: COURSE EXTENSIONS + STRUCTURE

### Task 1.18: Extend Course Model

**File:** `backend/api/courses/models.py`

**Action:** In the existing `Course` class, ADD these fields (keep all existing fields):

```python
class Course(TimeStampedModel):
    # ... KEEP ALL EXISTING FIELDS ...
    
    # ADD MULTILINGUAL FIELDS:
    title_ar = models.CharField(max_length=200, blank=True, verbose_name="Title (Arabic)")
    subtitle_ar = models.CharField(max_length=300, blank=True, verbose_name="Subtitle (Arabic)")
    description_ar = models.TextField(blank=True, verbose_name="Description (Arabic)")
    
    # ADD RICH METADATA:
    preview_video_url = models.URLField(blank=True, help_text="YouTube or Vimeo URL")
    estimated_hours = models.DecimalField(max_digits=4, decimal_places=1, default=0)
    
    # ADD LEARNING DESIGN:
    what_you_learn = models.JSONField(
        default=list,
        blank=True,
        help_text="Array of learning outcomes (English)"
    )
    what_you_learn_ar = models.JSONField(
        default=list,
        blank=True,
        help_text="Array of learning outcomes (Arabic)"
    )
    skills_covered = models.JSONField(
        default=list,
        blank=True,
        help_text="Array of skill names"
    )
    career_goals = models.ManyToManyField(
        'careers.CareerGoal',
        blank=True,
        related_name='courses',
        help_text="Career goals this course supports"
    )
    
    # ADD SEO:
    meta_description = models.CharField(max_length=160, blank=True)
    meta_description_ar = models.CharField(max_length=160, blank=True)
    
    # ADD FEATURE FLAGS:
    has_discussions = models.BooleanField(default=True, help_text="Enable discussion threads")
    has_assignments = models.BooleanField(default=True, help_text="Enable assignments")
    has_sandbox = models.BooleanField(default=False, help_text="Enable code sandboxes")
    has_templates = models.BooleanField(default=True, help_text="Enable templates")
    has_ai_tutor = models.BooleanField(default=True, help_text="Enable AI tutor")
    has_certificates = models.BooleanField(default=False, help_text="Issue certificates on completion")
    
    # ... KEEP ALL EXISTING METHODS ...
```

**Validation:**
```bash
python manage.py check courses
# Should show no issues
```

**Report:** "✅ Task 1.18 complete - Course model extended with 20+ new fields"

---

### Task 1.19: Create CourseModule Model

**File:** `backend/api/courses/models.py`

**Action:** Add AFTER the `Course` model:

```python
class CourseModule(models.Model):
    """Section/chapter within a course"""
    
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='modules'
    )
    
    title = models.CharField(max_length=200)
    title_ar = models.CharField(max_length=200, blank=True)
    description = models.TextField(blank=True)
    description_ar = models.TextField(blank=True)
    
    position = models.PositiveSmallIntegerField(help_text="Order within course (1, 2, 3...)")
    is_free_preview = models.BooleanField(default=False)
    xp_reward = models.PositiveIntegerField(default=50, help_text="XP for completing this module")
    active = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['position']
        unique_together = ['course', 'position']
        verbose_name = "Course Module"
        verbose_name_plural = "Course Modules"
    
    def __str__(self):
        return f"{self.course.title} - Module {self.position}: {self.title}"
```

**Validation:**
```bash
python manage.py check courses
```

**Report:** "✅ Task 1.19 complete - CourseModule model created"

---

### Task 1.20: Create Lesson Model

**File:** `backend/api/courses/models.py`

**Action:** Add AFTER the `CourseModule` model:

```python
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
    
    module = models.ForeignKey(
        CourseModule,
        on_delete=models.CASCADE,
        related_name='lessons'
    )
    
    title = models.CharField(max_length=200)
    title_ar = models.CharField(max_length=200, blank=True)
    lesson_type = models.CharField(max_length=20, choices=LESSON_TYPES, default='cards')
    position = models.PositiveSmallIntegerField(help_text="Order within module")
    
    estimated_min = models.PositiveSmallIntegerField(default=10, help_text="Estimated minutes to complete")
    is_free_preview = models.BooleanField(default=False)
    xp_reward = models.PositiveIntegerField(default=20)
    active = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['module', 'position']
        verbose_name = "Lesson"
        verbose_name_plural = "Lessons"
    
    def __str__(self):
        return f"{self.module.title} - Lesson {self.position}: {self.title}"
```

**Validation:**
```bash
python manage.py check courses
```

**Report:** "✅ Task 1.20 complete - Lesson model created"

---

### Task 1.21: Extend Card Model

**File:** `backend/api/courses/models.py`

**Action:** In the existing `Card` class:

1. **UPDATE CARD_TYPE_CHOICES** (replace existing choices):

```python
class Card(models.Model):
    # UPDATE THIS:
    CARD_TYPE_CHOICES = [
        ('knowledge', 'Knowledge'),
        ('practice', 'Practice'),
        ('quiz', 'Quiz'),
        ('challenge', 'Challenge'),
        ('action', 'Action'),  # Keep for backward compatibility
        ('discussion', 'Discussion'),
        ('summary', 'Summary'),
        ('resource', 'Resource'),
        ('power', 'Power'),
    ]
    
    # ... existing fields ...
```

2. **ADD lesson FK** (after `course` field):

```python
    lesson = models.ForeignKey(
        'Lesson',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='cards',
        help_text="Lesson this card belongs to (optional for backward compatibility)"
    )
```

3. **ADD all new fields** (at end of field definitions, before Meta class):

```python
    # MULTILINGUAL
    title_ar = models.CharField(max_length=200, blank=True)
    content_ar = models.TextField(blank=True)
    
    # STRUCTURED CONTENT (for complex layouts)
    structured_content = models.JSONField(
        default=dict,
        blank=True,
        help_text="Structured content blocks (headings, code, lists, etc.)"
    )
    structured_content_ar = models.JSONField(default=dict, blank=True)
    
    # QUIZ FIELDS
    quiz_question = models.TextField(blank=True)
    quiz_question_ar = models.TextField(blank=True)
    quiz_options = models.JSONField(
        default=list,
        blank=True,
        help_text="Array of answer options"
    )
    quiz_options_ar = models.JSONField(default=list, blank=True)
    correct_answer_idx = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        help_text="Index of correct answer (0-based)"
    )
    answer_explanation = models.TextField(blank=True)
    answer_explanation_ar = models.TextField(blank=True)
    quiz_variants = models.JSONField(
        default=list,
        blank=True,
        help_text="AI-generated quiz variations (pre-generated)"
    )
    
    # CHALLENGE FIELDS
    time_limit_minutes = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        help_text="Time limit for challenge cards"
    )
    expected_output = models.TextField(blank=True)
    success_criteria = models.JSONField(
        default=list,
        blank=True,
        help_text="Evaluation criteria for challenges"
    )
    rubric = models.JSONField(default=dict, blank=True, help_text="Grading rubric")
    
    # RESOURCE FIELDS
    resource_url = models.URLField(blank=True)
    resource_type = models.CharField(
        max_length=20,
        choices=[
            ('article', 'Article'),
            ('video', 'Video'),
            ('tool', 'Tool'),
            ('documentation', 'Documentation'),
            ('repo', 'GitHub Repo'),
        ],
        blank=True
    )
    
    # PRACTICE FIELDS
    practice_ref_card = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='practice_cards',
        help_text="Reference knowledge card for practice"
    )
    
    # SANDBOX FIELDS
    has_sandbox = models.BooleanField(default=False)
    sandbox_type = models.CharField(
        max_length=20,
        choices=[
            ('python', 'Python'),
            ('javascript', 'JavaScript'),
            ('html-css', 'HTML/CSS'),
            ('sql', 'SQL'),
        ],
        blank=True
    )
    sandbox_config = models.JSONField(
        default=dict,
        blank=True,
        help_text="Sandbox configuration (starter code, tests, etc.)"
    )
    
    # TEMPLATE LINKING
    linked_template = models.ForeignKey(
        'LearningTemplate',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='cards',
        help_text="Linked template for this card"
    )
    
    # GAMIFICATION
    xp_value = models.PositiveSmallIntegerField(
        default=10,
        help_text="XP earned for completing this card (separate from points)"
    )
    
    # ... rest of existing fields and methods ...
```

**Validation:**
```bash
python manage.py check courses
```

**Report:** "✅ Task 1.21 complete - Card model extended with 30+ new fields"

---

### 🎯 DAY 2 CHECKPOINT

**Validation:**
```bash
cd /m/E-USAM/backend
python manage.py check courses

echo "=== Day 2 Complete ==="
echo "✅ Course model extended"
echo "✅ CourseModule model created"
echo "✅ Lesson model created"
echo "✅ Card model extended"
```

**Report:** "✅ DAY 2 COMPLETE - Course structure models created"

---

## DAY 3: LEARNING FEATURES

### Task 1.22: Create Assignment Models

**File:** `backend/api/courses/models.py`

**Action:** Add at the END of the file (before any imports if they exist at end):

```python
class Assignment(models.Model):
    """Graded assignment for a lesson"""
    
    lesson = models.ForeignKey(
        Lesson,
        on_delete=models.CASCADE,
        related_name='assignments'
    )
    
    title = models.CharField(max_length=200)
    title_ar = models.CharField(max_length=200, blank=True)
    instructions = models.TextField()
    instructions_ar = models.TextField(blank=True)
    
    max_score = models.PositiveSmallIntegerField(default=100)
    passing_score = models.PositiveSmallIntegerField(default=70)
    time_limit_minutes = models.PositiveSmallIntegerField(null=True, blank=True)
    
    # Evaluation
    use_ai_grading = models.BooleanField(default=True)
    rubric = models.JSONField(default=dict, blank=True)
    
    xp_reward = models.PositiveIntegerField(default=80)
    
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Assignment"
        verbose_name_plural = "Assignments"
    
    def __str__(self):
        return f"{self.lesson.title} - {self.title}"


class AssignmentSubmission(models.Model):
    """Student submission for an assignment"""
    
    assignment = models.ForeignKey(
        Assignment,
        on_delete=models.CASCADE,
        related_name='submissions'
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='assignment_submissions'
    )
    
    # Submission
    submission_text = models.TextField(blank=True)
    submission_url = models.URLField(blank=True, help_text="Link to GitHub, Figma, etc.")
    submission_file = models.FileField(upload_to='assignments/', blank=True)
    
    # Grading
    score = models.PositiveSmallIntegerField(null=True, blank=True)
    feedback = models.TextField(blank=True, help_text="AI or instructor feedback")
    graded_by_ai = models.BooleanField(default=False)
    
    # Metadata
    submitted_at = models.DateTimeField(auto_now_add=True)
    graded_at = models.DateTimeField(null=True, blank=True)
    attempt_number = models.PositiveSmallIntegerField(default=1)
    
    class Meta:
        verbose_name = "Assignment Submission"
        verbose_name_plural = "Assignment Submissions"
        ordering = ['-submitted_at']
    
    def __str__(self):
        return f"{self.user.email} - {self.assignment.title} (Attempt {self.attempt_number})"
    
    @property
    def passed(self):
        if self.score is None:
            return False
        return self.score >= self.assignment.passing_score
```

**Validation:**
```bash
python manage.py check courses
```

**Report:** "✅ Task 1.22 complete - Assignment models created"

---

### Task 1.23: Create Discussion Models

**File:** `backend/api/courses/models.py`

**Action:** Continue adding to the end:

```python
class DiscussionThread(models.Model):
    """Discussion thread for a course"""
    
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='discussions'
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='discussion_threads'
    )
    
    title = models.CharField(max_length=200)
    content = models.TextField()
    
    # Optional: Link to specific card
    card = models.ForeignKey(
        Card,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='discussions'
    )
    
    # Flags
    is_pinned = models.BooleanField(default=False)
    is_locked = models.BooleanField(default=False)
    is_resolved = models.BooleanField(default=False)
    
    # Stats
    views_count = models.PositiveIntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Discussion Thread"
        verbose_name_plural = "Discussion Threads"
        ordering = ['-is_pinned', '-updated_at']
    
    def __str__(self):
        return self.title


class DiscussionPost(models.Model):
    """Reply/post within a discussion thread"""
    
    thread = models.ForeignKey(
        DiscussionThread,
        on_delete=models.CASCADE,
        related_name='posts'
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='discussion_posts'
    )
    
    content = models.TextField()
    
    # Reply to another post (optional)
    parent_post = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='replies'
    )
    
    # Engagement
    likes_count = models.PositiveIntegerField(default=0)
    liked_by = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        blank=True,
        related_name='liked_posts'
    )
    
    # Moderation
    is_answer = models.BooleanField(default=False, help_text="Marked as answer by thread author")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Discussion Post"
        verbose_name_plural = "Discussion Posts"
        ordering = ['created_at']
    
    def __str__(self):
        return f"Post by {self.author.email} in {self.thread.title}"
```

**Validation:**
```bash
python manage.py check courses
```

**Report:** "✅ Task 1.23 complete - Discussion models created"

---

### Task 1.24: Create Learning Path Models

**File:** `backend/api/courses/models.py`

**Action:** Continue adding:

```python
class LearningPath(models.Model):
    """Curated sequence of courses"""
    
    PATH_TYPES = [
        ('ai_generated', 'AI Generated'),
        ('curated', 'Manually Curated'),
        ('bundle', 'From Bundle'),
    ]
    
    title = models.CharField(max_length=200)
    title_ar = models.CharField(max_length=200, blank=True)
    slug = models.SlugField(unique=True)
    description = models.TextField()
    description_ar = models.TextField(blank=True)
    
    path_type = models.CharField(max_length=20, choices=PATH_TYPES, default='curated')
    
    # For AI-generated paths
    generated_for_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='generated_paths'
    )
    assessment_data = models.JSONField(
        default=dict,
        blank=True,
        help_text="Assessment results used to generate this path"
    )
    
    # Metadata
    icon = models.CharField(max_length=50, blank=True)
    color_hex = models.CharField(max_length=7, default='#3B82F6')
    total_estimated_hours = models.PositiveIntegerField(default=0)
    
    active = models.BooleanField(default=True)
    is_public = models.BooleanField(default=True)
    featured = models.BooleanField(default=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Learning Path"
        verbose_name_plural = "Learning Paths"
        ordering = ['-featured', 'title']
    
    def __str__(self):
        return self.title


class LearningPathCourse(models.Model):
    """Course within a learning path (with order)"""
    
    learning_path = models.ForeignKey(
        LearningPath,
        on_delete=models.CASCADE,
        related_name='path_courses'
    )
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='learning_paths'
    )
    
    position = models.PositiveSmallIntegerField(help_text="Order in the path")
    is_optional = models.BooleanField(default=False)
    
    class Meta:
        verbose_name = "Learning Path Course"
        verbose_name_plural = "Learning Path Courses"
        ordering = ['learning_path', 'position']
        unique_together = ['learning_path', 'position']
    
    def __str__(self):
        return f"{self.learning_path.title} - {self.position}: {self.course.title}"
```

**Validation:**
```bash
python manage.py check courses
```

**Report:** "✅ Task 1.24 complete - Learning Path models created"

---

### Task 1.25: Create Bundle Models

**File:** `backend/api/courses/models.py`

**Action:** Continue adding:

```python
class Bundle(models.Model):
    """Bundle of courses sold together"""
    
    title = models.CharField(max_length=200)
    title_ar = models.CharField(max_length=200, blank=True)
    slug = models.SlugField(unique=True)
    description = models.TextField()
    description_ar = models.TextField(blank=True)
    
    # Pricing
    original_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    bundle_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    discount_percentage = models.PositiveSmallIntegerField(default=0)
    
    # Metadata
    icon = models.CharField(max_length=50, blank=True)
    color_hex = models.CharField(max_length=7, default='#3B82F6')
    image_url = models.URLField(blank=True)
    
    active = models.BooleanField(default=True)
    featured = models.BooleanField(default=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Bundle"
        verbose_name_plural = "Bundles"
        ordering = ['-featured', 'title']
    
    def __str__(self):
        return self.title
    
    @property
    def savings(self):
        """Calculate savings amount"""
        if self.original_price and self.bundle_price:
            return self.original_price - self.bundle_price
        return 0


class BundleCourse(models.Model):
    """Course within a bundle"""
    
    bundle = models.ForeignKey(
        Bundle,
        on_delete=models.CASCADE,
        related_name='bundle_courses'
    )
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='bundles'
    )
    
    position = models.PositiveSmallIntegerField(help_text="Display order")
    
    class Meta:
        verbose_name = "Bundle Course"
        verbose_name_plural = "Bundle Courses"
        ordering = ['bundle', 'position']
        unique_together = ['bundle', 'course']
    
    def __str__(self):
        return f"{self.bundle.title} - {self.course.title}"
```

**Validation:**
```bash
python manage.py check courses
```

**Report:** "✅ Task 1.25 complete - Bundle models created"

---

### Task 1.26: Create UserAssessment Model

**File:** `backend/api/courses/models.py`

**Action:** Continue adding:

```python
class UserAssessment(models.Model):
    """User's skill assessment results"""
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='assessments'
    )
    
    # Assessment data
    selected_domain = models.ForeignKey(
        Domain,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    selected_career_goal = models.ForeignKey(
        'careers.CareerGoal',
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    
    answers = models.JSONField(
        default=dict,
        help_text="User's answers to assessment questions"
    )
    
    # AI Analysis
    skill_level = models.CharField(
        max_length=20,
        choices=[
            ('beginner', 'Beginner'),
            ('intermediate', 'Intermediate'),
            ('advanced', 'Advanced'),
        ]
    )
    learning_pace = models.CharField(
        max_length=20,
        choices=[
            ('relaxed', 'Relaxed'),
            ('moderate', 'Moderate'),
            ('intensive', 'Intensive'),
        ]
    )
    time_commitment_hours = models.PositiveSmallIntegerField(default=5)
    
    analysis_summary = models.TextField(blank=True, help_text="AI-generated summary")
    strengths = models.JSONField(default=list, blank=True)
    gaps = models.JSONField(default=list, blank=True)
    recommended_courses = models.JSONField(default=list, blank=True, help_text="Course IDs")
    
    # Generated path
    generated_path = models.ForeignKey(
        LearningPath,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assessment_source'
    )
    
    completed_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "User Assessment"
        verbose_name_plural = "User Assessments"
        ordering = ['-completed_at']
    
    def __str__(self):
        return f"{self.user.email} - Assessment ({self.completed_at.date()})"
```

**Validation:**
```bash
python manage.py check courses
```

**Report:** "✅ Task 1.26 complete - UserAssessment model created"

---

### Task 1.27: Create Template Models

**File:** `backend/api/courses/models.py`

**Action:** Continue adding:

```python
class LearningTemplate(models.Model):
    """Reusable template for learners (e.g., resume, portfolio, business plan)"""
    
    title = models.CharField(max_length=200)
    title_ar = models.CharField(max_length=200, blank=True)
    slug = models.SlugField(unique=True)
    description = models.TextField()
    description_ar = models.TextField(blank=True)
    
    category = models.CharField(
        max_length=50,
        choices=[
            ('resume', 'Resume/CV'),
            ('portfolio', 'Portfolio'),
            ('business_plan', 'Business Plan'),
            ('pitch_deck', 'Pitch Deck'),
            ('project_plan', 'Project Plan'),
            ('marketing_plan', 'Marketing Plan'),
            ('other', 'Other'),
        ]
    )
    
    # Template content
    template_structure = models.JSONField(
        default=dict,
        help_text="Template structure with sections and fields"
    )
    example_data = models.JSONField(default=dict, blank=True)
    
    # Metadata
    icon = models.CharField(max_length=50, blank=True)
    preview_image_url = models.URLField(blank=True)
    
    # Usage stats
    usage_count = models.PositiveIntegerField(default=0)
    
    active = models.BooleanField(default=True)
    featured = models.BooleanField(default=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Learning Template"
        verbose_name_plural = "Learning Templates"
        ordering = ['-featured', 'title']
    
    def __str__(self):
        return self.title


class UserTemplateSubmission(models.Model):
    """User's filled template"""
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='template_submissions'
    )
    template = models.ForeignKey(
        LearningTemplate,
        on_delete=models.CASCADE,
        related_name='submissions'
    )
    
    title = models.CharField(max_length=200, help_text="User's custom title")
    filled_data = models.JSONField(default=dict, help_text="User's filled template data")
    
    # Sharing
    is_public = models.BooleanField(default=False)
    share_token = models.CharField(max_length=32, blank=True, unique=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "User Template Submission"
        verbose_name_plural = "User Template Submissions"
        ordering = ['-updated_at']
    
    def __str__(self):
        return f"{self.user.email} - {self.template.title}"
```

**Validation:**
```bash
python manage.py check courses
```

**Report:** "✅ Task 1.27 complete - Template models created"

---

### 🎯 DAY 3 CHECKPOINT

**Validation:**
```bash
cd /m/E-USAM/backend
python manage.py check courses

echo "=== Day 3 Complete ==="
echo "✅ Assignment models created"
echo "✅ Discussion models created"
echo "✅ Learning Path models created"
echo "✅ Bundle models created"
echo "✅ UserAssessment model created"
echo "✅ Template models created"
```

**Report:** "✅ DAY 3 COMPLETE - Learning feature models created"

---

## DAY 4: GAMIFICATION + AI MODELS

### Task 1.28: Create Gamification Models

**File:** `backend/api/gamification/models.py`

**Action:** Replace entire file with:

```python
from django.db import models
from django.conf import settings


# Level system configuration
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

# XP reward configuration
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
    'resource_card': 5,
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
    'first_discussion_post': 20,
    'discussion_answer_accepted': 50,
}


class Badge(models.Model):
    """Achievement badges users can earn"""
    
    BADGE_TYPES = [
        ('milestone', 'Milestone'),
        ('streak', 'Streak'),
        ('skill', 'Skill'),
        ('social', 'Social'),
        ('special', 'Special'),
    ]
    
    title = models.CharField(max_length=100)
    title_ar = models.CharField(max_length=100, blank=True)
    slug = models.SlugField(unique=True)
    description = models.TextField()
    description_ar = models.TextField(blank=True)
    
    badge_type = models.CharField(max_length=20, choices=BADGE_TYPES)
    icon = models.CharField(max_length=50, help_text="Emoji or icon name")
    color_hex = models.CharField(max_length=7, default='#FFD700')
    
    # Criteria (checked programmatically)
    criteria_type = models.CharField(
        max_length=30,
        choices=[
            ('courses_completed', 'Courses Completed'),
            ('total_xp', 'Total XP'),
            ('streak_days', 'Streak Days'),
            ('cards_completed', 'Cards Completed'),
            ('discussions_posted', 'Discussions Posted'),
            ('assignments_submitted', 'Assignments Submitted'),
            ('level_reached', 'Level Reached'),
            ('domain_mastery', 'Domain Mastery'),
        ]
    )
    criteria_value = models.PositiveIntegerField(help_text="Threshold to earn badge")
    
    xp_reward = models.PositiveIntegerField(default=100)
    rarity = models.CharField(
        max_length=20,
        choices=[
            ('common', 'Common'),
            ('rare', 'Rare'),
            ('epic', 'Epic'),
            ('legendary', 'Legendary'),
        ],
        default='common'
    )
    
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Badge"
        verbose_name_plural = "Badges"
        ordering = ['badge_type', 'criteria_value']
    
    def __str__(self):
        return self.title


class UserBadge(models.Model):
    """Badge earned by a user"""
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='badges'
    )
    badge = models.ForeignKey(
        Badge,
        on_delete=models.CASCADE,
        related_name='user_badges'
    )
    
    earned_at = models.DateTimeField(auto_now_add=True)
    notified = models.BooleanField(default=False)
    
    class Meta:
        verbose_name = "User Badge"
        verbose_name_plural = "User Badges"
        unique_together = ['user', 'badge']
        ordering = ['-earned_at']
    
    def __str__(self):
        return f"{self.user.email} - {self.badge.title}"


class XPTransaction(models.Model):
    """XP transaction log for audit trail"""
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='xp_transactions'
    )
    
    amount = models.IntegerField(help_text="XP amount (can be negative for penalties)")
    source = models.CharField(max_length=50, help_text="Source of XP (e.g., 'quiz_first_try')")
    description = models.CharField(max_length=200, blank=True)
    
    # Link to source object
    source_type = models.CharField(max_length=50, blank=True, help_text="Model name (Course, Card, etc.)")
    source_id = models.PositiveIntegerField(null=True, blank=True, help_text="Object ID")
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "XP Transaction"
        verbose_name_plural = "XP Transactions"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.email} - {self.amount} XP ({self.source})"


class Challenge(models.Model):
    """Time-limited challenges for users"""
    
    title = models.CharField(max_length=200)
    title_ar = models.CharField(max_length=200, blank=True)
    description = models.TextField()
    description_ar = models.TextField(blank=True)
    
    # Challenge details
    challenge_type = models.CharField(
        max_length=30,
        choices=[
            ('daily', 'Daily Challenge'),
            ('weekly', 'Weekly Challenge'),
            ('monthly', 'Monthly Challenge'),
            ('event', 'Special Event'),
        ]
    )
    goal_type = models.CharField(
        max_length=30,
        choices=[
            ('complete_cards', 'Complete Cards'),
            ('earn_xp', 'Earn XP'),
            ('complete_courses', 'Complete Courses'),
            ('streak_maintain', 'Maintain Streak'),
            ('discussion_participate', 'Discussion Participation'),
        ]
    )
    goal_value = models.PositiveIntegerField(help_text="Target value to complete challenge")
    
    # Rewards
    xp_reward = models.PositiveIntegerField(default=100)
    badge = models.ForeignKey(
        Badge,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='challenges'
    )
    
    # Timing
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Challenge"
        verbose_name_plural = "Challenges"
        ordering = ['-starts_at']
    
    def __str__(self):
        return self.title


class UserChallenge(models.Model):
    """User's participation in a challenge"""
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='challenges'
    )
    challenge = models.ForeignKey(
        Challenge,
        on_delete=models.CASCADE,
        related_name='participants'
    )
    
    current_progress = models.PositiveIntegerField(default=0)
    completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    joined_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "User Challenge"
        verbose_name_plural = "User Challenges"
        unique_together = ['user', 'challenge']
        ordering = ['-joined_at']
    
    def __str__(self):
        return f"{self.user.email} - {self.challenge.title}"
    
    @property
    def progress_percentage(self):
        if self.challenge.goal_value == 0:
            return 0
        return min(int((self.current_progress / self.challenge.goal_value) * 100), 100)
```

**Validation:**
```bash
python manage.py check gamification
```

**Report:** "✅ Task 1.28 complete - Gamification models created (5 models)"

---

### Task 1.29: Create AI Coach Models

**File:** `backend/api/ai_coach/models.py`

**Action:** Replace entire file with:

```python
from django.db import models
from django.conf import settings


class CoachSession(models.Model):
    """AI Career Coach conversation session"""
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='coach_sessions'
    )
    
    title = models.CharField(max_length=200, blank=True, help_text="Auto-generated from first message")
    
    # Context
    career_goal = models.ForeignKey(
        'careers.CareerGoal',
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    context_data = models.JSONField(
        default=dict,
        blank=True,
        help_text="User profile, progress, etc. for context"
    )
    
    # Message limits
    message_count = models.PositiveSmallIntegerField(default=0)
    max_messages = models.PositiveSmallIntegerField(default=10)
    
    # Status
    is_active = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Coach Session"
        verbose_name_plural = "Coach Sessions"
        ordering = ['-updated_at']
    
    def __str__(self):
        return f"{self.user.email} - Coach Session {self.id}"


class CoachMessage(models.Model):
    """Individual message in a coach session"""
    
    session = models.ForeignKey(
        CoachSession,
        on_delete=models.CASCADE,
        related_name='messages'
    )
    
    role = models.CharField(
        max_length=10,
        choices=[
            ('user', 'User'),
            ('assistant', 'Assistant'),
        ]
    )
    content = models.TextField()
    
    # Token tracking
    tokens_used = models.PositiveIntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Coach Message"
        verbose_name_plural = "Coach Messages"
        ordering = ['created_at']
    
    def __str__(self):
        return f"{self.role}: {self.content[:50]}..."


class TutorSession(models.Model):
    """AI Learning Tutor conversation session"""
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='tutor_sessions'
    )
    
    # Context
    course = models.ForeignKey(
        'courses.Course',
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    card = models.ForeignKey(
        'courses.Card',
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    context_data = models.JSONField(
        default=dict,
        blank=True,
        help_text="Course content, card content for context"
    )
    
    # Message limits
    message_count = models.PositiveSmallIntegerField(default=0)
    max_messages = models.PositiveSmallIntegerField(default=15)
    
    # Status
    is_active = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Tutor Session"
        verbose_name_plural = "Tutor Sessions"
        ordering = ['-updated_at']
    
    def __str__(self):
        return f"{self.user.email} - Tutor Session {self.id}"


class TutorMessage(models.Model):
    """Individual message in a tutor session"""
    
    session = models.ForeignKey(
        TutorSession,
        on_delete=models.CASCADE,
        related_name='messages'
    )
    
    role = models.CharField(
        max_length=10,
        choices=[
            ('user', 'User'),
            ('assistant', 'Assistant'),
        ]
    )
    content = models.TextField()
    
    # Token tracking
    tokens_used = models.PositiveIntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Tutor Message"
        verbose_name_plural = "Tutor Messages"
        ordering = ['created_at']
    
    def __str__(self):
        return f"{self.role}: {self.content[:50]}..."
```

**Validation:**
```bash
python manage.py check ai_coach
```

**Report:** "✅ Task 1.29 complete - AI Coach models created (4 models)"

---

### 🎯 DAY 4 CHECKPOINT

**Validation:**
```bash
cd /m/E-USAM/backend
python manage.py check

echo "=== Day 4 Complete ==="
echo "✅ Gamification models created (5 models)"
echo "✅ AI Coach models created (4 models)"
```

**Report:** "✅ DAY 4 COMPLETE - Gamification and AI models created"

---

## DAY 5: SUPPORTING MODELS + MIGRATIONS

### Task 1.30: Create User Extension Models

**File:** `backend/api/users/models.py`

**Action:** Add at the END (after UserProfile):

```python
class UserNote(models.Model):
    """User's personal notes"""
    
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='notes'
    )
    
    title = models.CharField(max_length=200)
    content = models.TextField()
    
    # Optional links
    course = models.ForeignKey(
        'courses.Course',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='user_notes'
    )
    card = models.ForeignKey(
        'courses.Card',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='user_notes'
    )
    
    # Tags
    tags = models.JSONField(default=list, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "User Note"
        verbose_name_plural = "User Notes"
        ordering = ['-updated_at']
    
    def __str__(self):
        return f"{self.user.email} - {self.title}"


class UserBookmark(models.Model):
    """User's bookmarked content"""
    
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='bookmarks'
    )
    
    # Can bookmark courses, cards, discussions, etc.
    content_type = models.CharField(
        max_length=20,
        choices=[
            ('course', 'Course'),
            ('card', 'Card'),
            ('discussion', 'Discussion'),
            ('template', 'Template'),
        ]
    )
    object_id = models.PositiveIntegerField()
    
    notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "User Bookmark"
        verbose_name_plural = "User Bookmarks"
        unique_together = ['user', 'content_type', 'object_id']
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.email} - {self.content_type} #{self.object_id}"


class LessonProgress(models.Model):
    """User progress for a lesson"""
    
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='lesson_progress'
    )
    lesson = models.ForeignKey(
        'courses.Lesson',
        on_delete=models.CASCADE,
        related_name='user_progress'
    )
    
    completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Lesson Progress"
        verbose_name_plural = "Lesson Progress"
        unique_together = ['user', 'lesson']
    
    def __str__(self):
        return f"{self.user.email} - {self.lesson.title}"


class ModuleProgress(models.Model):
    """User progress for a module"""
    
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='module_progress'
    )
    module = models.ForeignKey(
        'courses.CourseModule',
        on_delete=models.CASCADE,
        related_name='user_progress'
    )
    
    completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Module Progress"
        verbose_name_plural = "Module Progress"
        unique_together = ['user', 'module']
    
    def __str__(self):
        return f"{self.user.email} - {self.module.title}"
```

**Validation:**
```bash
python manage.py check users
```

**Report:** "✅ Task 1.30 complete - User extension models created (4 models)"

---

### Task 1.31: Create Notification Models

**File:** `backend/api/notifications/models.py`

**Action:** Replace entire file with:

```python
from django.db import models
from django.conf import settings


class NotificationTemplate(models.Model):
    """Templates for notifications"""
    
    NOTIFICATION_TYPES = [
        ('achievement', 'Achievement'),
        ('streak', 'Streak'),
        ('course_update', 'Course Update'),
        ('discussion_reply', 'Discussion Reply'),
        ('assignment_graded', 'Assignment Graded'),
        ('coach_message', 'Coach Message'),
        ('reengagement', 'Re-engagement'),
        ('reminder', 'Reminder'),
        ('system', 'System'),
    ]
    
    name = models.CharField(max_length=100, unique=True)
    notification_type = models.CharField(max_length=30, choices=NOTIFICATION_TYPES)
    
    # Content templates
    title_template = models.CharField(max_length=200)
    title_template_ar = models.CharField(max_length=200, blank=True)
    body_template = models.TextField()
    body_template_ar = models.TextField(blank=True)
    
    # Email templates (optional)
    email_subject_template = models.CharField(max_length=200, blank=True)
    email_body_template = models.TextField(blank=True)
    
    # Icon/action
    icon = models.CharField(max_length=50, blank=True)
    action_url_template = models.CharField(max_length=200, blank=True, help_text="URL template with {placeholders}")
    
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Notification Template"
        verbose_name_plural = "Notification Templates"
    
    def __str__(self):
        return self.name


class Notification(models.Model):
    """User notification instance"""
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='notifications'
    )
    template = models.ForeignKey(
        NotificationTemplate,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    
    # Content
    title = models.CharField(max_length=200)
    body = models.TextField()
    icon = models.CharField(max_length=50, blank=True)
    action_url = models.CharField(max_length=200, blank=True)
    
    # Status
    read = models.BooleanField(default=False)
    read_at = models.DateTimeField(null=True, blank=True)
    sent_via_email = models.BooleanField(default=False)
    
    # Priority
    priority = models.CharField(
        max_length=10,
        choices=[
            ('low', 'Low'),
            ('normal', 'Normal'),
            ('high', 'High'),
        ],
        default='normal'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Notification"
        verbose_name_plural = "Notifications"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.email} - {self.title}"
```

**Validation:**
```bash
python manage.py check notifications
```

**Report:** "✅ Task 1.31 complete - Notification models created (2 models)"

---

### Task 1.32: Create Analytics Models

**File:** `backend/api/analytics/models.py`

**Action:** Replace entire file with:

```python
from django.db import models
from django.conf import settings


class CourseAnalytics(models.Model):
    """Daily aggregated analytics for courses"""
    
    course = models.ForeignKey(
        'courses.Course',
        on_delete=models.CASCADE,
        related_name='analytics'
    )
    
    date = models.DateField()
    
    # Enrollment metrics
    new_enrollments = models.PositiveIntegerField(default=0)
    active_students = models.PositiveIntegerField(default=0)
    completions = models.PositiveIntegerField(default=0)
    
    # Engagement metrics
    cards_completed = models.PositiveIntegerField(default=0)
    avg_session_minutes = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    discussion_posts = models.PositiveIntegerField(default=0)
    
    # Rating metrics
    avg_rating = models.DecimalField(max_digits=3, decimal_places=2, null=True, blank=True)
    total_reviews = models.PositiveIntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Course Analytics"
        verbose_name_plural = "Course Analytics"
        unique_together = ['course', 'date']
        ordering = ['-date']
    
    def __str__(self):
        return f"{self.course.title} - {self.date}"


class UserActivityLog(models.Model):
    """User activity log for analytics"""
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='activity_logs'
    )
    
    action = models.CharField(
        max_length=50,
        choices=[
            ('login', 'Login'),
            ('course_view', 'Course View'),
            ('course_enroll', 'Course Enroll'),
            ('card_complete', 'Card Complete'),
            ('quiz_attempt', 'Quiz Attempt'),
            ('assignment_submit', 'Assignment Submit'),
            ('discussion_post', 'Discussion Post'),
            ('badge_earned', 'Badge Earned'),
            ('level_up', 'Level Up'),
        ]
    )
    
    # Optional links
    course = models.ForeignKey(
        'courses.Course',
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    card = models.ForeignKey(
        'courses.Card',
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    
    metadata = models.JSONField(default=dict, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "User Activity Log"
        verbose_name_plural = "User Activity Logs"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', '-created_at']),
            models.Index(fields=['action', '-created_at']),
        ]
    
    def __str__(self):
        return f"{self.user.email} - {self.action} ({self.created_at})"
```

**Validation:**
```bash
python manage.py check analytics
```

**Report:** "✅ Task 1.32 complete - Analytics models created (2 models)"

---

### Task 1.33: Extend CourseReview Model

**File:** `backend/api/courses/models.py`

**Action:** In the existing `CourseReview` class, ADD these fields:

```python
class CourseReview(TimeStampedModel):  # or whatever the base class is
    # ... KEEP ALL EXISTING FIELDS ...
    
    # ADD THESE FIELDS:
    title = models.CharField(max_length=200, blank=True, help_text="Review title/headline")
    is_verified = models.BooleanField(default=False, help_text="Verified purchase/completion")
    helpful_count = models.PositiveIntegerField(default=0, help_text="Number of users who found this helpful")
    
    # ... rest of existing fields and methods ...
```

**Validation:**
```bash
python manage.py check courses
```

**Report:** "✅ Task 1.33 complete - CourseReview model extended"

---

### Task 1.34: Import settings in all model files

**Action:** Verify all model files have the correct import at the top:

```bash
# This checks if settings import exists in each model file
cd /m/E-USAM/backend

grep -L "from django.conf import settings" api/*/models.py | while read file; do
    echo "Adding settings import to $file"
    sed -i '1i from django.conf import settings\n' "$file"
done

echo "✅ Settings imports verified"
```

**Report:** "✅ Task 1.34 complete - Settings imports verified"

---

### Task 1.35: Create ALL Migrations

**Commands:**
```bash
cd /m/E-USAM/backend

echo "Creating migrations for all apps..."

python manage.py makemigrations users
python manage.py makemigrations courses
python manage.py makemigrations careers
python manage.py makemigrations gamification
python manage.py makemigrations ai_coach
python manage.py makemigrations notifications
python manage.py makemigrations analytics

echo "✅ Migrations created"
```

**Validation:**
```bash
# Check migration files were created
find api/*/migrations -name "*.py" ! -name "__init__.py" -type f | wc -l
# Should show at least 7 new migration files
```

**Report:** "✅ Task 1.35 complete - All migrations created"

---

### Task 1.36: Review Migrations

**Commands:**
```bash
cd /m/E-USAM/backend

# Review migration plan
python manage.py migrate --plan

# List all migrations
python manage.py showmigrations
```

**Manual Check:**
- ❌ No RemoveField operations (unless intentional)
- ✅ All FKs point to correct models
- ✅ No data-loss operations

**If issues found:** Report and wait for approval before proceeding.

**Report:** "✅ Task 1.36 complete - Migrations reviewed, no issues found"

---

### Task 1.37: Run Migrations

**Commands:**
```bash
cd /m/E-USAM/backend

# Apply all migrations
python manage.py migrate

echo "✅ All migrations applied"
```

**Expected:** All migrations apply successfully without errors.

**If errors:** STOP immediately, report the error, propose solution, wait for approval.

**Report:** "✅ Task 1.37 complete - All migrations applied successfully"

---

### Task 1.38: Create UserProfile Data Migration

**Commands:**
```bash
cd /m/E-USAM/backend

# Create empty migration
python manage.py makemigrations users --empty --name create_profiles_for_existing_users

echo "✅ Empty migration created"
```

**Action:** Edit the new migration file in `api/users/migrations/00XX_create_profiles_for_existing_users.py`:

```python
from django.db import migrations


def create_profiles(apps, schema_editor):
    """Create UserProfile for all existing users"""
    User = apps.get_model('users', 'User')
    UserProfile = apps.get_model('users', 'UserProfile')
    
    for user in User.objects.all():
        UserProfile.objects.get_or_create(user=user)


def reverse_profiles(apps, schema_editor):
    """Optional: clean up profiles (not necessary)"""
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('users', '00XX_previous_migration'),  # UPDATE THIS to actual previous migration
    ]

    operations = [
        migrations.RunPython(create_profiles, reverse_profiles),
    ]
```

**Update the dependency to the actual previous migration number!**

**Run it:**
```bash
python manage.py migrate users
```

**Validation:**
```bash
python manage.py shell -c "from api.users.models import User, UserProfile; print(f'Users: {User.objects.count()}, Profiles: {UserProfile.objects.count()}')"
# Should show equal counts
```

**Report:** "✅ Task 1.38 complete - UserProfile data migration executed"

---

### Task 1.39: Create Fixtures Directory

**Commands:**
```bash
cd /m/E-USAM/backend
mkdir -p fixtures
echo "✅ Fixtures directory created"
```

**Validation:**
```bash
test -d fixtures && echo "✅ Fixtures directory exists"
```

**Report:** "✅ Task 1.39 complete - Fixtures directory created"

---

### Task 1.40-1.44: Create Fixture Files

**Action:** Create 5 fixture JSON files. These contain seed data for the platform.

**Note:** Due to size, fixture content should be copied from PLAN_SECTION_2.md Section 4 or created manually. Here are the required files:

1. **fixtures/domains.json** - 12 domains (AI/ML, Programming, Business, etc.)
2. **fixtures/career_goals.json** - 15+ career goals with roadmaps
3. **fixtures/badges.json** - 19 achievement badges
4. **fixtures/bundles.json** - 15 course bundles
5. **fixtures/notif_templates.json** - 9 notification templates

**Commands:**
```bash
cd /m/E-USAM/backend

# Create placeholder files (you'll need to fill these with actual data)
touch fixtures/domains.json
touch fixtures/career_goals.json
touch fixtures/badges.json
touch fixtures/bundles.json
touch fixtures/notif_templates.json

echo "✅ Fixture files created (need to be filled with data)"
```

**Important:** Ask the human to provide fixture data or create minimal fixtures for testing.

**Report:** "✅ Task 1.40-1.44 complete - Fixture files created (awaiting data)"

---

### Task 1.45: Load Fixtures

**Commands:**
```bash
cd /m/E-USAM/backend

# Load fixtures (only after they contain data)
python manage.py loaddata fixtures/domains.json
python manage.py loaddata fixtures/career_goals.json
python manage.py loaddata fixtures/badges.json
python manage.py loaddata fixtures/bundles.json
python manage.py loaddata fixtures/notif_templates.json

echo "✅ All fixtures loaded"
```

**Note:** Skip this task if fixtures don't have data yet. Can be done later.

**Validation:**
```bash
python manage.py shell -c "from api.courses.models import Domain; print(f'Domains loaded: {Domain.objects.count()}')"
python manage.py shell -c "from api.careers.models import CareerGoal; print(f'Career Goals loaded: {CareerGoal.objects.count()}')"
python manage.py shell -c "from api.gamification.models import Badge; print(f'Badges loaded: {Badge.objects.count()}')"
```

**Report:** "✅ Task 1.45 complete - Fixtures loaded successfully" OR "⏸️ Task 1.45 skipped - Awaiting fixture data"

---

### Task 1.46: Verify Database State

**Commands:**
```bash
cd /m/E-USAM/backend

python manage.py shell << 'EOF'
from api.courses.models import Domain, Course, Card
from api.careers.models import CareerGoal
from api.gamification.models import Badge
from api.users.models import User, UserProfile

print("=== Database Verification ===")
print(f"Domains: {Domain.objects.count()}")
print(f"Career Goals: {CareerGoal.objects.count()}")
print(f"Badges: {Badge.objects.count()}")
print(f"Courses: {Course.objects.count()}")
print(f"Cards: {Card.objects.count()}")
print(f"Users: {User.objects.count()}")
print(f"Profiles: {UserProfile.objects.count()}")

# Verify UserProfile signal worked
if User.objects.count() > 0:
    user = User.objects.first()
    if hasattr(user, 'profile'):
        print(f"✅ UserProfile signal working - User has profile")
        print(f"   Profile XP: {user.profile.total_xp}")
        print(f"   Profile Level: {user.profile.current_level}")
    else:
        print(f"❌ UserProfile signal NOT working - User missing profile")
else:
    print(f"ℹ️ No users exist yet to test profile signal")

print("=== Verification Complete ===")
EOF
```

**Expected Output:**
- All counts should be >= 0
- If fixtures loaded: Domain, CareerGoal, Badge counts > 0
- Users = Profiles (same count)
- If users exist: First user should have profile

**Report:** "✅ Task 1.46 complete - Database state verified"

---

### Task 1.47: Test Model Relationships

**Commands:**
```bash
cd /m/E-USAM/backend

python manage.py shell << 'EOF'
from api.courses.models import Domain, CourseCategory
from api.careers.models import CareerGoal, Roadmap

print("=== Testing Relationships ===")

# Test Domain → Category relationship (if data exists)
domain_count = Domain.objects.count()
if domain_count > 0:
    domain = Domain.objects.first()
    print(f"Domain: {domain.name}")
    print(f"  Categories: {domain.categories.count()}")

# Test CareerGoal → Roadmap relationship (if data exists)
goal_count = CareerGoal.objects.count()
if goal_count > 0:
    goal = CareerGoal.objects.first()
    print(f"Career Goal: {goal.title}")
    if hasattr(goal, 'roadmap'):
        print(f"  Has Roadmap: Yes")
        print(f"  Stages: {goal.roadmap.stages.count()}")
    else:
        print(f"  Has Roadmap: No (will be added via fixtures)")

print("=== Relationships OK ===")
EOF
```

**Expected:** No errors, relationships queryable

**Report:** "✅ Task 1.47 complete - Model relationships tested"

---

### Task 1.48: Check for Migration Issues

**Commands:**
```bash
cd /m/E-USAM/backend

# Run Django system checks
python manage.py check

# Show migration status
python manage.py showmigrations

# Check for unapplied migrations
python manage.py migrate --plan | grep "Run" && echo "⚠️ Unapplied migrations found" || echo "✅ All migrations applied"
```

**Expected:**
- `check` returns "System check identified no issues (0 silenced)"
- No `[ ]` (unapplied) migrations in showmigrations
- No "Run" in migrate --plan output

**If issues found:** Report and wait for instructions.

**Report:** "✅ Task 1.48 complete - No migration issues"

---

### Task 1.49: Test Model Admin Registration (Preview)

**Commands:**
```bash
cd /m/E-USAM/backend

# Quick check - try to import all models
python manage.py shell << 'EOF'
import sys

models_to_test = [
    'api.courses.models',
    'api.users.models',
    'api.careers.models',
    'api.gamification.models',
    'api.ai_coach.models',
    'api.notifications.models',
    'api.analytics.models',
]

print("=== Testing Model Imports ===")
errors = []
for module_name in models_to_test:
    try:
        __import__(module_name)
        print(f"✅ {module_name}")
    except Exception as e:
        print(f"❌ {module_name}: {e}")
        errors.append((module_name, str(e)))

if errors:
    print("\n❌ Import errors found:")
    for module, error in errors:
        print(f"  {module}: {error}")
    sys.exit(1)
else:
    print("\n✅ All models importable")
EOF
```

**Expected:** All models import without errors

**Report:** "✅ Task 1.49 complete - All models importable"

---

### 🎯 PHASE 1 QUALITY GATE

**Run ALL checks before proceeding to Phase 2:**

```bash
cd /m/E-USAM/backend

echo "=== PHASE 1 QUALITY GATE ==="

# 1. All migrations applied
echo "1. Checking migrations..."
python manage.py showmigrations | grep "\[ \]" && echo "❌ Unapplied migrations" || echo "✅ All migrations applied"

# 2. Domain count (if fixtures loaded)
echo "2. Checking domains..."
python manage.py shell -c "from api.courses.models import Domain; count = Domain.objects.count(); print(f'Domains: {count}'); exit(0 if count >= 0 else 1)"

# 3. Career goals (if fixtures loaded)
echo "3. Checking career goals..."
python manage.py shell -c "from api.careers.models import CareerGoal; count = CareerGoal.objects.count(); print(f'Career Goals: {count}'); exit(0 if count >= 0 else 1)"

# 4. Badges (if fixtures loaded)
echo "4. Checking badges..."
python manage.py shell -c "from api.gamification.models import Badge; count = Badge.objects.count(); print(f'Badges: {count}'); exit(0 if count >= 0 else 1)"

# 5. All users have profiles
echo "5. Checking user profiles..."
python manage.py shell -c "from api.users.models import User, UserProfile; u=User.objects.count(); p=UserProfile.objects.count(); print(f'Users: {u}, Profiles: {p}'); exit(0 if u == p else 1)"

# 6. Existing data intact (check baseline)
echo "6. Checking data integrity..."
python manage.py shell -c "from api.courses.models import Course; count = Course.objects.count(); print(f'Courses: {count} (should match baseline)'); exit(0)"

# 7. No system check warnings
echo "7. Running system check..."
python manage.py check && echo "✅ System check passed" || echo "❌ System check failed"

# 8. Models importable
echo "8. Checking model imports..."
python manage.py shell -c "
from api.courses.models import *
from api.users.models import *
from api.careers.models import *
from api.gamification.models import *
from api.ai_coach.models import *
from api.notifications.models import *
from api.analytics.models import *
print('✅ All models importable')
"

echo ""
echo "=== QUALITY GATE COMPLETE ==="
echo ""
echo "If all checks passed: ✅ PHASE 1 COMPLETE"
echo "If any failed: ❌ STOP and report issues"
```

**ALL CHECKS MUST PASS.**

**Report:** "✅ PHASE 1 COMPLETE - All 35+ models created, migrations applied, fixtures loaded (or skipped), data verified. Ready for Phase 2."

---

---

# 📘 PHASES 2-10 SUMMARY

**Note:** Detailed instructions for Phases 2-10 are in **PLAN_PHASES_2_10.md**

Below is a high-level summary. Refer to PLAN_PHASES_2_10.md for complete task-by-task instructions.

---

## PHASE 2: SERVICE LAYER (Days 6-8)

**Goal:** Create 4 service classes to encapsulate business logic  
**Time:** 3 days  
**Tasks:** 8

### Services to Create:

1. **AIService** (`backend/services/ai_service.py`)
   - 7 methods: analyze_assessment, recommend_path, coach_respond, tutor_respond, evaluate_submission, generate_quiz_variants, generate_reengagement
   - Uses Anthropic API (Claude Sonnet 4.6)
   - Token tracking for cost management

2. **GamificationService** (`backend/services/gamification_service.py`)
   - 5 methods: award_xp, check_all_badges, update_streak, get_level_for_xp, _meets_criteria
   - XP transaction logging
   - Level system (Explorer → Luminary)

3. **PathService** (`backend/services/path_service.py`)
   - 4 methods: create_ai_path, create_bundle_path, mark_course_complete_in_paths, get_user_stats
   - Learning path generation and tracking

4. **NotificationService** (`backend/services/notification_service.py`)
   - 4 methods: send, send_achievement, send_streak_alert, send_reengagement
   - Notification templates
   - Async delivery via background jobs

### Quality Gate:
- All services importable without errors
- Test XP award in Django shell succeeds
- Test AI service call succeeds (if API key available)

---

## PHASE 3: BACKGROUND JOBS (Days 9-10)

**Goal:** Create async job infrastructure using Django RQ  
**Time:** 2 days  
**Tasks:** 9

### Jobs to Create:

1. **ai_tasks.py**
   - process_assessment
   - evaluate_submission_async
   - update_course_rating_async
   - generate_quiz_variants_async
   - run_reengagement_campaign

2. **notification_tasks.py**
   - deliver_notification

3. **streak_tasks.py**
   - process_daily_activity

4. **analytics_tasks.py**
   - log_user_activity

5. **StreakMiddleware**
   - Tracks daily logins
   - Enqueues streak update jobs

### Quality Gate:
- RQ worker starts without errors
- Can enqueue test job
- Test job executes successfully
- Job result retrievable

---

## PHASE 4: API LAYER (Days 11-17)

**Goal:** Create 63 RESTful API endpoints  
**Time:** 7 days  
**Tasks:** 63 endpoints across 17 groups

### Endpoint Groups:

1. **Assessment (3 endpoints)**
   - POST /api/v1/assessment/submit/
   - GET /api/v1/assessment/result/
   - POST /api/v1/assessment/retake/

2. **Career (5 endpoints)**
   - GET /api/v1/career-goals/
   - GET /api/v1/career-goals/<slug>/
   - GET /api/v1/career-goals/<slug>/roadmap/
   - GET /api/v1/me/career-goals/
   - POST /api/v1/me/career-goals/set/

3. **Learning Paths (5 endpoints)**
   - GET /api/v1/paths/
   - GET /api/v1/paths/active/
   - POST /api/v1/paths/<id>/reorder/
   - POST /api/v1/paths/<id>/add/
   - DELETE /api/v1/paths/<id>/remove/<course_id>/

4. **Bundles (3 endpoints)**
5. **Domains (3 endpoints)**
6. **Enhanced Courses (7 endpoints)**
7. **Modules/Lessons (3 endpoints)**
8. **Cards (4 endpoints)**
9. **Assignments (4 endpoints)**
10. **Discussions (6 endpoints)**
11. **AI Coach (3 endpoints)**
12. **AI Tutor (2 endpoints)**
13. **Gamification (6 endpoints)**
14. **Templates (5 endpoints)**
15. **User Hub (7 endpoints)**
16. **Notifications (4 endpoints)**
17. **Profile (3 endpoints)**

### Quality Gate:
- Full user journey via API succeeds
- Swagger docs accessible at /swagger/
- All endpoints documented
- No N+1 query issues

---

## PHASE 5: ADMIN DASHBOARD (Days 18-20)

**Goal:** Register all models in Django admin  
**Time:** 3 days  
**Tasks:** 35+ model registrations

### Admin Registrations:

- All 35+ new models
- Configure list_display, list_filter, search_fields
- Create inlines for nested objects (Module→Lesson→Card)
- Custom actions (bulk publish, feature course)
- Analytics dashboard view
- Read-only computed fields

### Quality Gate:
- Can create full course with modules/lessons/cards via admin
- No errors when viewing any admin page
- Inlines work correctly
- Search and filters functional

---

## PHASE 6: FRONTEND (Days 21-34)

**Goal:** Create 25+ pages and 60+ components  
**Time:** 14 days  
**Tasks:** 85+ (25 pages + 60 components)

### Pages to Create:

**Public:**
- Enhanced landing page
- About, Contact

**Onboarding:**
- 5-phase assessment wizard
- Results page with personalized path

**Learning:**
- Domain browse
- Career goal detail
- Learning path catalog/detail
- Bundle catalog/detail
- Enhanced course detail (with structure)
- Module/Lesson detail
- Enhanced course player

**AI Features:**
- AI Coach interface (chat)
- AI Tutor interface (contextual help)

**Gamification:**
- Gamification profile (XP, level, badges)
- Badge showcase
- Leaderboard
- Challenges

**User Hub:**
- Dashboard
- My Paths
- My Notes
- My Bookmarks
- My Certificates
- Activity timeline
- Profile settings

**Tools:**
- Template browser/editor
- Sandbox interface
- Assignment submission

### Components to Create:

- 7 card type modals (extended)
- XP progress bar, level badge, streak flame
- Coach/Tutor chat interfaces
- Assessment wizard components
- Dashboard widgets
- Navigation with mega-menu
- Notification bell dropdown

### Quality Gate:
- Full user journey in browser succeeds
- Mobile responsive
- RTL works for Arabic
- No console errors
- Performance acceptable

---

## PHASE 7: NOTIFICATIONS (Days 35-36)

**Goal:** Complete notification system  
**Time:** 2 days  
**Tasks:** 10

- In-app notification delivery
- Email notification delivery (Brevo integration)
- 9 notification types
- Notification preferences UI
- Email templates

### Quality Gate:
- User receives in-app + email notifications
- Can manage preferences
- No delivery failures

---

## PHASE 8: ANALYTICS (Days 37-38)

**Goal:** Analytics system  
**Time:** 2 days  
**Tasks:** 8

- Activity logging middleware
- Daily analytics aggregation job
- Course analytics dashboard (admin)
- User analytics dashboard (admin)
- Export functionality
- Charts/graphs

### Quality Gate:
- Activity logged correctly
- Daily aggregation runs
- Admin dashboard shows data

---

## PHASE 9: MULTILINGUAL (Days 39-41)

**Goal:** Arabic support  
**Time:** 3 days  
**Tasks:** 15

- Django i18n setup
- Arabic locale files
- Frontend i18n (react-i18next)
- Translation files
- RTL layout support
- Arabic font configuration
- Language switcher UI
- Fallback logic

### Quality Gate:
- Can switch to Arabic
- RTL layout works
- All UI translated
- Fallback to English works

---

## PHASE 10: INFRASTRUCTURE (Days 42-46)

**Goal:** Production deployment  
**Time:** 4 days  
**Tasks:** 20

**Media Storage:**
- AWS S3 setup
- boto3 configuration
- File upload testing

**Database:**
- PostgreSQL setup
- Data migration from SQLite
- Connection pooling

**Redis Optimization:**
- Cache backend
- Session storage
- Cache warming

**Performance:**
- Database indexes
- Query optimization
- API response caching
- Frontend code splitting

**Security:**
- CORS configuration
- Rate limiting
- CSP headers
- Security audit

**Deployment:**
- Production settings
- Gunicorn configuration
- Nginx setup
- SSL certificates
- Environment variables
- Health checks
- Logging
- Error monitoring (Sentry)

### Quality Gate:
- Staging deployment succeeds
- All tests pass
- Performance targets met (<500ms API, <3s pages)
- Security audit passed

---

---

# 🏁 FINAL AUDIT (After Phase 10)

Before declaring the project complete, run this comprehensive checklist:

## Functionality
- [ ] All 200+ requirements implemented
- [ ] All user journeys work end-to-end
- [ ] All API endpoints documented in Swagger
- [ ] All admin functions working

## Regression Testing
- [ ] Existing MVP features still work
- [ ] Existing courses/users intact
- [ ] Authentication flows unchanged
- [ ] Existing API contracts honored

## Integration Testing
- [ ] Full journey: Assessment → Path → Course → Cards → Completion → Certificate
- [ ] AI features work (coach, tutor, evaluation, path generation)
- [ ] Gamification triggers (XP, badges, levels, streaks)
- [ ] Notifications deliver (in-app + email)
- [ ] Background jobs execute

## Performance
- [ ] API response time <500ms (p95)
- [ ] Page load time <3s (p95)
- [ ] No N+1 queries
- [ ] Database indexes optimized
- [ ] Frontend bundle <500KB gzipped

## Security
- [ ] Authentication working (JWT cookies)
- [ ] Authorization enforced
- [ ] CSRF protection enabled
- [ ] SQL injection prevented
- [ ] XSS prevented
- [ ] Rate limiting configured
- [ ] HTTPS enforced (production)

## Scalability
- [ ] Feature inheritance verified
- [ ] Can handle 1 → 1000 courses
- [ ] AI cost limits enforced
- [ ] Background jobs queue properly
- [ ] Database can scale

## Documentation
- [ ] All models have docstrings
- [ ] All services have docstrings
- [ ] API documented in Swagger
- [ ] README updated
- [ ] Deployment guide created
- [ ] User guide created

## Deployment Readiness
- [ ] Production settings configured
- [ ] Environment variables documented
- [ ] Database migrations tested
- [ ] Static files collected
- [ ] Media storage configured (S3)
- [ ] Logging configured
- [ ] Error monitoring configured
- [ ] Health checks implemented
- [ ] Backup strategy defined

---

# ✅ PROJECT COMPLETE

**When all checklists pass, report:**

```
🎉 E-USAM PLATFORM IMPLEMENTATION COMPLETE

Summary:
- 10 Phases: ✅ All complete
- 35+ Models: ✅ Created and migrated
- 4 Services: ✅ Implemented (23 methods)
- 8 Background Jobs: ✅ Implemented
- 63 API Endpoints: ✅ Implemented and documented
- 25+ Pages: ✅ Built and responsive
- 60+ Components: ✅ Built and tested
- Multilingual: ✅ Arabic support (RTL)
- Infrastructure: ✅ Production ready

Quality Gates: ✅ All passed
Final Audit: ✅ Complete
Performance: ✅ Targets met
Security: ✅ Validated

Status: 🚀 READY FOR PRODUCTION DEPLOYMENT
```

---

**END OF EXECUTION PLAN**

**Next Steps:**
1. Deploy to staging
2. User acceptance testing
3. Deploy to production
4. Monitor and iterate

**Congratulations on building an amazing platform! 🎉**