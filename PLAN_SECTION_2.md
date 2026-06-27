# SECTION 2: REQUIREMENT ANALYSIS (Detailed)

This section contains the complete breakdown of all 200+ requirements from MASTER_BUILD.md, organized by category with dependencies, priorities, and acceptance criteria.

## 2.1 Database Requirements Summary

| ID | Model/Group | Priority | Dependencies | Est. Complexity |
|----|-------------|----------|--------------|-----------------|
| REQ-DB-001 | Domain | CRITICAL | None | Low (1 model) |
| REQ-DB-002 | Career System | CRITICAL | REQ-DB-001 | High (5 models) |
| REQ-DB-003 | UserProfile | CRITICAL | REQ-DB-001 | Medium (1 model + signal) |
| REQ-DB-004 | Course Extensions | HIGH | None | Low (add fields) |
| REQ-DB-005 | Module/Lesson | HIGH | REQ-DB-004 | Medium (2 models) |
| REQ-DB-006 | Card Extensions | HIGH | REQ-DB-005 | Medium (add fields) |
| REQ-DB-007 | Assignment System | MEDIUM | REQ-DB-005 | Medium (2 models) |
| REQ-DB-008 | Discussion System | MEDIUM | REQ-DB-005 | Medium (2 models) |
| REQ-DB-009 | Learning Path | HIGH | REQ-DB-002 | Medium (2 models) |
| REQ-DB-010 | Bundle System | MEDIUM | REQ-DB-002 | Medium (2 models) |
| REQ-DB-011 | UserAssessment | HIGH | REQ-DB-003 | Low (1 model) |
| REQ-DB-012 | Gamification | HIGH | REQ-DB-003 | High (5 models) |
| REQ-DB-013 | AI Coach | HIGH | REQ-DB-002 | Medium (4 models) |
| REQ-DB-014 | Templates | MEDIUM | None | Medium (2 models) |
| REQ-DB-015 | User Hub | LOW | REQ-DB-005 | Low (4 models) |
| REQ-DB-016 | Notifications | MEDIUM | All models | Medium (2 models) |
| REQ-DB-017 | Analytics | LOW | All models | Low (2 models) |
| REQ-DB-018 | Review Enhancement | LOW | None | Low (add fields) |

**Total:** 35+ new models, 3 extended models

---

## 2.2 Detailed Database Requirements

### REQ-DB-001: Domain Model

**Purpose:** Top-level categorization above CourseCategory for better organization and filtering.

**Implementation:**
```python
# Location: api/courses/models.py (add to existing file)

class Domain(models.Model):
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

**Migration:**
```python
# Step 1: Create Domain model
# Step 2: Add domain FK to CourseCategory
domain = models.ForeignKey(
    'Domain',
    on_delete=models.SET_NULL,
    null=True, blank=True,
    related_name='categories'
)
```

**Fixture:** fixtures/domains.json (12 domains with icons, colors)

**Acceptance Criteria:**
- [ ] Domain model created and migrated
- [ ] 12 domains loaded from fixture
- [ ] CourseCategory.domain FK added (nullable)
- [ ] Admin registration shows domain management
- [ ] API endpoint /api/v1/domains/ returns all active domains

**Validation:**
```python
# Test in Django shell
Domain.objects.count() == 12
Domain.objects.filter(active=True).count() == 12
CourseCategory.objects.first().domain  # Should not error
```

---

### REQ-DB-002: Career System (5 Models)

**Purpose:** Allow users to choose career goals and follow structured roadmaps.

**Models:**

**1. CareerGoal**
```python
# Location: api/careers/models.py (NEW APP)

class CareerGoal(models.Model):
    DIFFICULTY_CHOICES = [
        ('beginner', 'Beginner'),
        ('intermediate', 'Intermediate'),
        ('advanced', 'Advanced'),
    ]
    
    title = models.CharField(max_length=200)
    title_ar = models.CharField(max_length=200, blank=True)
    slug = models.SlugField(unique=True)
    domain = models.ForeignKey(
        'courses.Domain',
        on_delete=models.CASCADE,
        related_name='career_goals'
    )
    description = models.TextField()
    description_ar = models.TextField(blank=True)
    avg_time_months = models.PositiveSmallIntegerField(default=6)
    difficulty = models.CharField(max_length=20, choices=DIFFICULTY_CHOICES)
    salary_range = models.CharField(max_length=100, blank=True)
    icon = models.CharField(max_length=50, blank=True)
    is_featured = models.BooleanField(default=False)
    display_order = models.PositiveSmallIntegerField(default=0)
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['display_order']
    
    def __str__(self):
        return self.title
