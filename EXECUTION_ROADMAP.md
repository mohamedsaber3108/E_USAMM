# E-USAM Execution Roadmap

> **This is the ONLY execution file for the project.**
> Send Claude one phase at a time. Each phase is self-contained.
> Do not skip phases. Do not reorder phases.

---

## Project Context (Always Valid)

- **Stack:** Django 5.2 + DRF backend, React 18 + TypeScript + Vite + Tailwind + shadcn/ui frontend
- **AI Provider:** Amazon Bedrock (Converse API), region `us-east-2`
- **AI Models Available:** `amazon.nova-lite-v1:0` (confirmed working), `meta.llama4-scout-17b-instruct-v1:0`, `meta.llama4-maverick-17b-instruct-v1:0`
- **Database:** PostgreSQL + Redis
- **Admin:** Django Unfold
- **Auth:** JWT with HTTP-only cookies (dj-rest-auth + simplejwt)
- **Languages:** Arabic (primary) + English, RTL support, i18next on frontend
- **Domain:** https://edu.usamif.com
- **AI Assistant Name:** Masar (مسار)
- **Email:** Gmail OAuth2, sender: career@usamif.com
- **Branch:** `production-ready` (will merge to `main` for deployment)
- **Deploy:** `bash deploy.sh` on production server (pulls main, restarts services)

---

## Phase 0: Quick Wins & Immediate Fixes
**Objective:** Fix small issues that take minutes, not hours. Ship visual improvements and functional fixes users notice immediately.

### 0.1 Typography Weight Fix
**What:** The frontend body text uses `font-weight: 200` which is too light and hard to read.
**Where:** `frontend/tailwind.config.ts` or wherever the base font weight is defined.
**Behavior:** Change default body font weight from 200 to 400. Headings should use 600 (semibold). Secondary text uses 500 (medium).

### 0.2 Add Animation Keyframes
**What:** Add reusable animation keyframes to the Tailwind config for use across the app.
**Where:** `frontend/tailwind.config.ts` in the `theme.extend.keyframes` and `theme.extend.animation` sections.
**Add these:**
- `shimmer`: background position slides from -200% to 200% (2s infinite linear) — for skeleton loading states
- `bounce-subtle`: translateY(0) → translateY(-4px) → translateY(0) (2s ease-in-out infinite) — for floating elements
- `gradient-shift`: background-position shifts 0% → 100% → 0% (3s ease infinite) — for gradient backgrounds
- `fade-in-up`: opacity 0 + translateY(20px) → opacity 1 + translateY(0) (0.5s ease-out) — for page load

### 0.3 Color Palette Extension
**What:** Add extended brand colors as CSS custom properties for consistent use.
**Where:** `frontend/src/index.css` (or the global CSS file where CSS variables are defined).
**Add:**
- `--accent-orange: 25 95% 58%`
- `--accent-purple: 270 75% 60%`
- `--accent-emerald: 160 84% 45%`
- Difficulty badge colors: beginner=emerald, intermediate=blue, advanced=rose

### 0.4 Course Card Hover States
**What:** Current cards have minimal hover feedback. Add lift + shadow on hover.
**Where:** The course card component (likely `frontend/src/components/CourseCard.tsx` or similar).
**Behavior:** On hover: `translate-y-[-8px]`, shadow expands from `shadow-sm` to `shadow-xl`, transition duration 300ms ease-out. Thumbnail should scale to 1.05 on hover with overflow hidden on container.

### 0.5 Skeleton Loading States
**What:** Replace plain `animate-pulse` placeholders with the shimmer animation from 0.2.
**Where:** Any loading/skeleton components in the frontend.
**Behavior:** Use a gradient background that slides horizontally (shimmer effect) instead of opacity pulse.

### 0.6 Fix HTML lang Attribute for RTL
**What:** When Arabic is selected, the `<html>` tag must have `dir="rtl"` and `lang="ar"`.
**Where:** `frontend/src/main.tsx` or the i18n initialization code.
**Behavior:** On language change, dynamically set `document.documentElement.dir` and `document.documentElement.lang`. Default to Arabic (`ar`, `rtl`).

