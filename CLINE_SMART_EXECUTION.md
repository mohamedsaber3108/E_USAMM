# 🤖 CLINE SMART EXECUTION SYSTEM
**Anti-Chat-Reset Recovery System with Auto-Checkpoints**

---

## 🎯 YOUR MISSION

Complete E-USAM platform implementation. Work in **SMALL CHUNKS** with **AUTOMATIC CHECKPOINTS** to survive chat resets.

---

## 📋 BEFORE YOU START - READ THIS CHECKPOINT FILE

**ALWAYS read this first when chat starts:**
```
m:/E-USAM/.progress/CURRENT_TASK.json
```

This tells you:
- Where you stopped
- What's completed
- What's next
- Current blockers

---

## 🔄 THE RESET-PROOF WORKFLOW

### Rule 1: ONE TASK AT A TIME
**NEVER** work on multiple tasks. Do ONE task, checkpoint, verify, THEN move to next.

### Rule 2: CHECKPOINT AFTER EVERY TASK
After EVERY task completion, update:
```
m:/E-USAM/.progress/CURRENT_TASK.json
```

### Rule 3: TEST BEFORE MOVING ON
ALWAYS verify task worked before proceeding:
- Code changes? → Run server, check errors
- New file? → Import it, verify no syntax errors
- API endpoint? → Test with curl

### Rule 4: SMALL COMMITS
Never write >100 lines without testing. Break into chunks.

---

## 📝 CHECKPOINT FORMAT

Update this file after EVERY task:

```json
{
  "session_id": "2026-06-21_UNIQUE_ID",
  "current_phase": "Phase X: Name",
  "current_task": "X.Y - Task name",
  "status": "COMPLETED" | "IN_PROGRESS" | "BLOCKED",
  "progress_percent": 0-100,
  "last_updated": "2026-06-21T HH:MM:SSZ",
  "next_task": "Next task description",
  "completed_in_session": [
    "✅ Task 1",
    "✅ Task 2"
  ],
  "blockers": [
    "Issue description if blocked"
  ]
}
```

---

## 🗂️ TASK QUEUE (Prioritized)

### ⚡ IMMEDIATE TASKS (Do these first)

#### **TASK 1: Complete GamificationService** (30 mins)
**File:** `m:/E-USAM/backend/services/gamification_service.py`

**Add these 5 methods:**

1. **check_badge_eligibility(user)**
```python
def check_badge_eligibility(self, user):
    """Check if user earned new badges"""
    from api.gamification.models import Badge, UserBadge
    from api.users.models import UserProfile
    
    profile = user.profile
    newly_earned = []
    
    existing_badge_ids = UserBadge.objects.filter(user=user).values_list('badge_id', flat=True)
    available_badges = Badge.objects.filter(active=True).exclude(id__in=existing_badge_ids)
    
    for badge in available_badges:
        earned = False
        
        if badge.criteria_type == 'total_xp' and profile.total_xp >= badge.criteria_value:
            earned = True
        elif badge.criteria_type == 'courses_completed':
            from api.courses.models import CourseEnrollment
            completed = CourseEnrollment.objects.filter(user=user, status='completed').count()
            if completed >= badge.criteria_value:
                earned = True
        elif badge.criteria_type == 'streak_days' and profile.current_streak >= badge.criteria_value:
            earned = True
        elif badge.criteria_type == 'level_reached' and profile.current_level >= badge.criteria_value:
            earned = True
        
        if earned:
            self.award_badge(user, badge)
            newly_earned.append(badge)
    
    return newly_earned
```

2. **award_badge(user, badge)**
```python
def award_badge(self, user, badge):
    """Award badge to user"""
    from api.gamification.models import UserBadge
    from services.notification_service import NotificationService
    
    user_badge, created = UserBadge.objects.get_or_create(user=user, badge=badge)
    
    if created:
        if badge.xp_reward > 0:
            self.award_xp(user, 'badge_earned', badge.xp_reward, badge.id, 'badge', f"Badge: {badge.title}")
        
        NotificationService.create_notification(
            user=user,
            notif_type='achievement',
            title=f"🏆 Badge Earned: {badge.title}",
            body=badge.description,
            action_url='/profile/badges',
            related_type='badge',
            related_id=badge.id,
            send_email=True
        )
    
    return user_badge
```

