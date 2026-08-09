# Remaining Tasks for Premium EdTech Transformation

**Status:** Items 1-2 Complete ✅ | 15 Items Remaining

---

## 🔴 PHASE 13.3 - CRITICAL (Remaining: 3 items)

### ✅ Item 1: Navigation Architecture - DONE
### ✅ Item 2: First Login Welcome Overlay - DONE

### 🔧 Item 3: Masar AI Coach - Branding & System Prompt (3h)

**Goal:** Transform Masar from generic chatbot to premium learning companion

**Tasks:**
1. **Design Masar Icon (SVG)**
   - Create `frontend/src/components/MasarIcon.tsx`
   - Icon theme: learning journey, path, compass, growth
   - Clean, professional, NOT emoji
   - Use primary brand color (#0d9488 teal)

2. **Update System Prompt** (`backend/services/ai_service.py`)
   - File: `coach_respond()` method
   - Rewrite system prompt with:
     * Identity: "Masar (مسار), AI Learning Coach for E-USAM"
     * ONLY recommend E-USAM courses (NEVER external platforms)
     * Ask intelligent follow-up questions about goals, skill level, interests, time, learning style
     * If user knows what they want → recommend Learning Path immediately
     * If unsure → guide through conversation
     * Prefer complete Learning Paths over single courses
     * Supportive without being naïve
     * Respond in user's language (AR/EN auto-detect)
     * Premium, professional tone

3. **Inject Course Catalog Context**
   - File: `backend/api/ai_coach/views.py`
   - Before calling `coach_respond()`, fetch courses via `ai_context.get_recommendation_context(user_id)`
   - Add Redis cache (5 min TTL) for course data
   - Include user's enrollments and progress in context

4. **Visual Integration**
   - Update `frontend/src/components/Navbar.tsx` to show `<MasarIcon />` beside "Masar" label
   - Update `frontend/src/pages/AICoach.tsx` to show icon in page header

5. **Translations**
   - Add to `frontend/src/i18n/en.json` and `ar.json`:
   ```json
   "masar": {
     "tagline": "Your AI Learning Companion",
     "tagline_ar": "رفيقك في التعلم بالذكاء الاصطناعي"
   }
   ```

---

### 🔧 Item 4: Course Content Quality Review (4h)

**Goal:** Ensure all courses meet premium standards

**Tasks:**
1. **Audit Existing Courses**
   - Query all courses in database
   - Check each for:
     * Both title AND title_ar present
     * Both description AND description_ar present
     * Thumbnail image exists
     * Cards exist (minimum 5 cards per course)
     * All cards have title AND title_ar
     * All cards have content AND content_ar
     * Card type distribution reasonable (Knowledge 40-50%, Quiz 25-30%, Action 15-20%)
   
2. **Create Quality Report**
   - Generate CSV/JSON report listing courses with missing content
   - Flag incomplete translations
   - Flag missing thumbnails
   - Flag courses with < 5 cards

3. **Admin Indicator**
   - Add `quality_score` field to Course model (0-100)
   - Add `is_quality_reviewed` boolean field
   - Display quality score in admin list view
   - Add "Mark as Reviewed" admin action

4. **Fix Top Priority Issues**
   - Manually fix courses with missing Arabic translations (use AI to translate if needed)
   - Add placeholder thumbnails where missing

---

### 🔧 Item 5: Profile Page (4h)

**Goal:** Dedicated profile page separate from dashboard

**Tasks:**
1. **Create Profile Page**
   - File: `frontend/src/pages/Profile.tsx`
   - Sections:
     * Avatar display (placeholder or URL)
     * Personal info (first_name, last_name, email - read-only)
     * Security (Change Password button)
     * Connected Accounts (show if Google OAuth connected)
     * Achievements (badges, total XP, level)
     * Certificates (list of earned certificates with download links)
     * Preferences (language, theme, email_notifications toggles)

2. **Add Route**
   - Update `frontend/src/App.tsx` to include `/profile` route

3. **Backend API**
   - Endpoint already exists: `/api/auth/user/` (GET for read, PATCH for update)
   - Ensure profile preferences can be updated via PATCH

4. **Navigation**
   - Add "Profile" link to authenticated navbar dropdown/menu
   - Translation keys already added

---

## 🟠 PHASE 13.4 - HIGH PRIORITY (4 items)

### 🔧 Item 6: Welcome Assistant Widget (6h)

**Goal:** Bottom-right friendly assistant with admin-controlled messages

**Tasks:**
1. **Backend - Marketing App**
   - Create `backend/api/marketing/` Django app
   - Model: `WelcomeMessage`
     * message (TextField)
     * message_ar (TextField)
     * category (CharField: welcome, funny, motivational, achievement, reminder, recommendation, daily, weekend, comeback, inactive)
     * audience_filter (CharField: all, logged_in, landing_only, new_users)
     * is_enabled (BooleanField)
     * display_frequency (IntegerField: hours between shows)
     * created_at, updated_at
   - API endpoint: `/api/marketing/welcome-message/` (GET returns active message based on user context)

2. **Create 30 Default Messages**
   - Add Django management command to seed messages
   - Examples (10 per language):
     * "Welcome! Ready to learn something amazing today?"
     * "Hey! We missed you."
     * "One lesson today is better than none."
     * "You're getting closer to your goal."
     * "Need help? Masar is here."

3. **Frontend Widget**
   - Component: `frontend/src/components/WelcomeAssistant.tsx`
   - Fixed position: bottom-right (20px from edges)
   - Small avatar/icon with speech bubble
   - Dismissible (X button)
   - LocalStorage to track dismissed messages (don't show same message repeatedly)
   - Fade in animation

4. **Admin Panel**
   - Register in `backend/api/marketing/admin.py` with Unfold
   - List view with filters (category, enabled)
   - Bulk enable/disable action

5. **Integration**
   - Add `<WelcomeAssistant />` to `App.tsx` (renders conditionally based on route)

---

### 🔧 Item 7: Dashboard Enhancements (4h)

**Goal:** Make Dashboard motivating and alive

**Tasks:**
1. **Daily Streak Widget**
   - Backend: Create `DailyStreak` model (user, current_streak, last_activity_date)
   - Backend: Create `/api/gamification/streak/` endpoint (GET returns streak data)
   - Frontend: Add `<StreakWidget />` to My Learning page showing 🔥 streak count

2. **Masar Suggestions Section**
   - Backend: Create `/api/ai-coach/suggestions/` endpoint (returns 3 recommended courses based on user's progress)
   - Frontend: Add `<MasarSuggestions />` section to My Learning
   - Show 3 course cards with "Why this?" reason from AI

3. **Quick Actions Panel**
   - Frontend: Add `<QuickActions />` to My Learning
   - Buttons:
     * "Retake Onboarding Quiz"
     * "Browse Courses"
     * "Ask Masar"
     * "View Career Paths"

4. **Update My Learning Page**
   - File: `frontend/src/pages/MyLearning.tsx`
   - Integrate all three new sections
   - Improve layout and spacing

---

### 🔧 Item 8: Admin Marketing Panel (8h)

**Goal:** Admin control over brand and content

**Tasks:**
1. **Brand Assets Management**
   - Model: `BrandAsset` (name, asset_type, file, is_active)
   - Types: logo, favicon, og_image, apple_touch_icon
   - Admin upload interface
   - API endpoint to serve active assets

2. **Landing Page Content Editor**
   - Model: `LandingPageContent` (section, content_en, content_ar, is_active)
   - Sections: hero_title, hero_subtitle, stats, features
   - Admin CRUD
   - API endpoint: `/api/marketing/landing-content/`
   - Frontend: Landing page fetches dynamic content

3. **Testimonials CRUD**
   - Model: `Testimonial` (name, name_ar, role, role_ar, quote, quote_ar, avatar_url, is_featured, order)
   - Admin CRUD with ordering
   - API endpoint: `/api/marketing/testimonials/`
   - Frontend: Landing page fetches and displays

4. **Masar Configuration** (Optional - if time permits)
   - Admin UI to edit Masar system prompt
   - Store in database, fallback to code if not set

---

### 🔧 Item 9: Certificate Template Management (4h)

**Goal:** Visual template editor and certificate gallery

**Tasks:**
1. **Admin Enhancements**
   - File: `backend/api/courses/admin.py` → `CertificateTemplateAdmin`
   - Add preview functionality (HTML/CSS rendering)
   - Add "Set as Default" action
   - Improve field organization

2. **Frontend Certificate Gallery**
   - Page: `frontend/src/pages/Certificates.tsx`
   - List all user's earned certificates
   - Show certificate thumbnail/preview
   - Download PDF button per certificate
   - Share URL button
   - Filter by course

3. **Add Route**
   - Update `App.tsx` to include `/certificates` route
   - Add to authenticated navbar

4. **Public Certificate Verification**
   - Page: `frontend/src/pages/CertificateVerify.tsx`
   - Route: `/certificates/verify/:certificate_id`
   - Public page (no auth required)
   - Shows certificate details and validity status
   - Backend endpoint already exists: `/api/courses/certificates/verify/{id}/`

---

## 🟡 PHASE 14 - MEDIUM PRIORITY (4 items)

### 🔧 Item 10: Favicon & Brand Assets (2h)

**Goal:** Professional favicon and OG images

**Tasks:**
1. **Locate USAM Logo**
   - Find uploaded logo in project files
   - If not found, use text-based logo as fallback

2. **Generate Icon Sizes**
   - Use online tool or `sharp` package
   - Generate: 16x16, 32x32, 180x180 (Apple), 192x192 (Android), 512x512 (PWA)
   - Create OG image (1200x630) with logo + "E-USAM Learning Platform"

3. **Update Files**
   - Place all icons in `frontend/public/`
   - Update `frontend/index.html` meta tags
   - Update `frontend/public/manifest.json`

4. **Update Navbar Logo**
   - Replace text "E-USAM" with actual logo image in `Navbar.tsx`
   - Add SVG or PNG logo component

---

### 🔧 Item 11: Course Generation Standardization (8h)

**Goal:** AI generates consistent, high-quality courses

**Tasks:**
1. **Create Course Content Standards Document**
   - File: `COURSE_CONTENT_STANDARDS.md`
   - Define:
     * Card type distribution (Knowledge 40-50%, Quiz 25-30%, Action 15-20%, Discussion 5-10%, Power 5%)
     * Minimum cards per course: 10
     * Each course must have: objectives, prerequisites, completion criteria
     * All content must be bilingual
     * Action cards must have clear deliverables
     * Quiz cards must have explanations

2. **Refactor AI Generation**
   - File: `backend/services/ai_service.py` → `generate_course_content()`
   - Use Bedrock Converse with JSON schema (structured output)
   - Generate all 5 card types in correct proportions
   - Generate bilingual content in single pass
   - Auto-calculate duration based on card count

3. **Quality Assurance Pipeline**
   - All AI-generated courses start as "Draft" status
   - Add `quality_score` calculator (checks completeness, balance, translations)
   - Admin must approve before "Published"

4. **Admin Workflow**
   - Add "Generate with AI" action in CourseRequest admin
   - Show generation progress (polling or WebSocket)
   - Display quality score in review interface

---

### 🔧 Item 12: SEO Backend (4h)

**Goal:** Sitemaps, structured data, RSS

**Tasks:**
1. **Django Sitemap**
   - File: `backend/sitemaps.py`
   - Create: `CourseSitemap`, `CategorySitemap`, `StaticSitemap`
   - Register in `urls.py`: `/sitemap.xml`

2. **Structured Data (JSON-LD)**
   - Add to Course API responses: `@type: Course`, name, description, provider
   - Frontend: Add `<JsonLd />` component that injects structured data
   - Use in CourseDetail page

3. **RSS Feed**
   - Create `/api/courses/feed/` endpoint
   - Returns RSS XML of recent courses
   - Limit to 20 most recent

4. **Meta Tags Optimization**
   - Ensure all pages have unique title and description
   - Course pages: dynamic OG image generation (if possible) or fallback

---

### 🔧 Item 13: Gamification Enhancements (6h)

**Goal:** Daily streaks, animations, milestones

**Tasks:**
1. **Daily Streak Tracking**
   - Model: `DailyStreak` (user, current_count, longest_count, last_date)
   - Create task to increment streak on daily activity
   - Endpoint: `/api/gamification/streak/` (GET returns streak data)

2. **Weekly Goals**
   - Model: `WeeklyGoal` (user, week_start, goal_cards, completed_cards)
   - Allow user to set weekly card completion goal
   - Track progress automatically

3. **Completion Animations**
   - Install `react-confetti` package
   - Add to CoursePlayer: when course completes, trigger confetti animation
   - Add celebration modal with stats

4. **Achievement Unlock Popups**
   - Component: `<AchievementPopup />` with toast notification
   - Trigger when badge earned, level up, milestone reached
   - Show badge icon + name + XP earned

5. **XP to Level System**
   - Already exists in UserProfile model (`level_name` property)
   - Display level progress bar in Profile and Dashboard
   - Show "X XP to next level"

---

## 🟢 PHASE 15 - LOW PRIORITY (3 items)

### 🔧 Item 14: Analytics Dashboard (8h)

**Goal:** Admin insights into platform usage

**Tasks:**
1. **Analytics Models**
   - Track: daily active users, course enrollments, completions, drop-offs
   - Can use existing data + aggregation queries

2. **Admin Dashboard**
   - Create custom admin view with charts
   - Use Chart.js or Recharts
   - Charts:
     * User growth (line chart)
     * Course enrollments (bar chart)
     * Popular courses (table)
     * Completion rate (gauge)

3. **API Endpoints**
   - `/api/analytics/overview/` (summary stats)
   - `/api/analytics/users/` (user growth over time)
   - `/api/analytics/courses/` (course performance)

---

### 🔧 Item 15: Performance Optimization (4h)

**Goal:** Faster load times, optimized queries

**Tasks:**
1. **Image Optimization**
   - Install Pillow + django-imagekit
   - Auto-generate WebP versions of thumbnails
   - Add srcset for responsive images

2. **Database Query Optimization**
   - Add `select_related` and `prefetch_related` to Course queries
   - Index frequently queried fields (slug, category, status)

3. **Redis Caching**
   - Cache course catalog (5 min TTL)
   - Cache category tree (10 min TTL)
   - Cache leaderboard (2 min TTL)

4. **Frontend Code Splitting**
   - Already using React.lazy
   - Ensure all large pages are lazy-loaded

---

### 🔧 Item 16: Mobile Final Polish (3h)

**Goal:** Perfect mobile experience

**Tasks:**
1. **Test All Pages on Mobile**
   - Use Chrome DevTools device emulation
   - Test: iPhone SE, iPhone 14, Galaxy S21
   - Check: Navigation, forms, course player, dashboard

2. **Fix Mobile Issues**
   - Ensure all text is readable (min 14px)
   - Ensure all buttons are tap-friendly (min 44x44px)
   - Fix any horizontal scroll issues
   - Test RTL on mobile

3. **PWA Enhancements** (Optional)
   - Add offline fallback page
   - Add "Add to Home Screen" prompt
   - Test manifest.json works

4. **Touch Gestures**
   - Course player: swipe between cards (if not implemented)
   - Ensure all hover states have mobile alternatives

---

## Priority Order Summary

**Do in this order for maximum impact:**

1. ✅ Navigation (DONE)
2. ✅ Welcome Overlay (DONE)
3. 🔧 Masar Branding (Item 3) ← **START HERE**
4. 🔧 Course Quality Review (Item 4)
5. 🔧 Profile Page (Item 5)
6. 🔧 Welcome Assistant (Item 6)
7. 🔧 Dashboard Enhancements (Item 7)
8. 🔧 Certificate Gallery (Item 9)
9. 🔧 Favicon & Assets (Item 10)
10. 🔧 Admin Marketing Panel (Item 8)
11. 🔧 Course Generation (Item 11)
12. 🔧 Gamification (Item 13)
13. 🔧 SEO Backend (Item 12)
14. 🔧 Analytics (Item 14)
15. 🔧 Performance (Item 15)
16. 🔧 Mobile Polish (Item 16)

---

## Notes for Cline

- **Backend work:** Python/Django - make migrations after model changes
- **Frontend work:** React/TypeScript - use existing patterns
- **Translations:** Always add to both `en.json` and `ar.json`
- **API calls:** Use `client` from `@/api/client`
- **Styling:** Use Tailwind CSS + shadcn/ui components
- **Animations:** Use framer-motion (already installed)
- **Icons:** Use Heroicons (inline SVG)
- **Git:** Commit after each item with descriptive message

**Estimated Total Time:** ~60 hours remaining

**Target:** World-class premium EdTech platform comparable to Stripe, Linear, Coursera quality