---

## Phase 1: UI/UX Redesign — Layout, Cards, Landing Page
**Objective:** Make the platform look professional and modern. This is what users see first.

### Important Context
- Frontend uses Tailwind CSS + shadcn/ui components
- Existing pages: Landing, CourseCatalog, CourseDetail, CoursePlayer, AICoach, MyLearning, Leaderboard, Badges, Login, Register
- Arabic fonts: Cairo (already loaded via Google Fonts)
- English fonts: Poppins (already loaded)
- Color scheme: Teal-based dark theme with warm accents

### 1.1 Course Card Redesign
**What:** Complete visual overhaul of course cards across the platform.
**Requirements:**
- When no thumbnail image exists, show a gradient overlay with subtle geometric pattern (dots or waves) instead of a giant placeholder letter
- Difficulty badge: positioned bottom-left of thumbnail area with glassmorphism (`bg-white/20 backdrop-blur-md border border-white/30`)
- Badge colors: Beginner = `bg-emerald-500/15 text-emerald-700`, Intermediate = `bg-blue-500/15 text-blue-700`, Advanced = `bg-rose-500/15 text-rose-700`
- Card border: `border-2` with subtle border color, layered shadow (`shadow-sm` default, `shadow-2xl` on hover)
- Content layout: category label (10px uppercase tracking-widest), title (text-base font-semibold leading-tight), instructor (text-sm), metadata split into two rows
- Progress bar: height `h-2.5`, rounded ends, animated gradient fill
- Hover: card lifts `-translate-y-2`, thumbnail scales to `scale-105` (with overflow-hidden on container), shadow expands
- Click: brief `scale-[0.98]` before navigation
- On page load: cards stagger fade-in (each card delayed by 100ms)

### 1.2 Course Catalog Page
**What:** Improve the grid layout and filter UI.
**Requirements:**
- Grid: `grid-cols-1 md:grid-cols-2 xl:grid-cols-3` with `gap-8`
- Filter section: glassmorphism background (`bg-white/50 dark:bg-white/5 backdrop-blur-md`)
- Sticky filter sidebar on desktop, collapsible accordion on mobile
- Animated active states for filter options
- Empty state: friendly illustration + message when no courses match filters
- Page transition: fade-in-up animation on route entry

### 1.3 Landing Page Improvements
**What:** Make the hero section impactful and the feature sections scannable.
**Requirements:**
- Hero headline: larger (`text-5xl md:text-6xl lg:text-7xl`), add animated gradient underline on key phrase
- CTA buttons: larger padding, icon that animates on hover (arrow slides right)
- Stats section: counter-up animation when scrolling into view, numbers at `text-4xl md:text-5xl`
- Feature cards: bento-grid layout (asymmetric sizes), icon animates on card hover
- Featured courses section: horizontal scroll on mobile, grid on desktop
- Smooth scroll between sections

### 1.4 Course Detail Page
**What:** Improve the course overview and enrollment experience.
**Requirements:**
- Extend gradient background in hero header area
- Add breadcrumb navigation (Home > Courses > Category > Course Title)
- Sidebar enrollment card: glassmorphism with `backdrop-blur-xl`
- Tabs: active tab has animated gradient underline, smooth content transition on tab switch
- Card breakdown: use horizontal bar chart with animated bars on load (show percentage of each card type)

### 1.5 Dark Mode Polish
**What:** Ensure dark mode looks intentional, not just inverted.
**Requirements:**
- Increase text contrast: foreground should be at least `0 0% 95%` in dark mode
- Card borders: `border-white/10`
- Shadows: use `shadow-black/40`
- Glass effects: `bg-white/5 backdrop-blur-md`
- Ensure all gradients are slightly darker in dark mode

