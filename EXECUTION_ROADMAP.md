# E-USAM Execution Roadmap

> **This is the ONLY execution file for the project.**
> Send Claude one phase at a time. Each phase is self-contained.
> Do not skip phases. Do not reorder phases.
> Phases marked ✅ are already implemented. Phases marked 🔧 need work.

---

## Project Context (Always Valid)

- **Stack:** Django 5.2 + DRF backend, React 18 + TypeScript + Vite + Tailwind + shadcn/ui frontend
- **AI Provider:** Amazon Bedrock (Converse API), region `us-east-2`
- **AI Models Available:** `amazon.nova-lite-v1:0` (primary), `meta.llama4-scout-17b-instruct-v1:0`, `meta.llama4-maverick-17b-instruct-v1:0`
- **Database:** PostgreSQL + Redis
- **Background Jobs:** django-rq (Redis Queue)
- **Admin:** Django Unfold
- **Auth:** JWT with HTTP-only cookies (dj-rest-auth + simplejwt + allauth)
- **Languages:** Arabic (primary) + English, RTL support, i18next on frontend
- **Domain:** https://edu.usamif.com
- **AI Assistant Name:** Masar (مسار) — AI Learning Coach
- **Email:** Gmail OAuth2, sender: career@usamif.com
- **Branch:** `mvp-ready-v1` (merge to `main` for deployment)
- **Deploy:** `bash deploy.sh` on production server (pulls main, restarts services)

---

## Implementation Status Summary

| # | Feature | Status |
|---|---------|--------|
| 1 | Masar AI Learning Coach | 🔧 Partially built — needs course-awareness, smart follow-up, bundle creation |
| 2 | Course Request System | 🔧 Not built — no CourseRequest model exists |
| 3 | Course Generation Workflow (Manual/Auto) | 🔧 AI method exists but no admin workflow |
| 4 | User Experience (No Course Found) | 🔧 Not built |
| 5 | AI Course Generation | 🔧 Basic method exists, needs production-quality output |
| 6 | Continuous Course Expansion | 🔧 Not built — no scheduled generation |
| 7 | Multilingual Support | ✅ Models have bilingual fields + translation pipeline exists |
| 8 | Writing Standards | 🔧 System prompts need refinement |
| 9 | Course Organization | ✅ Domain/Category/Subcategory hierarchy exists |
| 10 | Admin Dashboard | ✅ Built with Unfold — needs marketing tools & course request panel |
| 11 | Email System | ✅ Gmail OAuth2 multi-account built |
| 12 | Email Automation | 🔧 Service methods exist but no scheduling/triggers wired |
| 13 | Notification System | 🔧 Models exist, email sending exists, but no course-request-completion automation |
| — | Leaderboard (weekly/monthly) | 🔧 Backend task has time periods but API/frontend don't support them |
| — | SEO | 🔧 Frontend has react-helmet but backend lacks sitemap/structured data |

---

## Phase 1: Masar AI Learning Coach — Full Upgrade 🔧

**Objective:** Transform Masar from a basic chatbot into an intelligent learning coach that understands the entire course catalog and creates personalized learning paths.

### What Already Exists
- `backend/services/ai_service.py` → `coach_respond()` method with basic system prompt
- `backend/api/ai_coach/views.py` → `CoachChatView` (stateless), `CoachSessionViewSet` (stateful)
- `backend/services/ai_context.py` → `get_recommendation_context(user_id)` returns all courses
- `backend/api/onboarding/` → OnboardingQuiz, LearningPath models, recommendation engine
- `frontend/src/pages/AICoach.tsx` → Chat UI with context switching
- `frontend/src/pages/Onboarding.tsx` → Multi-step quiz + path display

### What Needs To Be Built/Improved

#### 1.1 Enhance Masar System Prompt
**Where:** `backend/services/ai_service.py` → `coach_respond()` method
**Changes:**
- Rewrite the system prompt to define Masar as an AI Learning Coach (NOT career coach)
- Add instruction: Masar guides users ONLY within the E-USAM platform
- Add instruction: NEVER recommend external platforms (Udemy, Coursera, YouTube, etc.)
- Add instruction: Ask intelligent follow-up questions to understand:
  - The user's goals
  - Current skill level
  - Interests
  - Available learning time
  - Preferred learning style
