# CLINE EXECUTION PROMPT - E-USAM PLATFORM IMPLEMENTATION

**Date:** 2026-06-21  
**Project:** E-USAM Educational Platform  
**Your Role:** Execute the complete implementation roadmap  
**Working Directory:** `m:/E-USAM/`

---

## PROJECT OVERVIEW

You are implementing **E-USAM**, a gamified educational platform built with:
- **Backend:** Django 5.1 + PostgreSQL + Redis
- **Frontend:** Next.js 15 + TypeScript + TailwindCSS
- **AI:** AWS Bedrock (Claude 3.5 Sonnet + Claude 3 Haiku)
- **Deployment:** Docker + Docker Compose

**Current Status:** 30% complete (MVP only)  
**Target:** 100% production-ready with all Phase 4-10 features

---

## YOUR MISSION

Implement the complete system following this exact sequence:

### **PHASE 1: CRITICAL FIXES (Days 1-4)** 🔴 BLOCKING EVERYTHING
Fix 122 errors preventing the server from starting properly:
1. Create 5 missing `urls.py` files (careers, gamification, ai_coach, notifications, analytics)
2. Create 25 missing serializers for all models
3. Create 30 missing ViewSets with CRUD operations
4. Register all 35 models in Django admin with proper configurations
5. Implement `NotificationService` with email integration (Brevo)
6. Complete `GamificationService` (add 5 missing methods: check_badge_eligibility, award_badge, update_streak, get_level_for_xp, get_user_badges)
7. Integrate gamification into card completion flow (XP + badges + streaks)
8. Add rate limiting to sensitive endpoints (login, register, AI calls)
9. Enable JWT token blacklisting on logout
10. Add missing environment variables to `.env.example`

### **PHASE 2: DATABASE & INFRASTRUCTURE (Day 5)** 🟡
1. Create database fixtures:
   - 12 Domains (AI, Programming, Business, Design, etc.)
   - 30+ Categories
   - 15 Career Goals (Data Scientist, Full-Stack Developer, etc.)
   - 20 Badges (First Steps, Streak Master, Course Crusher, etc.)
2. Update `entrypoint.sh` to auto-load fixtures
3. Setup production database configuration

### **PHASE 3: AI INTEGRATIONS (Days 6-8)** 🔴 HIGH PRIORITY
Implement 7 AI features using AWS Bedrock:

**File to edit:** `backend/services/ai_service.py`

**Features to implement:**

1. **Assessment Analysis & Path Recommendation**
   - `analyze_assessment(user_answers)` → Analyze diagnostic quiz results
   - `recommend_path(analysis, user_profile)` → Generate personalized learning path
   - Models: Claude 3.5 Sonnet (complex reasoning)

2. **Course Generation** (AI-POWERED)
   - `generate_course_outline(topic, difficulty, duration)` → Create course structure
   - `generate_lesson_content(lesson_plan)` → Generate cards (theory, quiz, action)
   - Models: Claude 3.5 Sonnet (creative content)

3. **AI Learning Coach** (Chat Support)
   - `coach_conversation(message, context)` → Real-time chat support
   - Features: Socratic questioning, hints (not direct answers), encouragement
   - Models: Claude 3 Haiku (fast, cost-effective for chat)

4. **AI Tutor** (Card-Level Help)
   - `tutor_help(card, user_question)` → Explain specific card content
   - Features: ELI5 mode, examples, analogies
   - Models: Claude 3 Haiku

5. **Answer Checking** (Quiz Evaluation)
   - `check_answer(question, correct_answer, user_answer)` → Evaluate + provide feedback
   - Features: Partial credit, pedagogical feedback
   - Models: Claude 3.5 Sonnet (pedagogical understanding)

6. **Content Adaptation** (Difficulty Adjustment)
   - `adapt_difficulty(card, user_performance)` → Make content easier/harder
   - Models: Claude 3 Haiku