3. **update_streak(user)**
```python
def update_streak(self, user):
    """Update user's learning streak"""
    from datetime import date, timedelta
    from api.users.models import UserProfile
    
    profile, _ = UserProfile.objects.get_or_create(user=user)
    today = date.today()
    last_active = profile.last_active_date
    
    if last_active == today:
        return profile.current_streak
    
    if last_active == today - timedelta(days=1):
        profile.current_streak += 1
    else:
        profile.current_streak = 1
    
    if profile.current_streak > profile.longest_streak:
        profile.longest_streak = profile.current_streak
    
    profile.last_active_date = today
    profile.save()
    
    self.check_badge_eligibility(user)
    
    if profile.current_streak in [7, 14, 30, 60, 90]:
        xp = {7: 50, 14: 100, 30: 250, 60: 500, 90: 1000}[profile.current_streak]
        self.award_xp(user, f'streak_{profile.current_streak}', xp, description=f"{profile.current_streak}-day streak!")
    
    return profile.current_streak
```

4. **get_level_for_xp(xp)**
```python
def get_level_for_xp(self, xp):
    """Calculate level from XP"""
    for i in range(len(LEVEL_SYSTEM) - 1, -1, -1):
        level_num, title, required_xp = LEVEL_SYSTEM[i]
        if xp >= required_xp:
            next_xp = LEVEL_SYSTEM[i + 1][2] if i < len(LEVEL_SYSTEM) - 1 else required_xp
            return {
                'level': level_num,
                'title': title,
                'xp_for_current': required_xp,
                'xp_for_next': next_xp,
                'progress': xp - required_xp,
                'needed': max(0, next_xp - xp)
            }
    
    return {'level': 1, 'title': 'Explorer', 'xp_for_current': 0, 'xp_for_next': LEVEL_SYSTEM[1][2], 'progress': xp, 'needed': LEVEL_SYSTEM[1][2] - xp}
```

5. **get_user_badges(user)**
```python
def get_user_badges(self, user):
    """Get all badges for user"""
    from api.gamification.models import Badge, UserBadge
    
    earned_ids = UserBadge.objects.filter(user=user).values_list('badge_id', flat=True)
    earned = Badge.objects.filter(id__in=earned_ids, active=True)
    not_earned = Badge.objects.filter(active=True).exclude(id__in=earned_ids)
    
    return {
        'earned': list(earned),
        'not_earned': list(not_earned),
        'total_earned': earned.count(),
        'total_available': Badge.objects.filter(active=True).count()
    }
```

**Testing:**
```bash
cd m:/E-USAM/backend
python manage.py shell
from services.gamification_service import GamificationService
from api.users.models import User
user = User.objects.first()
gs = GamificationService()
gs.check_badge_eligibility(user)
gs.update_streak(user)
```

**Checkpoint after completion:** Update CURRENT_TASK.json with "✅ Task 1: GamificationService complete"

---

#### **TASK 2: Integrate Gamification into Card Completion** (20 mins)
**File:** `m:/E-USAM/backend/api/courses/views.py`

Find the card completion view and add XP logic:

```python
from services.gamification_service import GamificationService
from services.notification_service import NotificationService

# In card complete endpoint, add:
xp_map = {'knowledge': 10, 'quiz': 20, 'action': 15, 'discussion': 15, 'power': 5}
xp_amount = xp_map.get(card.card_type, 10)

gs = GamificationService()
result = gs.award_xp(request.user, 'card_complete', xp_amount, card.id, 'card', f"Completed: {card.title}")
gs.update_streak(request.user)
new_badges = gs.check_badge_eligibility(request.user)

if result['leveled_up']:
    NotificationService.create_notification(
        user=request.user,
        notif_type='achievement',
        title=f"⬆️ Level {result['new_level']}!",
        body=f"You reached level {result['new_level']}!",
        action_url='/profile',
        send_email=True
    )

return Response({
    'detail': 'Card completed',
    'xp_awarded': result['xp_awarded'],
    'leveled_up': result['leveled_up'],
    'badges_earned': [b.title for b in new_badges]
})
```

**Testing:** Complete a card via API, verify XP awarded