### 1.6 Responsive Design Fixes
**What:** Verify and fix all breakpoints.
**Requirements:**
- Mobile (<768px): full-width cards, hamburger menu with slide-in drawer, reduce font sizes 10-15%, `px-4` padding
- Tablet (768-1024px): 2-column grid, collapsible filters
- Desktop (>1024px): 3-column grid, sticky sidebar
- All touch targets minimum 44x44px on mobile
- Test Arabic RTL at all breakpoints — margins/paddings must flip correctly

---

## Phase 2: Gmail Email + Notification System
**Objective:** Enable transactional emails (welcome, password reset, course completion, certificates).

### Important Context
- Gmail credentials file: `backend/gmail_credentials.json`
- Sender email: career@usamif.com
- Django settings: `backend/config/settings/base.py`
- Currently may have Brevo/Anymail configuration that should be removed

### 2.1 Gmail OAuth2 Backend Configuration
**What:** Configure Django to send emails via Gmail OAuth2.
**Requirements:**
- Verify `gmail_credentials.json` exists in `backend/` with valid OAuth2 credentials
- Install `django-gmail-oauth2` or configure Gmail SMTP with app password (whichever is already set up)
- Update `base.py` EMAIL settings to use Gmail backend
- Remove any Brevo/Anymail/Sendinblue configuration
- Set `DEFAULT_FROM_EMAIL = "E-USAM <career@usamif.com>"`

### 2.2 Test Email Command
**What:** Create a management command to verify email works.
**Where:** `backend/api/core/management/commands/test_email.py`
**Behavior:** `python manage.py test_email recipient@example.com` sends a test email and reports success/failure with error details.

### 2.3 Email Templates
**What:** Create HTML email templates for key events.
**Templates needed:**
- Welcome email (on registration)
- Password reset
- Course enrollment confirmation
- Course completion + certificate download link
- Weekly learning digest (summary of progress)

**Requirements:**
- All templates bilingual (Arabic primary, English secondary)
- Responsive HTML (works in Gmail, Outlook, Apple Mail)
- Brand colors (teal theme)
- Simple, clean design — no heavy images

### 2.4 Notification Preferences
**What:** Let users control which emails they receive.
**Where:** User profile/settings page + backend model
**Requirements:**
- Toggle for each notification type (welcome, reminders, digest, marketing)
- Respect user preferences before sending
- Unsubscribe link in every email

---

## Phase 3: AI Infrastructure — Service Layer & Model Routing
**Objective:** Build the proper AI service layer that all future AI features depend on.

### Important Context
- Current AI service: `backend/services/ai_service.py`
- Uses Amazon Bedrock Converse API
- Available models in us-east-2: `amazon.nova-lite-v1:0`, `meta.llama4-scout-17b-instruct-v1:0`, `meta.llama4-maverick-17b-instruct-v1:0`
- Credentials: AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, AWS_BEDROCK_REGION in env
- The `gpt-5.4` and `google.gemma-4-e2b` models listed in p8 are NOT available on Bedrock us-east-2. Use the available models instead.

### 3.1 ModelRouter with TaskType Enum
**What:** Create a model routing system that selects the appropriate model per AI task.
**Where:** `backend/services/ai_service.py`
**Requirements:**
- Define `TaskType` enum: `COURSE_GENERATION`, `COURSE_TRANSLATION`, `COACH_RESPOND`, `TUTOR_RESPOND`, `QUIZ_EVALUATE`, `DISCUSSION_EVALUATE`, `RECOMMENDATION`, `SANDBOX_ASSIST`
- Define `ModelConfig` dataclass: `model_id`, `temperature`, `max_tokens`, `system_prompt_template`
- `ModelRouter` class with `get_config(task_type: TaskType) -> ModelConfig`
- Default routing:
  - `COURSE_GENERATION` → `amazon.nova-lite-v1:0` (temp 0.7, max 4096)
  - `COURSE_TRANSLATION` → `amazon.nova-lite-v1:0` (temp 0.3, max 4096)
  - `COACH_RESPOND` → `meta.llama4-scout-17b-instruct-v1:0` (temp 0.7, max 1024)
  - `TUTOR_RESPOND` → `meta.llama4-scout-17b-instruct-v1:0` (temp 0.5, max 1024)
  - `QUIZ_EVALUATE` → `amazon.nova-lite-v1:0` (temp 0.2, max 512)
  - `DISCUSSION_EVALUATE` → `amazon.nova-lite-v1:0` (temp 0.3, max 1024)
  - `RECOMMENDATION` → `meta.llama4-maverick-17b-instruct-v1:0` (temp 0.2, max 2048)
  - `SANDBOX_ASSIST` → `meta.llama4-scout-17b-instruct-v1:0` (temp 0.5, max 1024)