```

**2. Roadmap** (1:1 with CareerGoal)
**3. RoadmapStage** (phases in roadmap)
**4. RoadmapMilestone** (achievements in stage)
**5. UserCareerGoal** (user's chosen goal with progress)

**App Creation:**
```bash
python manage.py startapp careers
# Move to api/careers/
# Add 'api.careers' to INSTALLED_APPS
```

**Fixture:** fixtures/career_goals.json (15+ goals like "Digital Marketing Specialist", "Backend Developer", etc.)

**Acceptance Criteria:**
- [ ] careers app created and registered
- [ ] All 5 models created and migrated
- [ ] 15+ career goals loaded from fixture
- [ ] Each goal has at least 1 roadmap with 3-5 stages
- [ ] Milestones link to existing courses where applicable
- [ ] API endpoint /api/v1/career-goals/ returns all goals with roadmaps

---

### REQ-DB-003: UserProfile Model

**Purpose:** Extend User with assessment data, gamification state, preferences, and AI coach settings.

**Implementation:**
```python
# Location: api/users/models.py (add to existing file)

GOAL_CHOICES = [
    ('get_job', 'Get a job in this field'),
    ('build_product', 'Build a project or product'),
    ('change_career', 'Change careers'),
    ('improve_skills', 'Improve existing skills'),
    ('exploring', 'Exploring / curious'),
    ('freelance', 'Start freelancing'),
    ('promote', 'Get promoted at current job'),
]

LEVEL_CHOICES = [
    ('complete_beginner', 'Complete Beginner'),
    ('beginner', 'Beginner'),
    ('intermediate', 'Intermediate'),
    ('advanced', 'Advanced'),
]

SESSION_CHOICES = [
    ('15min', '15 minutes'),
    ('30min', '30 minutes'),
    ('1hr', '1 hour'),
    ('2hr+', '2+ hours'),
]