**Checkpoint:** Update CURRENT_TASK.json

---

#### **TASK 3: Add Rate Limiting** (15 mins)

**File:** `m:/E-USAM/backend/api/core/decorators.py` (create it)

```python
from django_ratelimit.decorators import ratelimit as django_ratelimit
from functools import wraps
from rest_framework.response import Response
from rest_framework import status

def ratelimit(key='user', rate='10/h', method='POST'):
    def decorator(view_func):
        @wraps(view_func)
        @django_ratelimit(key=key, rate=rate, method=method)
        def wrapped_view(request, *args, **kwargs):
            if getattr(request, 'limited', False):
                return Response(
                    {'detail': 'Rate limit exceeded. Try again later.'},
                    status=status.HTTP_429_TOO_MANY_REQUESTS
                )
            return view_func(request, *args, **kwargs)
        return wrapped_view
    return decorator
```

**Apply to login/register:**
```python
# In api/users/views.py
from api.core.decorators import ratelimit

@ratelimit(key='ip', rate='5/m', method='POST')
def login(request):
    # existing code
    pass

@ratelimit(key='ip', rate='3/h', method='POST')
def register(request):
    # existing code
    pass
```

**Testing:** Try logging in 6 times rapidly, should get 429 error

**Checkpoint:** Update CURRENT_TASK.json

---

#### **TASK 4: JWT Blacklist on Logout** (10 mins)

**File:** `m:/E-USAM/backend/api/users/views.py`

Add LogoutView:
```python
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.tokens import RefreshToken

class LogoutView(APIView):
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        try:
            refresh = request.COOKIES.get('ecomm-refresh')
            if refresh:
                token = RefreshToken(refresh)
                token.blacklist()
        except:
            pass
        
        response = Response({'detail': 'Logged out'})
        response.delete_cookie('ecomm-auth')
        response.delete_cookie('ecomm-refresh')
        return response
```

Update `api/users/urls.py`:
```python
path('logout/', LogoutView.as_view(), name='logout'),
```

**Testing:** Logout, try using old token → should get 401

**Checkpoint:** Update CURRENT_TASK.json

---

#### **TASK 5: Fix Security Settings** (10 mins)

**File:** `m:/E-USAM/backend/config/settings/base.py`

Generate strong SECRET_KEY:
```python
# Run in shell:
import secrets
print(secrets.token_urlsafe(50))
```

Update settings:
```python
SECRET_KEY = os.getenv('SECRET_KEY', 'fallback-key-change-this')

# For production:
if os.getenv('ENVIRONMENT') == 'production':
    DEBUG = False
    SECURE_HSTS_SECONDS = 31536000
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
else:
    DEBUG = True
```

**Checkpoint:** Update CURRENT_TASK.json

---

### 🚀 NEXT PHASE: DATABASE FIXTURES (2 hours)

#### **TASK 6: Create Domain Fixtures**
**File:** `m:/E-USAM/backend/fixtures/01_domains.json`

Create 12 domains (AI, Programming, Business, Design, Marketing, Data Science, Cloud, Cybersecurity, Mobile, DevOps, Blockchain, IoT)

Format:
```json
[
  {
    "model": "courses.domain",
    "pk": 1,
    "fields": {
      "name": "AI & Machine Learning",
      "name_ar": "الذكاء الاصطناعي",
      "slug": "ai-ml",
      "description": "AI, ML, Deep Learning, NLP",
      "icon": "🤖",
      "color_hex": "#8B5CF6",
      "display_order": 1,
      "active": true
    }
  }
]
```

**Checkpoint:** Load fixture, verify in admin

---

#### **TASK 7: Create Category Fixtures**
**File:** `m:/E-USAM/backend/fixtures/02_categories.json`

30+ categories across all domains

**Checkpoint:** Load, verify

---

#### **TASK 8: Create Career Goals**
**File:** `m:/E-USAM/backend/fixtures/03_career_goals.json`

15 career goals:
- Data Scientist
- Full-Stack Developer
- AI Engineer
- DevOps Engineer
- Product Manager
- UX Designer
- Cybersecurity Analyst
- Cloud Architect
- Mobile Developer
- Business Analyst
- Digital Marketer
- Blockchain Developer
- Machine Learning Engineer
- Frontend Developer
- Backend Developer