- Add instruction: Be understanding and supportive without being naïve
- Add instruction: Never encourage harmful, unethical, or inappropriate behavior
- Add instruction: If user knows what they want → immediately recommend Learning Path
- Add instruction: If user doesn't know → guide through conversation until best path identified
- Add instruction: Always prefer recommending a complete Learning Path over a single course
- Add instruction: Respond in the same language the user writes in
- The prompt tone should be premium and professional, not generic chatbot

#### 1.2 Inject Course Catalog Context Into Masar
**Where:** `backend/api/ai_coach/views.py` → `CoachChatView.post()` and `CoachSessionViewSet.send_message()`
**Changes:**
- Before calling `ai_service.coach_respond()`, fetch the full course catalog context using `ai_context.get_recommendation_context(user_id)`
- Format course data as structured context in the prompt: course titles, descriptions, objectives, skills, prerequisites, outcomes, tags, categories, difficulty, duration
- This gives Masar full awareness of available courses
- Use Redis caching (5 min TTL) for the course catalog to avoid DB hits per message
- Include user's current enrollments and progress in context

#### 1.3 Smart Follow-Up Questions
**Where:** `backend/services/ai_service.py` → `coach_respond()` system prompt
**Behavior:**
- When user's message is vague ("I want to learn something"), Masar asks follow-up questions
- Questions should feel natural, not like a quiz
- Examples:
  - "What field are you most curious about? Tech, business, design, or something else?"
  - "What's your current experience level with this topic?"
  - "How many hours per week can you dedicate to learning?"
  - "Do you prefer hands-on practice or reading theory first?"
- After gathering enough context (2-3 exchanges), recommend a Learning Path

#### 1.4 Masar Creates Personalized Bundles
**Where:** New method in `backend/services/path_service.py`
**New Method:** `create_masar_bundle(user_id, course_ids, title, description)`
**Behavior:**
- When Masar recommends a set of courses, it should call this service to create a `LearningPath` record
- The bundle is automatically added to the user's My Learning section
- Mark `is_active=True` and `is_accepted=True` (since Masar created it based on conversation)
- Return the bundle data in the AI response so frontend can display it inline
- If creating the full bundle object is too complex inline, at minimum return `{courses: [{id, title, reason}], suggested_path_title}` in the response JSON so the frontend can present it