- Models should be configurable via Django admin (store in DB with fallback to defaults)
- Admin UI: show model name, task assignment, temperature, max_tokens, enable/disable

### 3.2 AIContextService
**What:** A service that retrieves structured context from the database for AI prompts.
**Where:** `backend/services/ai_context_service.py` (new file)
**Requirements:**
- `get_card_context(card_id, user_id)` → returns card content, course info, user progress
- `get_course_context(course_id)` → returns course metadata, modules, card types, difficulty
- `get_user_learning_context(user_id)` → returns completed courses, current enrollments, skill level, XP
- `get_recommendation_context(user_id)` → returns user profile + all published courses with metadata
- All methods return Python dicts (not querysets) — ready to serialize into AI prompts
- Never include sensitive data (passwords, emails, payment info) in context
- Use select_related/prefetch_related for efficiency
- Cache course/category data in Redis (5 min TTL) since it changes infrequently

### 3.3 Rate Limiting & Cost Control
**What:** Prevent AI abuse and control costs.
**Requirements:**
- Per-user rate limit: max 30 AI requests per hour (configurable in admin)
- Per-model daily token budget (configurable, default 1M tokens/day)
- Track usage: store each AI call (user, task_type, model, input_tokens, output_tokens, timestamp)
- Admin dashboard widget showing daily/weekly AI usage and cost estimates
- When budget exceeded: return friendly "AI is busy, try again later" message

### 3.4 Refactor Existing AI Endpoints
**What:** Update existing coach/tutor/generate endpoints to use the new ModelRouter and AIContextService.
**Requirements:**
- `coach_respond()` → use `ModelRouter.get_config(TaskType.COACH_RESPOND)` + inject user context from AIContextService
- `tutor_respond()` → same pattern with TUTOR_RESPOND
- `generate_course_content()` → use COURSE_GENERATION config + course context
- All endpoints should log usage to the tracking table
- All endpoints should check rate limits before calling Bedrock

---

## Phase 4: Automated Translation Pipeline
**Objective:** When a course is created or updated in one language, automatically generate the other language.

### Important Context
- Courses have bilingual fields: `title`/`title_ar`, `description`/`description_ar`, etc.
- Cards have `content`/`content_ar`, `details` JSON (which contains nested text)
- The AI model for translation should use low temperature (0.3) for consistency
- Translation should be async (background task) to not block admin UI

### 4.1 Translation Detection
**What:** Detect when content is saved with one language missing.
**Where:** Django signal or model save override on Course, Module, Lesson, Card models.
**Behavior:**
- On save, check if `title` exists but `title_ar` is empty (or vice versa)
- If missing language detected, queue a translation task
- Mark content as "translation_pending" in a status field

### 4.2 Translation Task (Celery/Background)
**What:** Background task that translates content via Bedrock.
**Where:** `backend/services/translation_service.py` (new file)
**Requirements:**
- Accept: model instance type, instance ID, source language, list of fields to translate
- Build prompt with: source text, domain context (course category), terminology glossary
- Glossary terms (stored in DB or config): "course"="دورة", "card"="بطاقة", "learning path"="مسار تعليمي", "quiz"="اختبار", "assignment"="مهمة", etc.
- Prompt rules: professional translation, not literal; preserve formatting; keep English technical terms; use MSA Arabic
- Parse AI response (expect JSON mapping field→translation)
- Save translations to the model instance
- Mark as "translated_by_ai" (vs "human_reviewed")
- On failure: log error, mark as "translation_failed", notify admin