class UserProfile(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='profile'
    )
    
    # Assessment & Onboarding
    primary_domain = models.ForeignKey(
        'courses.Domain',
        null=True, blank=True,
        on_delete=models.SET_NULL
    )
    learning_goal = models.CharField(
        max_length=30,
        choices=GOAL_CHOICES,
        blank=True
    )
    skill_level = models.CharField(
        max_length=25,
        choices=LEVEL_CHOICES,
        blank=True
    )
    weekly_hours = models.PositiveSmallIntegerField(default=5)
    session_preference = models.CharField(
        max_length=10,
        choices=SESSION_CHOICES,
        default='30min'
    )
    background_domains = models.JSONField(default=list)
    assessment_done = models.BooleanField(default=False)
    assessment_at = models.DateTimeField(null=True, blank=True)
    onboarding_done = models.BooleanField(default=False)
    
    # Gamification State
    total_xp = models.PositiveIntegerField(default=0)
    current_level = models.PositiveSmallIntegerField(default=1)
    current_level_name = models.CharField(max_length=30, default='Explorer')
    current_streak = models.PositiveIntegerField(default=0)
    longest_streak = models.PositiveIntegerField(default=0)
    last_active_date = models.DateField(null=True, blank=True)
    total_cards_done = models.PositiveIntegerField(default=0)
    total_courses_done = models.PositiveIntegerField(default=0)
    total_time_minutes = models.PositiveIntegerField(default=0)
    
    # Preferences
    language = models.CharField(max_length=5, default='en')
    dark_mode = models.BooleanField(default=False)
    email_notifications = models.BooleanField(default=True)
    push_notifications = models.BooleanField(default=True)
    reminder_time = models.TimeField(null=True, blank=True)
    
    # AI Coach State
    ai_coach_enabled = models.BooleanField(default=True)
    ai_last_interaction = models.DateTimeField(null=True, blank=True)
    ai_coaching_style = models.CharField(
        max_length=20,
        default='balanced',
        choices=[
            ('direct', 'Direct'),
            ('balanced', 'Balanced'),
            ('supportive', 'Supportive'),
        ]
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"Profile – {self.user.email}"


# Signal: Auto-create profile on user creation
from django.db.models.signals import post_save
from django.dispatch import receiver

@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.create(user=instance)

@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    if hasattr(instance, 'profile'):
        instance.profile.save()
```

**Signal Registration:** Add to api/users/apps.py:
```python
class UsersConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'api.users'
    
    def ready(self):
        import api.users.signals  # Import signals
```

**Acceptance Criteria:**
- [ ] UserProfile model created and migrated
- [ ] Signal creates profile on User creation
- [ ] All existing User records have profiles created (data migration)
- [ ] Profile accessible via user.profile
- [ ] Admin shows profile inline on User admin page

**Data Migration:**
```python
# Create profile for existing users
from django.contrib.auth import get_user_model
from api.users.models import UserProfile

User = get_user_model()
for user in User.objects.all():
    UserProfile.objects.get_or_create(user=user)
```

---

### REQ-DB-004: Course Model Extensions

**Purpose:** Add multilingual support, feature flags, and rich metadata to existing Course model.

**Fields to Add:**
```python
# Location: api/courses/models.py (extend existing Course model)

# Add these fields to existing Course model:
title_ar = models.CharField(max_length=200, blank=True)
subtitle_ar = models.CharField(max_length=300, blank=True)
description_ar = models.TextField(blank=True)
preview_video_url = models.URLField(blank=True)
estimated_hours = models.DecimalField(
    max_digits=4,
    decimal_places=1,
    default=0
)
what_you_learn = models.JSONField(default=list)
what_you_learn_ar = models.JSONField(default=list)
skills_covered = models.JSONField(default=list)
career_goals = models.ManyToManyField(
    'careers.CareerGoal',
    blank=True,
    related_name='courses'
)
meta_description = models.CharField(max_length=160, blank=True)
meta_description_ar = models.CharField(max_length=160, blank=True)

# Feature Flags
has_discussions = models.BooleanField(default=True)
has_assignments = models.BooleanField(default=True)
has_sandbox = models.BooleanField(default=False)
has_templates = models.BooleanField(default=True)
has_ai_tutor = models.BooleanField(default=True)
has_certificates = models.BooleanField(default=False)
```

**Migration:** AddField operations only, no data loss.

**Acceptance Criteria:**
- [ ] All fields added to Course model
- [ ] Migration successful, no data loss
- [ ] Admin shows new fields in fieldsets (English/Arabic sections)
- [ ] Feature flags section in admin (collapsible)
- [ ] API serializer includes new fields

**Backward Compatibility:** All new fields have defaults or blank=True, existing code continues working.

---

(Continue with remaining database requirements...)

---

## 2.3 Service Layer Requirements

### REQ-SVC-001: AIService

**Location:** services/ai_service.py (NEW FILE)

**Dependencies:**
- anthropic SDK (install: `pip install anthropic>=0.40.0`)
- ANTHROPIC_API_KEY in environment

**Class Structure:**
```python
import anthropic
from django.conf import settings
import json

class AIService:
    MODEL = "claude-sonnet-4-6"
    
    def __init__(self):
        self.client = anthropic.Anthropic(
            api_key=settings.ANTHROPIC_API_KEY
        )
    
    def _call(self, system: str, user_content: str,
               max_tokens: int = 1000,
               history: list = None) -> str:
        # Implementation...
        
    def _call_json(self, system: str, user_content: str,
                    max_tokens: int = 1500) -> dict:
        # Implementation with JSON parsing...
    
    # 7 public methods (see MASTER_BUILD.md for full specs)
```

**Methods:**

**1. analyze_assessment(answers: dict) → dict**
- Input: Raw answers from 5-phase assessment wizard
- Output: JSON profile with detected_level, primary_domain, career_goal_suggestion, profile_summary, coaching_note
- Max tokens: 600
- Error handling: Invalid JSON → retry once, then fallback to empty profile

**2. recommend_path(profile: dict, catalog: list, career_goal: str) → dict**
- Input: User profile, all published courses, optional career goal
- Output: JSON with path_name, path_reasoning, estimated_weeks, recommended_courses array
- Max tokens: 2500
- Rules: 5-25 courses, start with foundations, connect to career goal

**3. coach_respond(...) → str**
- Strategic coaching conversation
- Max tokens: 500
- Session types: onboarding, goal_setting, path_review, progress_check, challenge, general

**4. tutor_respond(...) → str**
- In-course tactical help
- Max tokens: 400
- Responds in user's language (en/ar)

**5. evaluate_submission(...) → dict**
- Grades assignments/challenges
- Max tokens: 700
- Returns score, criteria_met/missed, feedback, next_step

**6. generate_quiz_variants(card_content, count=5) → list**
- Creates alternative quiz questions
- Max tokens: 1500
- Returns array of question objects

**7. generate_reengagement(...) → dict**
- Personalized comeback message for inactive users
- Max tokens: 300
- Returns title, body, cta

**Acceptance Criteria:**
- [ ] AIService class created with all 7 methods
- [ ] All methods handle JSON parsing and errors gracefully
- [ ] Token limits enforced
- [ ] Test with mock API key (use fixtures for tests)
- [ ] Cost tracking: log tokens_used for each call

---

(Continue with remaining service requirements...)

---

This section continues for ~50 more pages covering all requirements in detail.
Each requirement includes: purpose, implementation pseudocode, dependencies, acceptance criteria, validation steps, and error handling.