#### 1.5 Course Section Entry Point — Two Options
**Where:** `frontend/src/pages/CourseCatalog.tsx`
**Behavior:**
- On first visit (no filter/search active, user hasn't dismissed), show a subtle top banner:
  - Option A: "Let Masar guide me" → navigates to `/ai-coach`
  - Option B: "Browse and choose myself" → dismisses banner (remember in localStorage)
- Design: minimal, clean card at the top of the page before the grid. Not a modal/popup.
- Clear explanations for each option:
  - A: "Not sure where to start? Masar will ask a few questions and build a personalized learning path for you."
  - B: "Already know what you're looking for? Browse our full catalog and enroll directly."
- Show only for authenticated users who haven't completed onboarding
- Smooth fade-in animation, dismiss with X button

#### 1.6 Frontend: Update AICoach Page Title/Branding
**Where:** `frontend/src/pages/AICoach.tsx`
**Changes:**
- Change any reference to "Career Coach" to "Learning Coach"
- Update subtitle: "Your personal AI guide for your learning journey on E-USAM"
- Update empty state suggested questions to focus on learning (not career):
  - "I want to learn programming but don't know where to start"
  - "What courses do you recommend for a beginner in data science?"
  - "I have 5 hours per week, what can I learn?"
  - "What's the best path for full-stack web development?"

---

## Phase 2: Course Request System 🔧

**Objective:** When Masar cannot find suitable courses, automatically create a Course Request that goes to admin.

### What Already Exists
- Nothing — no CourseRequest model exists

### What Needs To Be Built

#### 2.1 CourseRequest Model
**Where:** `backend/api/courses/models.py` (add to existing file)
**Fields:**
- `title` — CharField(200)
- `title_ar` — CharField(200, blank=True)
- `category` — ForeignKey(CourseCategory, null=True, blank=True)
- `industry` — CharField(100, blank=True)
- `difficulty` — CharField(20, choices=beginner/intermediate/advanced)
- `learning_objectives` — JSONField(default=list)
- `target_audience` — TextField(blank=True)
- `required_skills` — JSONField(default=list)
- `reason` — TextField — why current catalog is insufficient
- `conversation_context` — JSONField(default=dict) — extracted from Masar conversation
- `requested_by` — ForeignKey(User, null=True, blank=True) — the user who triggered it
- `status` — CharField choices: `pending`, `approved`, `generating`, `generated`, `published`, `rejected`
- `priority` — CharField choices: `low`, `medium`, `high`, `critical`
- `demand_count` — IntegerField(default=1) — how many users requested similar
- `generated_course` — ForeignKey(Course, null=True, blank=True) — the course once generated
- `admin_notes` — TextField(blank=True)
- `auto_approved` — BooleanField(default=False)
- `approved_at` — DateTimeField(null=True)
- `generated_at` — DateTimeField(null=True)
- Inherits from `TimeStampedModel`

#### 2.2 CourseRequest Admin
**Where:** `backend/api/courses/admin.py` (add to existing)
**Features:**
- List display: title, category, status (colored badges), priority, demand_count, requested_by, created_at
- Filters: status, priority, category, difficulty
- Actions: "Approve Selected", "Reject Selected", "Generate Course" (triggers AI generation)
- Detail view: all fields, readonly conversation_context display, link to generated_course if exists
- Add to Unfold sidebar under "Course Management" section

#### 2.3 Masar → CourseRequest Integration
**Where:** `backend/services/ai_service.py` → `coach_respond()` (or new method `create_course_request()`)
**Behavior:**
- Add a new method: `detect_missing_course(user_message, available_courses, conversation_history) -> bool`
- If Masar determines with high confidence that no existing course satisfies the user's goal:
  - Call `CourseRequest.objects.create(...)` with extracted data
  - Check if similar request already exists (match by title similarity or category+difficulty) → increment `demand_count` instead
  - Return a structured flag in the response indicating request was created
- The AI prompt should instruct: "If you cannot find a suitable course, respond with JSON flag `{course_request_needed: true, title, category, reason}`"

#### 2.4 User-Facing Message When No Course
**Where:** `backend/services/ai_service.py` → included in `coach_respond()` system prompt
**Message template:**
- Arabic: "لم نتمكن من إيجاد دورة تتطابق تمامًا مع أهدافك التعليمية. لقد أرسلنا طلبًا لإنشائها وسنُعلمك فور توفرها."
- English: "We couldn't find a course that fully matches your learning goals. We've submitted a request to create it, and you'll be notified as soon as it becomes available."
- Also recommend closest matching courses in a friendly way
- Inform user the course is expected within ~24 hours

---

## Phase 3: AI Course Generation Workflow 🔧

**Objective:** Build a complete workflow for AI course generation — from request to published course.

### What Already Exists
- `ai_service.generate_course_content(topic, difficulty, duration_hours)` — generates a course outline JSON
- `TaskType.COURSE_GENERATION` in ModelRouter
- `Course`, `CourseModule`, `Lesson`, `Card` models all exist
- Translation pipeline exists (`translation/engine.py`)

### What Needs To Be Built

#### 3.1 Enhanced Course Generation Service
**Where:** New file `backend/services/course_generation_service.py`
**Class:** `CourseGenerationService`
**Methods:**
- `generate_full_course(request: CourseRequest) -> Course`:
  - Accept CourseRequest with all metadata
  - Call AI to generate complete course structure (multiple calls for comprehensive content):
    - Call 1: Course metadata (title, description bilingual, objectives, skills, prerequisites)
    - Call 2: Module/chapter structure with lesson outlines
    - Call 3+: For each module, generate cards (knowledge, quiz, action, discussion types)
  - Create all Django model instances: Course → CourseModules → Lessons → Cards
  - Set `course.is_published = False` (draft until approved)
  - Link back: `request.generated_course = course`
  - Update request status to `generated`
  - Return created Course

- `generate_card_content(card_type, topic, difficulty, module_context) -> dict`:
  - Generate individual card content based on type
  - Knowledge cards: information-dense, structured, with examples
  - Quiz cards: question + options + correct answer + explanation
  - Action cards: instructions + rubric + expected outcomes
  - Discussion cards: prompt + discussion points + evaluation criteria

**Content Quality Rules (in system prompt):**
- Cover topic scientifically and comprehensively
- Use accurate, up-to-date information only
- Every card must be information-dense and research-backed
- Follow logical content progression
- No filler content, no vague statements
- Theory, application, examples, common mistakes, best practices

#### 3.2 Manual Mode — Admin Triggers Generation
**Where:** `backend/api/courses/admin.py` — CourseRequestAdmin
**Behavior:**
- Admin clicks "Approve & Generate" action on a CourseRequest
- Sets status to `approved`, then `generating`
- Queues background job (django-rq) to call `CourseGenerationService.generate_full_course(request)`
- On success: status → `generated`, admin gets notification
- Admin can then review the draft course and click "Publish"
- On publish: course becomes visible in catalog, user who requested gets notified

#### 3.3 Automatic Mode
**Where:** `backend/api/core/models.py` → PlatformSettings (add field)
**New Fields on PlatformSettings:**
- `course_generation_mode` — CharField choices: `manual`, `automatic` (default: `manual`)
- `auto_generate_threshold` — IntegerField(default=3) — auto-approve when demand_count reaches this
- `auto_publish` — BooleanField(default=False) — if True, publish without admin review

**Behavior:**
- When `course_generation_mode = 'automatic'`:
  - New CourseRequests with `priority = 'critical'` OR `demand_count >= threshold` auto-approve
  - Set `auto_approved = True`
  - Immediately queue generation
  - If `auto_publish = True`, also publish after generation completes
- Admin can toggle between modes at any time in Platform Settings

#### 3.4 Background Task for Generation
**Where:** `backend/tasks/ai_tasks.py` (add to existing)
**New Task:** `generate_course_from_request(request_id)`
**Behavior:**
- Retrieve CourseRequest
- Call CourseGenerationService
- On success: update status, create notification for admin
- On failure: update status to `failed`, log error, notify admin
- Rate limit: max 3 concurrent generation tasks

#### 3.5 Post-Generation Translation
**Where:** `backend/services/course_generation_service.py`
**Behavior:**
- After course is generated (in one language), queue translation for the other language
- Use existing `translate_course_async(course_id)` from translation engine
- Both Arabic and English versions should be complete before publishing

---

## Phase 4: Continuous Course Expansion 🔧

**Objective:** Automatically generate ~50 new courses per week across industries.

### What Needs To Be Built

#### 4.1 Course Expansion Scheduler
**Where:** New file `backend/tasks/course_expansion.py`
**Behavior:**
- Scheduled task (via django-crontab): runs daily
- Logic:
  1. Query PlatformSettings for `auto_expansion_enabled` flag and `weekly_target` (default 50)
  2. Calculate how many courses to generate today: `weekly_target / 7` ≈ 7-8 per day
  3. Determine topics by:
     - Analyzing existing category gaps (categories with < N courses)
     - Using trending topics list (stored in PlatformSettings JSON field)
     - Rotating through industries
  4. For each topic, create a CourseRequest with `priority='low'` and `auto_approved=True`
  5. Queue generation tasks (staggered, max 2 concurrent)

#### 4.2 PlatformSettings — Expansion Config
**Where:** `backend/api/core/models.py` → PlatformSettings
**New Fields:**
- `auto_expansion_enabled` — BooleanField(default=False)
- `weekly_course_target` — IntegerField(default=50)
- `expansion_industries` — JSONField(default=list) — list of industries to rotate through
- `expansion_difficulties` — JSONField(default=list) — distribution: ["beginner": 30%, "intermediate": 50%, "advanced": 20%]

#### 4.3 Content Freshness
**Where:** In the generation system prompt
**Rules:**
- Always reflect latest technologies and best practices
- Include version numbers for tech courses (e.g., "React 19", "Python 3.12")
- Reference current industry standards
- Avoid outdated frameworks or deprecated methods

---

## Phase 5: Multilingual & Writing Standards 🔧

**Objective:** Ensure every course has both Arabic and English versions with professional writing quality.

### What Already Exists
- All models have bilingual fields (`title`/`title_ar`, `description`/`description_ar`, etc.)
- Translation pipeline in `backend/api/translation/engine.py`
- TranslationGlossary model for consistent terminology
- `translate_course_async()` for background translation
- i18next on frontend with AR/EN switching
- `Accept-Language` header support in API

### What Needs Improvement

#### 5.1 Full Course Language Switching
**Where:** Backend API serializers for Course, Module, Lesson, Card
**Behavior:**
- When platform language changes (via Accept-Language header or user preference), return the correct language version for ALL fields:
  - Lessons
  - Chapters/Modules
  - Quizzes (questions + options)
  - Exercises
  - Assignments
  - Descriptions
  - All metadata
- Fallback: if target language field is empty, return the other language (never return empty)
- Frontend should NOT need to manually pick `title` vs `title_ar` — API returns the right one

#### 5.2 Writing Quality in Generation Prompts
**Where:** `backend/services/course_generation_service.py` system prompts
**Rules for Arabic:**
- Use Modern Standard Arabic (فصحى)
- Proper Arabic punctuation: ، ؛ ؟ !
- NO random dashes or hyphens between words
- Structured layout: headers, numbered lists, bullet points
- Each paragraph max 3 sentences
- Keep English technical terms in English when translation reduces clarity
- Numbered lists: ١- ٢- ٣-
- Bullet points: •

**Rules for English:**
- Professional, clear, concise
- Active voice preferred
- Avoid jargon unless the course is advanced
- Proper grammar and formatting
- No wall-of-text content

#### 5.3 Automatic Classification
**Where:** `backend/services/course_generation_service.py`
**Behavior:**
- Every generated course should be automatically assigned:
  - Category + Subcategory (from existing CourseCategory hierarchy)
  - Domain (from existing Domain model)
  - Difficulty level
  - Estimated duration
- AI should determine the best classification based on content
- Include classification step in the generation prompt

---

## Phase 6: Leaderboard — Weekly/Monthly Views 🔧

**Objective:** Support multiple leaderboard time periods.

### What Already Exists
- `backend/tasks/gamification_tasks.py` → `get_leaderboard(period)` supports daily/weekly/monthly/all-time
- `backend/api/gamification/leaderboard_view.py` → API endpoint (all-time only)
- `frontend/src/pages/Leaderboard.tsx` → Domain filter tabs, no time period support

### What Needs To Be Built

#### 6.1 Update Leaderboard API
**Where:** `backend/api/gamification/leaderboard_view.py`
**Changes:**
- Add `period` query parameter: `all-time` (default), `weekly`, `monthly`
- When `period=weekly`: filter XPTransaction to last 7 days
- When `period=monthly`: filter XPTransaction to last 30 days
- Keep existing `limit` and domain filtering

#### 6.2 Update Leaderboard Frontend
**Where:** `frontend/src/pages/Leaderboard.tsx`
**Changes:**
- Add period toggle tabs: "All Time" | "This Week" | "This Month"
- Pass `period` parameter to `gamificationApi.fetchLeaderboard()`
- Update the API function in `frontend/src/api/index.ts` to accept period parameter
- Animate tab transitions

---

## Phase 7: Admin Dashboard Enhancements 🔧

**Objective:** Give administrator complete control over all platform systems.

### What Already Exists
- Full Django Unfold admin with 10 sidebar sections
- PlatformSettings singleton (AI config, features, security)
- All models registered with rich admin views
- Certificate template management
- AI prompt template management with versioning
- Course translation trigger action
- Analytics models (UserActivity, CourseAnalytics, PlatformMetrics)

### What Needs To Be Built

#### 7.1 Course Request Management Panel
**Where:** `backend/api/courses/admin.py`
**Features:**
- CourseRequestAdmin with:
  - Status workflow badges (pending → approved → generating → generated → published)
  - "Approve & Generate" action
  - "Reject" action with reason field
  - "Publish Generated Course" action
  - Demand count display
  - Conversation context viewer (read-only JSON pretty-printed)
  - Link to generated course if exists
  - Filters by status, priority, category

#### 7.2 Course Generation Settings in PlatformSettings
**Where:** `backend/api/core/admin.py` → PlatformSettingsAdmin
**Add fieldset:** "Course Generation"
- `course_generation_mode` (manual/automatic toggle)
- `auto_generate_threshold`
- `auto_publish`
- `auto_expansion_enabled`
- `weekly_course_target`
- `expansion_industries`

#### 7.3 Marketing & User Management Tools
**Where:** `backend/api/users/admin.py` (enhance existing)
**Features:**
- User segments (filter by: active/inactive, enrolled/not, skill_level, last_login date range, domain interest)
- Bulk email action: select users → compose email → send via GmailAccount
- User activity summary in detail view (last login, courses enrolled, XP, badges)
- "Send Re-engagement Email" action for inactive users
- Export user segments to CSV

#### 7.4 Analytics Dashboard Widgets ✅
**Where:** `backend/config/settings/base.py` → UNFOLD config `DASHBOARD_CALLBACK`
**Widgets on admin homepage:**
- Total users / new this week / active today (from PlatformMetrics)
- Course enrollments / completions this month
- AI usage: requests today, tokens consumed (from AIUsageLog)
- Top 5 courses by enrollment
- Course generation queue status
- Email delivery stats (from EmailLog)

#### 7.5 Email Account Management UI ✅
**Where:** Already exists via `GmailAccount` admin — verify completeness
**Ensure:**
- Admin can add multiple sender email accounts
- Switch primary account without code changes
- View daily send counts and limits
- Each account has its own credentials file reference
- Status indicators (active/inactive, daily limit reached)

---

## Phase 8: Email Automation 🔧

**Objective:** Wire up automated email triggers and scheduling.

### What Already Exists
- `NotificationService` with methods for all email types (enrollment, achievement, streak, completion, re-engagement, digest, level-up, certificate)
- `NotificationPreference` model (per-user opt-in/out per type)
- `EmailLog` model (tracks delivery status)
- `backend/tasks/notification_tasks.py` — task functions defined
- Gmail OAuth2 multi-account rotation

### What Needs To Be Built

#### 8.1 Wire Signal-Based Triggers
**Where:** `backend/api/courses/signals.py` (new file) and `backend/api/gamification/signals.py` (new file)
**Triggers:**
- `post_save` on `CourseEnrollment` (status=enrolled) → send enrollment confirmation email
- `post_save` on `CourseEnrollment` (status=completed) → send completion email + certificate
- `post_save` on `UserBadge` → send achievement email
- `post_save` on `CourseRequest` (status=published) → notify requesting user that course is ready

#### 8.2 Scheduled Email Tasks
**Where:** `backend/config/settings/base.py` → `CRONJOBS` list (django-crontab)
**Schedule:**
- Daily 8 AM: streak warning emails (users whose streak is about to break)
- Weekly Sunday: weekly digest emails
- Daily: re-engagement scan (users inactive > 7 days → re-engagement email)
- Respect user notification preferences before sending

#### 8.3 New Course Announcement Email
**Where:** `backend/services/notification_service.py` (add method)
**Method:** `send_new_course_announcement(course, target_users)`
**Behavior:**
- When a new course is published, email users who:
  - Have the same domain/category interest
  - Previously requested similar content
  - Have notification preferences allowing promotions
- Include course title, description, direct link

#### 8.4 Admin Email Controls
**Where:** PlatformSettings + Admin UI
**Fields:**
- `email_automation_enabled` — BooleanField(default=True)
- `digest_frequency` — CharField choices: `daily`, `weekly`, `biweekly` (default: `weekly`)
- `reengagement_days_threshold` — IntegerField(default=7)
- `streak_warning_hours_before` — IntegerField(default=6)

---

## Phase 9: Notification System — Course Request Lifecycle 🔧

**Objective:** Fully automated notification pipeline for course request completion.

### What Already Exists
- `Notification` model (7 types: course, achievement, reminder, system, social, streak, promotion)
- `NotificationPreference` per user
- Frontend notifications page + unread count in navbar

### What Needs To Be Built

#### 9.1 Course Request Notifications
**Where:** `backend/services/notification_service.py` (add methods)
**Notifications:**
- When request is submitted: in-app notification to admin ("New course request: [title]")
- When course is generated: in-app notification to admin ("Course generated: [title] — ready for review")
- When course is published: in-app + email to requesting user ("Your requested course is now available!")
  - Include direct link to the course
  - Personalized message referencing their original request

#### 9.2 Auto-Notification Workflow
**Where:** `backend/api/courses/signals.py`
**Behavior:**
- On CourseRequest status change to `published`:
  - Create Notification for the user (type='course', action_url=course detail URL)
  - Queue email send (via django-rq)
  - Mark EmailLog entry
- All fully automated — no manual step required

---

## Phase 10: SEO Optimization 🔧

**Objective:** Implement international SEO best practices.

### What Already Exists
- `frontend/src/components/SEO.tsx` — react-helmet-async for page title + meta + OG tags
- `frontend/public/robots.txt` — allows all crawlers
- Course model has `meta_description` / `meta_description_ar` fields

### What Needs To Be Built

#### 10.1 Backend Sitemap
**Where:** `backend/config/urls.py` + new sitemap classes
**Implementation:**
- Add `django.contrib.sitemaps` to INSTALLED_APPS
- Create sitemap classes:
  - `CourseSitemap` — all published courses (priority 0.8, weekly changefreq)
  - `CategorySitemap` — all categories (priority 0.6)
  - `StaticSitemap` — landing, catalog, leaderboard (priority 1.0 for landing)
- Register at `/sitemap.xml`
- Update `robots.txt` to point to `https://edu.usamif.com/sitemap.xml`
- Include both language alternates (`hreflang="ar"` and `hreflang="en"`)

#### 10.2 Structured Data (JSON-LD)
**Where:** `frontend/src/components/SEO.tsx` (enhance)
**Add:**
- Course pages: `Course` schema (name, description, provider, offers, aggregateRating)
- Landing page: `Organization` + `WebSite` schema
- Breadcrumb schema on course detail pages

#### 10.3 Meta Tags Per Page
**Where:** Each page component using the SEO component
**Verify:**
- Every page sets unique title and description
- Course pages use course-specific OG image (thumbnail or generated)
- Canonical URLs set correctly
- Arabic pages get `lang="ar"` and English pages get `lang="en"`

#### 10.4 Performance SEO ✅
**Where:** Backend + Frontend
**Checklist:**
- Images have `loading="lazy"` and `decoding="async"` ← already done on course cards
- Font preload links for Poppins and Cairo
- Meta viewport tag ← already set
- Proper heading hierarchy (h1 → h2 → h3) on all pages

---

## Phase 11: Performance, Accessibility & Security 🔧

**Objective:** Production hardening.

### What Already Exists
- React.lazy + Suspense for all routes
- `prefers-reduced-motion` CSS in index.css
- CSRF + CORS configured
- Rate limiting on auth endpoints (django-ratelimit)
- JWT refresh token flow
- Frontend error boundary (NotFound page)

### What Needs To Be Verified/Fixed

#### 11.1 Backend Security Checklist
- [ ] `DEBUG=False` in production settings (verify on server)
- [ ] `SECRET_KEY` is unique (not Django default)
- [ ] `SECURE_SSL_REDIRECT=True`
- [ ] `SECURE_HSTS_SECONDS=31536000`
- [ ] `SECURE_CONTENT_TYPE_NOSNIFF=True`
- [ ] `X_FRAME_OPTIONS = 'DENY'`
- [ ] Rate limiting on AI endpoints (30 req/hour per user) ← add if missing
- [ ] Input sanitization on user content (bleach or similar)
- [ ] ALLOWED_HOSTS properly set for production domain

#### 11.2 Frontend Accessibility
- [ ] All interactive elements have visible focus rings
- [ ] Color contrast 4.5:1 minimum for body text
- [ ] All images have alt text
- [ ] Icon-only buttons have aria-label ← already done in Navbar
- [ ] Form inputs have associated labels
- [ ] Proper heading hierarchy per page
- [ ] Skip navigation link
- [ ] Keyboard navigation works throughout

#### 11.3 Health Check Endpoint
**Where:** `backend/config/urls.py`
**Endpoint:** `GET /api/v1/health/`
**Returns:** `{"status": "ok", "database": "ok", "redis": "ok", "version": "1.0.0"}`

---

## Phase 12: Full Localization & RTL Verification ✅ **COMPLETE**

**Objective:** Ensure platform feels native in Arabic.

### What Already Exists
- i18n files: `frontend/src/i18n/en.json` and `ar.json` with full key coverage
- Cairo font loaded for Arabic
- `dir="rtl"` set on language change
- RTL CSS rules in `index.css`

### What Needs Verification

#### 12.1 Complete i18n Key Coverage ✅
**COMPLETED:** All hardcoded strings replaced with t() in:
- ✅ CoursePlayer (filters, modal, completion, all UI elements)
- ✅ MyLearning (stats, enrollment cards, empty states)
- ✅ Notifications (filters, cards, empty states, time ago)
- ✅ Onboarding (already had full i18n)
- ✅ Landing, CourseCatalog, CourseDetail, AICoach, Login, Register (Phase 12)
- 80+ new translation keys added to en.json and ar.json

#### 12.2 RTL Layout Fixes ✅
**COMPLETED:** All pages now have RTL text direction support:
- ✅ Added `dir={isAr ? 'rtl' : 'ltr'}` to text-containing elements
- ✅ 10 pages with RTL support: Landing, CourseDetail, AICoach, Onboarding, CourseCatalog, CoursePlayer, Badges, CareerPaths, Leaderboard, MyCareerPath
- ✅ Logical margin/padding used (ms-*, me-*, ps-*, pe-*)
- ✅ Directional icons use rtl:rotate-180 where needed

#### 12.3 API Language Response ✅
**COMPLETED:** All API serializers now return localized content:
- ✅ Query parameter support: `?lang=ar` or `?lang=en`
- ✅ Accept-Language header support (e.g., `Accept-Language: ar`)
- ✅ Fallback to English when Arabic translation missing
- ✅ Courses API: titles, descriptions, categories, cards
- ✅ Careers API: career goals, roadmaps, stages, milestones
- ✅ Certificates API: course titles in certificates
- ✅ Helper functions `get_lang()` and `localized()` used across all serializers

---

## Phase 13: Deployment & Final QA 🔧

**Objective:** Production deployment pipeline and verification.

### What Already Exists
- `deploy.sh` on server (pulls main, restarts)
- Nginx + Gunicorn + PostgreSQL + Redis on Ubuntu 24.04
- Domain: edu.usamif.com with SSL

### What Needs To Be Built

#### 13.1 Production Verification Script ✅
**Location:** `scripts/verify_production.sh` (EXISTS)
**Features:**
- ✅ Homepage 200 check
- ✅ API health check  
- ✅ Courses API data check (using jq)
- ✅ Login endpoint POST check
- ✅ Static files load check
- ✅ SSL certificate validation
- ✅ DEBUG=False verification
- ✅ Color-coded output + summary
**Usage:** `bash scripts/verify_production.sh`

#### 13.2 Final QA Checklist
- [ ] Register new account → welcome email received
- [ ] Login → dashboard loads
- [ ] Browse courses → cards display correctly in both languages
- [ ] Enroll in course → player works, cards flip
- [ ] Complete cards → progress updates, XP awarded
- [ ] AI Coach (Masar) → responds intelligently, recommends platform courses only
- [ ] Onboarding quiz → generates learning path
- [ ] Certificate → generates PDF on course completion
- [ ] Admin panel → all sections accessible, course generation works
- [ ] Arabic mode → entire UI is RTL and Arabic
- [ ] Mobile → responsive, usable, touch targets adequate
- [ ] Leaderboard → shows weekly/monthly/all-time views
- [ ] Notifications → in-app + email working

---

## Execution Order & Dependencies

```
Phase 1 (Masar) ─────────────┐
Phase 2 (Course Requests) ───┤── These 4 phases are sequential (each depends on prior)
Phase 3 (Generation Workflow)─┤
Phase 4 (Auto Expansion) ────┘

Phase 5 (Multilingual) ──── Can run after Phase 3 (generation must exist first)

Phase 6 (Leaderboard) ───── Independent — can run anytime
Phase 7 (Admin Dashboard) ─ Run after Phases 2-3 (needs CourseRequest model)
Phase 8 (Email Automation)── Run after Phase 7 (admin controls needed)
Phase 9 (Notifications) ──── Run after Phase 8 (email triggers needed)

Phase 10 (SEO) ──────────── Independent — can run anytime
Phase 11 (Security) ─────── Run near end (after features stable)
Phase 12 (Localization) ──── Run near end (after all content finalized)
Phase 13 (Deployment/QA) ─── Run last
```

**Recommended execution path:**
1. Phases 1 → 2 → 3 → 4 (core AI pipeline, sequential)
2. Then in parallel: Phase 5 + Phase 6 + Phase 7
3. Then: Phase 8 → Phase 9
4. Then: Phase 10 + Phase 11 + Phase 12 (in parallel)
5. Finally: Phase 13

**Estimated effort:** 10-14 sessions of focused implementation work.