7. **Course Recommendations** (Personalized)
   - `recommend_courses(user_profile, completed_courses)` → Suggest next courses
   - Models: Claude 3.5 Sonnet

**Key AI Implementation Details:**
- **Model Router:** Already exists in `backend/services/ai_service.py` - use `ModelTask` enum
- **Prompts:** See `m:/E-USAM/audit-reports/ai-architecture/3_PROMPTS.md` for all prompt templates
- **Schema:** See `m:/E-USAM/audit-reports/ai-architecture/2_COURSE_SCHEMA.md` for Course/Module/Lesson/Card structure
- **Cost Tracking:** Log all AI calls with token counts and costs
- **Error Handling:** Retry on transient errors, fallback for critical features

**API Endpoints to Create:**
- `POST /api/v1/ai/coach/message` - Learning coach chat
- `POST /api/v1/ai/tutor/help` - Card-level help
- `POST /api/v1/ai/courses/generate` - Generate course (admin only)
- `POST /api/v1/ai/assessment/analyze` - Analyze diagnostic results
- `POST /api/v1/ai/path/recommend` - Recommend learning path
- `POST /api/v1/ai/answer/check` - Check quiz answer
- `POST /api/v1/ai/recommendations` - Course recommendations

### **PHASE 4: CAREER PATH SYSTEM (Days 9-11)** 🟢
1. Complete `PathService` implementation:
   - `generate_roadmap(career_goal)` → Create AI-powered roadmap
   - `suggest_courses(stage)` → Map courses to roadmap stages
2. Create career path endpoints:
   - `GET /api/v1/careers/goals/` - List all career goals
   - `GET /api/v1/careers/goals/{slug}/roadmap/` - Get roadmap
   - `POST /api/v1/careers/goals/{slug}/select/` - User selects goal
   - `GET /api/v1/careers/my-path/` - User's progress on career path
3. Implement milestone tracking
4. Add progress visualization data

### **PHASE 5: GAMIFICATION COMPLETION (Days 12-13)** 🟢
1. Create leaderboards:
   - Global leaderboard (top 100)
   - Domain-specific leaderboards
   - Friends leaderboard
2. Implement daily challenges:
   - "Complete 3 cards today" (+50 XP)
   - "Perfect quiz score" (+100 XP)
   - "30-minute study session" (+25 XP)
3. Add achievement system:
   - 20 badges with unlock criteria
   - Badge showcase on profile
4. Complete streak system:
   - Streak warnings (email before break)
   - Streak recovery (1-day grace period)
   - Streak milestones (7, 30, 90, 365 days)

### **PHASE 6: NOTIFICATION SYSTEM (Day 14)** 🟢
1. Complete in-app notifications:
   - Real-time WebSocket notifications (Django Channels)
   - Notification center UI data
   - Mark as read/unread
2. Email notifications (Brevo integration):
   - Achievement emails (level up, badge earned)
   - Reminder emails (inactive for 3 days)
   - Streak warning emails (risk of breaking)
   - Course completion certificates
3. User notification preferences:
   - Granular email opt-in/opt-out
   - In-app notification filters

### **PHASE 7: ANALYTICS & REPORTING (Days 15-16)** 🟡
1. Implement analytics tracking:
   - User activity events (card_viewed, card_completed, lesson_completed, etc.)
   - Performance metrics (time_per_card, quiz_scores, etc.)
   - Learning patterns (peak_hours, session_duration, etc.)
2. Create analytics endpoints:
   - `GET /api/v1/analytics/user/stats/` - User's learning stats
   - `GET /api/v1/analytics/user/activity/` - Activity timeline
   - `GET /api/v1/analytics/course/{id}/stats/` - Course analytics (admin)
3. Dashboard data aggregation:
   - Weekly/monthly reports
   - Progress trends
   - Predictions (completion date, success probability)