**Checkpoint:** Load, verify

---

#### **TASK 9: Create Badge Fixtures**
**File:** `m:/E-USAM/backend/fixtures/04_badges.json`

20 badges:
- First Steps (complete 1 card)
- Quick Learner (complete 10 cards)
- Knowledge Seeker (complete 50 cards)
- Course Crusher (complete 100 cards)
- Streak Master (7-day streak)
- Dedicated (30-day streak)
- Unstoppable (90-day streak)
- Level 5 Achiever
- Level 10 Legend
- Quiz Master (100% on 10 quizzes)
- Fast Finisher (complete course in 7 days)
- Night Owl (activity after 10pm)
- Early Bird (activity before 7am)
- Weekend Warrior (activity on weekend)
- Social Butterfly (10 discussions)
- Helper (5 peer answers)
- XP Collector (10,000 XP)
- XP Master (50,000 XP)
- Domain Expert (complete 5 courses in one domain)
- Jack of All Trades (courses in 5 domains)

**Checkpoint:** Load, verify

---

### 🤖 AI FEATURES (3 days - Big tasks, break into subtasks)

#### **TASK 10: Implement AIService Methods**

Break this into 7 subtasks (one per method):

**10.1: analyze_assessment()**
**10.2: recommend_path()**
**10.3: coach_conversation()**
**10.4: tutor_help()**
**10.5: check_answer()**
**10.6: generate_course()**
**10.7: recommend_courses()**

Each subtask:
1. Write method
2. Test with mock data
3. Create API endpoint
4. Test endpoint with curl
5. **CHECKPOINT**

**See:** `m:/E-USAM/audit-reports/ai-architecture/` for full implementation details

---

## 🛠️ RECOVERY PROTOCOL (If Chat Resets)

### When new chat starts:

1. **Read checkpoint file:**
   ```bash
   cat m:/E-USAM/.progress/CURRENT_TASK.json
   ```

2. **Read master checklist:**
   ```bash
   cat m:/E-USAM/.progress/MASTER_CHECKLIST.md
   ```

3. **Verify last task completed:**
   - Run tests
   - Check files exist
   - Confirm no errors

4. **Resume from next task**
   - Don't redo completed tasks
   - Start fresh from "next_task"

5. **Update session_id** in checkpoint file with new timestamp

---

## ⚠️ CRITICAL RULES

### DO:
✅ Update checkpoint after EVERY task
✅ Test before moving on
✅ One task at a time
✅ Small, verifiable changes
✅ Read checkpoint file on startup

### DON'T:
❌ Work on multiple tasks simultaneously
❌ Skip testing
❌ Make large changes without checkpoints
❌ Assume previous session state
❌ Forget to update CURRENT_TASK.json

---

## 📊 PROGRESS TRACKING

Current completion: **25%**

**Completed:**
- ✅ Frontend build fixed
- ✅ Gmail email service
- ✅ 10 ViewSets fixed
- ✅ NotificationService integrated

**Next 5 tasks:**
1. Complete GamificationService (5 methods)
2. Integrate gamification into card completion
3. Add rate limiting
4. JWT blacklist
5. Security settings

**Estimated time to completion:** 18 days

---

## 🎯 SUCCESS CRITERIA

You're done when:
- [ ] Backend starts with 0 errors
- [ ] Frontend builds successfully
- [ ] All API endpoints work
- [ ] Email sends successfully
- [ ] XP awarded on card completion
- [ ] All fixtures loaded
- [ ] All AI features implemented
- [ ] Tests pass
- [ ] Docker builds
- [ ] Production ready

---

## 💡 TIPS FOR EFFICIENCY

1. **Use search before editing:**
   ```bash
   grep -r "function_name" .
   ```

2. **Test immediately:**
   ```bash
   python manage.py shell
   # test code
   ```

3. **Check errors often:**
   ```bash
   python manage.py check
   ```

4. **Small commits:**
   One file, one method, then test

5. **Read checkpoint FIRST:**
   Always start by reading CURRENT_TASK.json

---

**START HERE:** Task 1 - Complete GamificationService

**When done:** Update checkpoint, report completion, move to Task 2