### 4.3 Bulk Translation Admin Action
**What:** Admin action to translate all untranslated content.
**Where:** Unfold admin, Course/Card list pages.
**Requirements:**
- "Translate Selected" action in admin list view
- "Translate All Missing" button on a dedicated admin page
- Progress indicator (X of Y translated)
- Skip content already marked "human_reviewed"
- Process in batches of 5 to respect rate limits

### 4.4 Translation Quality Controls
**What:** Let admins review and approve AI translations.
**Requirements:**
- Add `translation_status` field to translatable models: `original`, `ai_translated`, `human_reviewed`
- Admin filter to show only "ai_translated" (needs review) content
- Side-by-side editor in admin: English on left, Arabic on right
- "Approve" button that sets status to "human_reviewed"
- Once "human_reviewed", auto-translation never overwrites it

---

## Phase 5: AI Course Recommendation System
**Objective:** Personalized course recommendations based on user assessment.

### Important Context
- AIContextService from Phase 3 provides `get_recommendation_context(user_id)`
- ModelRouter routes RECOMMENDATION task to `meta.llama4-maverick-17b-instruct-v1:0`
- Must only recommend courses that exist in the platform DB
- Learning paths / roadmaps may already have a model — check `backend/api/` for existing LearningPath models

### 5.1 Onboarding Quiz Models
**What:** Database models to store quiz questions and user responses.
**Where:** `backend/api/recommendations/` (new app or add to existing)
**Models:**
- `OnboardingQuestion`: text, text_ar, question_type (multiple_choice, scale, open), options JSON, dimension (skill_level, experience, goals, time_commitment, learning_style), order, is_active
- `OnboardingResponse`: user (FK), question (FK), answer JSON, created_at
- `UserLearningProfile`: user (OneToOne), skill_level, career_goals, time_per_week, learning_pace, preferred_style, recommended_path (FK to LearningPath), profile_generated_at

### 5.2 Onboarding Quiz API
**What:** Endpoints to serve quiz and collect responses.
**Endpoints:**
- `GET /api/v1/onboarding/questions/` — returns active questions in order
- `POST /api/v1/onboarding/responses/` — accepts all answers, triggers recommendation
- `GET /api/v1/onboarding/status/` — returns whether user has completed onboarding
**Behavior:**
- Questions adapt based on previous answers (if user says "beginner", skip advanced questions)
- After submission, immediately queue recommendation generation

### 5.3 Recommendation Engine
**What:** AI generates a personalized learning path from quiz responses + course catalog.
**Where:** `backend/services/recommendation_service.py`
**Requirements:**
- Retrieve: user's quiz responses, all published courses with metadata, existing learning paths
- Build structured prompt: user profile summary + available courses (ID, title, difficulty, category, skills, duration, prerequisites)
- AI returns JSON: `{goal: string, phases: [{title, courses: [{course_id, reason}]}], estimated_months}`
- Validate: all course_ids exist, prerequisites are respected, difficulty progression makes sense
- Store result as a LearningPath linked to the user
- Present to user with visual roadmap

### 5.4 Recommendation Frontend
**What:** Onboarding quiz UI + recommendation display.
**Pages:**
- `/onboarding` — multi-step quiz form (progress bar, one question per step or grouped)
- Recommendation result page — visual roadmap with phases, course cards, "Accept Path" button
- Dashboard widget showing current recommended path progress
**Requirements:**
- Smooth step transitions (slide left/right)
- Loading state while AI generates ("Building your personalized path...")
- Arabic/English support for all quiz content
- "Skip for now" option (can take quiz later from profile)
- "Retake quiz" option in profile settings

---

## Phase 6: AI Sandbox / Workspace
**Objective:** AI-powered learning workspace that appears in interactive cards (Discussion, Action, Quiz).