### **PHASE 8: FRONTEND COMPLETION (Days 17-18)** 🟡
**Directory:** `frontend/`

1. **Create missing pages:**
   - Career paths page (`app/careers/page.tsx`)
   - Roadmap detail page (`app/careers/[slug]/page.tsx`)
   - My learning path page (`app/my-path/page.tsx`)
   - Leaderboard page (`app/leaderboard/page.tsx`)
   - Badges page (`app/profile/badges/page.tsx`)
   - Notifications page (`app/notifications/page.tsx`)
   - AI Coach chat page (`app/coach/page.tsx`)

2. **Complete existing pages:**
   - Dashboard: Add career path widget, daily challenge widget, leaderboard preview
   - Course detail: Add AI coach button, difficulty badge, estimated time
   - Lesson view: Add AI tutor help button, progress bar, card counter

3. **Implement real-time features:**
   - WebSocket notifications
   - Live XP updates
   - Live streak counter

4. **UI polish:**
   - Loading states for all async operations
   - Error boundaries
   - Toast notifications (success/error)
   - Responsive design (mobile + tablet)
   - Dark mode support
   - Arabic language support (RTL)

### **PHASE 9: TESTING & QUALITY (Days 19-20)** 🟡
1. **Backend tests:**
   - Unit tests for all services (80% coverage minimum)
   - Integration tests for API endpoints
   - Test fixtures for gamification, career paths, AI
2. **Frontend tests:**
   - Component tests (React Testing Library)
   - E2E tests (Playwright) for critical flows:
     - User registration → onboarding → first course
     - Complete lesson → earn XP → level up
     - Career goal selection → roadmap view
3. **Load testing:**
   - 100 concurrent users
   - AI endpoint stress test
   - Database query optimization
4. **Security audit:**
   - SQL injection tests
   - XSS tests
   - CSRF protection verified
   - Rate limiting verified
   - JWT security verified

### **PHASE 10: PRODUCTION DEPLOYMENT (Days 21-22)** 🟢
1. **Docker optimization:**
   - Multi-stage builds (reduce image size)
   - Health checks
   - Graceful shutdown
2. **Environment setup:**
   - Production `.env` template
   - Secrets management (AWS Secrets Manager or similar)
   - CI/CD pipeline (GitHub Actions)
3. **Monitoring setup:**
   - Error tracking (Sentry)
   - Performance monitoring (APM)
   - Log aggregation (CloudWatch or ELK)
   - Uptime monitoring
4. **Documentation:**
   - API documentation (OpenAPI/Swagger)
   - Deployment guide
   - Admin manual
   - Troubleshooting guide

---

## EXECUTION PROTOCOL

### HOW TO WORK:

1. **Read first, code second:**
   - Read ALL audit reports in `m:/E-USAM/audit-reports/`
   - Read AI architecture docs in `m:/E-USAM/audit-reports/ai-architecture/`
   - Read implementation roadmap: `m:/E-USAM/audit-reports/8_IMPLEMENTATION_ROADMAP.md`

2. **Execute tasks IN ORDER:**
   - Start with Phase 1, Task 1.1
   - Complete ALL validation steps before moving to next task
   - Do NOT skip tasks (dependencies will break)

3. **After EACH task:**
   - Test the implementation
   - Verify completion criteria
   - Report: "✅ Task X.Y complete - [summary of what was done]"

4. **If a task fails:**
   - Report the error immediately
   - Provide error details (stack trace, logs)
   - Wait for instruction before proceeding

5. **Code quality standards:**
   - Follow Django best practices (class-based views, DRF serializers)
   - Follow Next.js best practices (server components, TypeScript strict mode)
   - Write docstrings for all functions
   - Add type hints (Python) and proper types (TypeScript)
   - Handle errors gracefully (try/except, error boundaries)
   - Log important events (AI calls, errors, user actions)

6. **Testing after each phase:**
   - Phase 1: `python manage.py runserver` must start with 0 errors
   - Phase 2: `python manage.py loaddata fixtures/*.json` must succeed
   - Phase 3: AI endpoints must return valid responses
   - Phase 4-6: All new endpoints must work (test with curl/Postman)
   - Phase 7: Analytics must track events correctly
   - Phase 8: Frontend must compile with 0 TypeScript errors
   - Phase 9: All tests must pass
   - Phase 10: Docker build must succeed

---

## KEY FILES & DIRECTORIES

### Backend (Django):
```
backend/
├── config/
│   ├── settings.py          # Main settings
│   └── urls.py              # Main URL config
├── api/
│   ├── users/               # Auth, user profiles
│   ├── courses/             # Courses, lessons, cards
│   ├── careers/             # Career goals, roadmaps (TO IMPLEMENT)
│   ├── gamification/        # XP, badges, levels (TO COMPLETE)
│   ├── ai_coach/            # AI features (TO IMPLEMENT)
│   ├── notifications/       # Notifications (TO IMPLEMENT)
│   └── analytics/           # Analytics (TO IMPLEMENT)
├── services/
│   ├── ai_service.py        # AI integration (TO COMPLETE)
│   ├── gamification_service.py  # Gamification logic (TO COMPLETE)
│   ├── path_service.py      # Career path generation (TO IMPLEMENT)
│   └── notification_service.py  # Notifications (TO IMPLEMENT)
└── fixtures/                # Database fixtures (TO CREATE)
```

### Frontend (Next.js):
```
frontend/
├── app/
│   ├── (auth)/              # Login, register
│   ├── (dashboard)/         # Protected routes
│   │   ├── dashboard/       # Main dashboard
│   │   ├── courses/         # Course catalog
│   │   ├── learn/           # Learning interface
│   │   ├── careers/         # Career paths (TO CREATE)
│   │   ├── leaderboard/     # Leaderboard (TO CREATE)
│   │   ├── coach/           # AI coach (TO CREATE)
│   │   └── profile/         # User profile
│   └── api/                 # Next.js API routes (if needed)
├── components/
│   ├── ui/                  # Reusable UI components
│   └── features/            # Feature-specific components
└── lib/
    ├── api.ts               # API client
    └── types.ts             # TypeScript types
```

### AI Architecture Files (READ THESE FIRST):
```
m:/E-USAM/audit-reports/ai-architecture/
├── 1_MODELS_MAP.md          # AWS Bedrock setup, model selection
├── 2_COURSE_SCHEMA.md       # Course/Module/Lesson/Card Pydantic models
├── 3_PROMPTS.md             # All AI prompt templates
├── 4_SERVICES.md            # AI service implementations
└── 5_RULES_AND_STRUCTURE.md # File structure, golden rules
```

---

## CRITICAL REQUIREMENTS

### ✅ MUST DO:
1. **Always validate AI output** - AI can hallucinate, use Pydantic validation
2. **Log all AI calls** - Track costs (tokens + USD)
3. **Never hardcode model IDs** - Use `ModelTask` enum
4. **Test after every task** - Don't accumulate broken code
5. **Follow the exact task order** - Dependencies matter
6. **Use existing code patterns** - Match the coding style in the repo
7. **Handle Arabic language** - All user-facing text needs `_ar` fields
8. **Implement rate limiting** - Protect AI endpoints (expensive!)
9. **Add proper error handling** - Don't let exceptions crash the server
10. **Write docstrings** - Future maintainers need context

### ❌ NEVER DO:
1. **Skip validation steps** - Always verify before moving on
2. **Change the schema without migration** - Will break existing data
3. **Commit `.env` files** - Keep secrets out of git
4. **Use `objects.all()` in production** - Always paginate
5. **Return raw AI responses** - Always parse + validate
6. **Forget rate limits on AI endpoints** - Will burn money
7. **Hardcode strings** - Use i18n for user-facing text
8. **Ignore TypeScript errors** - Fix them, don't suppress
9. **Write code without error handling** - Always try/except critical sections
10. **Deploy without testing** - Test locally first