### Important Context
- Cards have types: Knowledge, Quiz, Action, Discussion, Power
- Card player: `frontend/src/pages/CoursePlayer.tsx` (or similar)
- AIContextService provides card + course + user context
- Must support both Arabic and English responses
- Masar identity should be used for all AI interactions in the workspace

### 6.1 Sandbox Backend API
**What:** API endpoint for AI workspace interactions.
**Endpoint:** `POST /api/v1/sandbox/interact/`
**Request:** `{card_id, message, conversation_history: [], context_type: "hint"|"evaluate"|"discuss"|"explain"}`
**Response:** `{response, feedback_type, score (optional), xp_awarded (optional), suggestions: []}`
**Requirements:**
- Use AIContextService to get card content + user progress
- Build prompt based on card type:
  - Quiz cards: evaluate answer, explain why right/wrong, suggest review
  - Discussion cards: encourage critical thinking, ask probing questions, evaluate depth
  - Action cards: evaluate submission against rubric, provide step-by-step feedback
- Maintain conversation history (stored in session or passed from frontend)
- Award XP on successful completion (update CardProgress)
- Rate limit: 10 interactions per card per hour

### 6.2 Course-Specific AI Templates
**What:** Different AI behavior per course category.
**Where:** `backend/services/sandbox_templates.py` or stored in DB via admin.
**Templates:**
- Technical (Programming): focus on logic, debugging, code review, best practices
- Business: assess strategic thinking, decision frameworks, real-world applicability
- Marketing: evaluate creativity, messaging clarity, audience understanding
- Design: evaluate user-centered principles, accessibility, visual hierarchy
- General: balanced feedback on comprehension and articulation
**Requirements:**
- Template includes: system prompt additions, evaluation criteria, feedback style, scoring rubric
- Admin can create/edit templates and assign to categories
- Fallback to "General" template if none assigned

### 6.3 Sandbox Frontend Component
**What:** AI workspace panel in the card player.
**Where:** New component embedded in card modal/player.
**Requirements:**
- Collapsible panel (right side on desktop, bottom sheet on mobile)
- Chat-like interface with Masar avatar (م)
- Shows card context at top ("Working on: [card title]")
- Quick action buttons: "Get Hint", "Check My Answer", "Explain This", "Discuss"
- Message history within session
- Typing indicator while AI responds
- XP award animation when points earned
- "Start Fresh" button to reset conversation
- Arabic/English based on user language preference
- Accessible: keyboard navigable, screen reader friendly

### 6.4 Graduated Hints System
**What:** Instead of giving full answers, provide progressive hints.
**Requirements:**
- First hint: vague direction ("Think about what happens when...")
- Second hint: more specific guidance ("Consider the relationship between X and Y")
- Third hint: near-answer ("The answer involves applying [concept] to [scenario]")
- Each hint costs fewer XP (full answer = 0 XP, first hint = 80% XP, etc.)
- User must explicitly request next hint (not auto-revealed)
- Show hint level indicator ("Hint 1 of 3")

---

## Phase 7: Admin Dashboard Enhancements
**Objective:** Give administrators complete control without touching code or database.

### Important Context
- Admin uses Django Unfold (already configured with sidebar)
- Models already registered (41 models per commit history)
- Admin URL: /admin/
- Need to add: analytics widgets, certificate templates, AI config, learning path builder

### 7.1 Analytics Dashboard Widgets
**What:** Overview metrics on the admin home page.
**Widgets:**
- Total users / new this week / active today
- Course enrollments / completions this month
- AI usage: requests today, tokens consumed, estimated cost
- Top 5 courses by enrollment
- User activity graph (line chart, last 30 days)
**Requirements:**
- Use Unfold's dashboard customization (cards/widgets)
- Data from Django ORM aggregations
- Refresh on page load (no real-time needed)
- Numbers should be formatted with locale separators

### 7.2 Certificate Template Management
**What:** Admin can create and manage certificate templates.
**Model fields:** name, layout (landscape/portrait), background_image, logo, signature_image, primary_color, secondary_color, text_color, title_text, body_text, footer_text, signature_name, signature_title, is_default, assigned_courses (M2M)
**Admin features:**
- Visual preview of certificate with sample data
- Upload images for background/logo/signature
- Color pickers for color fields
- Assign template to specific courses or set as global default
- "Issue Certificate" action from user admin (select user + course)

### 7.3 AI Configuration Panel
**What:** Admin page to manage AI models and prompts without code changes.
**Requirements:**
- List all TaskTypes with currently assigned model, temperature, max_tokens
- Edit model assignment per task (dropdown of available models)
- Edit system prompts per task (textarea with variable placeholders documented)
- "Test Prompt" button: enter sample input, see AI response
- Prompt version history (save previous versions, one-click revert)
- Usage stats per model (requests, tokens, last used)

### 7.4 Learning Path Builder
**What:** Admin can define career-based learning paths visually.
**Model:** LearningPath → Stages → Milestones (linked to courses)
**Admin features:**
- Create path with title, description, target career, estimated duration
- Add stages (Foundations, Intermediate, Advanced, Specialization)
- Within each stage, add milestones linking to courses with ordering
- Set XP rewards per milestone
- Drag-and-drop reordering of stages and milestones
- Assign paths to users manually
- View how many users are on each path

### 7.5 Content Translation Status View
**What:** Admin page showing translation coverage.
**Requirements:**
- Table: content type, total items, fully translated, AI translated (needs review), missing translation
- Filter by status (show only untranslated)
- Bulk action: "Translate All Missing" (queues background translation)
- Per-item: side-by-side editor (EN | AR) with "Approve Translation" button

---

## Phase 8: Full Localization & RTL Verification
**Objective:** Ensure the platform feels native in Arabic. Every page, every component.

### Important Context
- i18n files: `frontend/src/i18n/en.json` and `ar.json`
- Fonts: Cairo (Arabic), Poppins (English) — already loaded
- RTL handled by `dir="rtl"` on html element
- Some components may have hardcoded LTR margins/paddings

### 8.1 Complete i18n Key Coverage
**What:** Every user-visible string must come from i18n, not hardcoded.
**Verify and fix:**
- All page titles and headings
- All button labels
- All form labels and placeholders
- All error messages and validation text
- All empty states ("No courses found", "No notifications")
- All loading states
- Toast/notification messages
- Modal titles and content
- Footer content
- Any string in JSX that isn't a variable

### 8.2 RTL Layout Fixes
**What:** Verify every page renders correctly in RTL.
**Common issues to fix:**
- Margins: `ml-4` must become `ms-4` (logical properties) or use RTL-aware classes
- Icons: arrows, chevrons must flip direction
- Text alignment: should follow document direction
- Flexbox: `flex-row` items should reverse in RTL
- Absolute positioning: `left-0` → `start-0`
- Border radius: `rounded-l-lg` → `rounded-s-lg`
- Scrollbar position
- Number formatting (Arabic numerals optional, but alignment matters)

### 8.3 Arabic Content Quality
**What:** Verify all Arabic translations are natural and professional.
**Check:**
- No machine-translation artifacts
- Proper Arabic punctuation (، not ,)
- Technical terms kept in English where appropriate
- Consistent terminology (same word for same concept everywhere)
- No mixed-direction text issues (English words in Arabic flow correctly)
- Font renders correctly at all sizes (Cairo supports all needed weights)