---

## AI INTEGRATION SPECIFICS

### AWS Bedrock Setup:
```python
# backend/.env
AWS_ACCESS_KEY_ID=your_key
AWS_SECRET_ACCESS_KEY=your_secret
AWS_REGION=us-east-1
```

### Model Selection (from 1_MODELS_MAP.md):
- **Course Generation:** Claude 3.5 Sonnet (`us.anthropic.claude-3-5-sonnet-20241022-v2:0`)
- **Learning Coach:** Claude 3 Haiku (`us.anthropic.claude-3-haiku-20240307-v1:0`)
- **Answer Checking:** Claude 3.5 Sonnet
- **Path Recommendation:** Claude 3.5 Sonnet
- **Quick Tasks:** Claude 3 Haiku

### Cost Tracking:
Every AI call MUST log:
```python
logger.info(f"AI Call: {task} | Model: {model_id} | Tokens In: {tokens_in} | Tokens Out: {tokens_out} | Cost: ${cost:.4f}")
```

### Prompt Templates:
All prompts are in `m:/E-USAM/audit-reports/ai-architecture/3_PROMPTS.md`
- Copy them exactly
- Fill in the placeholders with actual data
- Validate output against Pydantic schemas

---

## SUCCESS CRITERIA

### You are DONE when:
- ✅ Backend starts with 0 errors (`python manage.py runserver`)
- ✅ Frontend compiles with 0 TypeScript errors (`npm run build`)
- ✅ All 35 models visible in Django admin
- ✅ All API endpoints return valid responses
- ✅ AI features work (test with real API calls)
- ✅ Gamification awards XP on card completion
- ✅ Career paths display correctly
- ✅ Notifications send (in-app + email)
- ✅ Leaderboards populate with data
- ✅ Tests pass (>80% coverage)
- ✅ Docker builds successfully (`docker-compose up --build`)
- ✅ Rate limiting works (test login 6 times)
- ✅ JWT blacklist works (logout then try to use old token)

---

## GETTING STARTED

**Your first command should be:**
```bash
cd m:/E-USAM
git status
```

**Then read these files in order:**
1. `audit-reports/README.md` - Overview
2. `audit-reports/4_CRITICAL_ISSUES.md` - What's broken
3. `audit-reports/8_IMPLEMENTATION_ROADMAP.md` - Detailed task list
4. `audit-reports/ai-architecture/` - All 5 AI docs

**Then start Phase 1, Task 1.1:**
"Create missing URL files (careers, gamification, ai_coach, notifications, analytics)"

---

## COMMUNICATION PROTOCOL

After EACH task, report:
```
✅ Task X.Y Complete

What was done:
- [Bullet points of changes]

Validation:
- [How you verified it works]

Next task:
Task X.(Y+1): [Task name]
```

If blocked:
```
🚫 Task X.Y BLOCKED

Error:
[Error message or description]

Context:
[What you were trying to do]

Request:
[What you need to proceed]
```

---

## FINAL NOTES

- **Estimated total time:** 22 days (single developer) or 12 days (2 parallel developers)
- **Total tasks:** 50+ discrete tasks across 10 phases
- **Lines of code to write:** ~15,000 (backend) + ~8,000 (frontend)
- **Critical path:** Phase 1 blocks everything → must complete first
- **AI calls:** Will cost ~$5-10 during testing (use test mode where possible)

**Most important:** 
Work methodically. Test after each task. Don't skip steps. The phases are ordered by dependency - if you skip ahead, later phases will fail.

---

**YOU ARE CLEARED TO BEGIN. START WITH PHASE 1, TASK 1.1.**

Report when ready: "✅ Prompt understood. Starting Phase 1, Task 1.1..."