### 8.4 Dynamic Content Localization
**What:** Content from the API (course titles, card content) displays in the correct language.
**Requirements:**
- API should return language-appropriate fields based on Accept-Language header or user preference
- Fallback: if Arabic content missing, show English (don't show empty)
- Dates: format according to locale (not hardcoded US format)
- Numbers: use locale-appropriate formatting
- Currency: if applicable, show in appropriate format

---

## Phase 9: Performance, Accessibility & Security Hardening
**Objective:** Production-quality polish. Fast, accessible, secure.

### 9.1 Frontend Performance
**Requirements:**
- Lazy load all route-level components (React.lazy + Suspense) — verify this is done
- Images: add `loading="lazy"` and `decoding="async"` to all images
- Bundle analysis: ensure no single chunk exceeds 300KB gzipped
- Add `prefers-reduced-motion` media query: disable animations when user prefers
- Memoize expensive computations (course filtering, sorting)
- Debounce search inputs (300ms)

### 9.2 Accessibility (WCAG 2.1 AA)
**Requirements:**
- All interactive elements: visible focus rings (`focus-visible:ring-2 ring-primary`)
- Color contrast: 4.5:1 minimum for body text, 3:1 for large text
- All images: descriptive alt text
- Icon-only buttons: `aria-label`
- Form inputs: associated `<label>` elements
- Error messages: connected to inputs via `aria-describedby`
- Page structure: proper heading hierarchy (h1 → h2 → h3, no skips)
- Keyboard navigation: all interactive elements reachable via Tab
- Skip navigation link for keyboard users

### 9.3 Backend Security
**Requirements:**
- Verify `DEBUG=False` in production (already done, but verify on server)
- Verify `SECRET_KEY` is unique and not the default
- HTTPS redirect enabled (`SECURE_SSL_REDIRECT=True`)
- HSTS header set (`SECURE_HSTS_SECONDS=31536000`)
- Content-Type sniffing prevention (`SECURE_CONTENT_TYPE_NOSNIFF=True`)
- XSS protection headers
- Rate limiting on auth endpoints (login, register, password reset)
- Rate limiting on AI endpoints (already in Phase 3)
- Input sanitization on all user-submitted content (prevent XSS in card content)

### 9.4 Error Handling & Monitoring
**Requirements:**
- Frontend: global error boundary with user-friendly error page
- Frontend: API error interceptor that shows toast notifications
- Backend: structured logging (JSON format) for production
- 404 page: branded, with navigation back to home
- 500 page: friendly message, no stack trace exposed
- Health check endpoint: `GET /api/v1/health/` returns 200 with DB + Redis status

---

## Phase 10: Deployment Automation & Final QA
**Objective:** One-command deploy. Zero-downtime. Verified.

### 10.1 GitHub Actions CI/CD
**What:** Auto-deploy to production when code is pushed to `main`.
**Requirements:**
- On push to `main`: SSH into server, pull code, install deps, run migrations, build frontend, restart services
- Run tests before deploy (fail = no deploy)
- Notify on success/failure (can be a simple webhook or email)
- Keep last 3 releases for rollback capability

### 10.2 Production Verification Script
**What:** Script that verifies production is healthy after deploy.
**Checks:**
- Homepage returns 200
- API health endpoint returns 200
- Courses API returns 200 with data
- Login endpoint accepts POST
- Static files served correctly (CSS/JS load)
- SSL certificate valid
- `DEBUG` is False (check response headers for no debug toolbar)

### 10.3 Final QA Checklist
**Manually verify:**
- [ ] Register new account → receive welcome email
- [ ] Login → dashboard loads
- [ ] Browse courses → cards display correctly
- [ ] Enroll in course → course player works
- [ ] Complete cards → progress updates, XP awarded
- [ ] AI Coach (Masar) → responds in Arabic
- [ ] Onboarding quiz → generates recommendation
- [ ] Certificate → generates on course completion
- [ ] Admin panel → all sections accessible
- [ ] Arabic mode → entire UI is RTL and Arabic
- [ ] Mobile → responsive, usable
- [ ] Performance → pages load in < 3s on 3G

---

## Execution Notes

- **Send one phase at a time** to Claude for implementation
- **Test after each phase** before moving to the next
- **Phase 0** can be done immediately (quick wins)
- **Phases 1-2** are high-impact, user-facing — do these early
- **Phase 3** is infrastructure — must be done before Phases 4, 5, 6
- **Phases 4, 5, 6** can be done in any order after Phase 3
- **Phase 7** can be done in parallel with Phases 4-6
- **Phases 8-9** are polish — do after features are complete
- **Phase 10** is final — do last

Total estimated effort: 8-12 sessions of focused implementation work.
