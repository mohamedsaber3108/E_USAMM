# Prompt edu

# **USAM E-Learning Platform - Development Instructions & Prompts**

## **📋 Overview**

This document contains **professional prompts and instructions** for building the USAM e-learning platform across multiple phases. Use these prompts with AI coding assistants (Claude, ChatGPT, etc.) or as specifications for development teams.

---

## **🎯 PHASE 1: Backend - Course Management System**

### **1.1 Database Models Creation**

**PROMPT:**

```jsx
Create Django models for an e-learning platform with gamified card-based courses. 

Requirements:
- Course model with: title, slug, description, category, difficulty (beginner/intermediate/advanced), pricing (free/one_time/subscription), thumbnail, duration, learning outcomes (JSON), instructor FK, status (draft/published/archived), statistics (enrollment_count, average_rating)
- Card model with: course FK, card_id, card_type (knowledge/quiz/action/discussion/power), title, content, details (JSON for type-specific data), points, order, is_preview flag
- CourseCategory model with: name, slug, parent (self-referential), icon, order
- CourseEnrollment model with: user FK, course FK, status, progress_percentage, cards_revealed, points_earned, enrollment/completion dates
- CardProgress model with: enrollment FK, card FK, is_revealed, revealed_at, is_completed, user_answer (JSON), is_correct
- CourseReview model with: user FK, course FK, rating (1-5), review_text, is_approved
- CourseMedia model for future video/document expansion with: course FK, card FK (optional), media_type, video_provider, video_url, file, order

All models should inherit from TimeStampedModel (created_at, updated_at).
Add proper Meta classes with ordering, indexes, and unique_together constraints.
Include __str__ methods and helper methods like calculate_totals(), update_progress().
Add Django signals to auto-update course totals when cards change.

Use these color mappings for card types:
- knowledge: red (#EF4444)
- quiz: blue (#3B82F6)
- action: green (#10B981)
- discussion: yellow (#F59E0B)
- power: black (#1F2937)
```

### **1.2 Admin Panel Configuration**

**PROMPT:**

```jsx
Configure Django Unfold admin interface for course management.

Tasks:
1. Create admin classes for all course models with:
   - CourseAdmin: list_display with thumbnail preview, category, difficulty, status, price, enrollments, ratings. Include inline editors for Card and CourseMedia. Add fieldsets for organizing fields. Create actions for bulk publish/unpublish/feature courses.
   
2. CardAdmin: list_display with color-coded card_type badges (use HTML format_html), course, title, points, order. Add filters for card_type, is_active, is_preview.

3. CourseEnrollmentAdmin: show progress with HTML progress bar visualization, display user, course, status, points_earned, dates.

4. CourseCategoryAdmin: hierarchical display showing parent relationships, course count per category.

5. CourseReviewAdmin: display rating as star emojis, add approve/unapprove bulk actions.

6. Update UNFOLD sidebar navigation in settings to add "Course Management" section with links to all admin pages using reverse_lazy URLs and proper permissions.

Use format_html for visual enhancements (colored badges, progress bars, star ratings).
Add search_fields, list_filter, readonly_fields where appropriate.
Use TabularInline for cards and media within course admin.
```

### **1.3 API Endpoints Development**

**PROMPT:**

```jsx
Create Django REST Framework API endpoints for the course platform.

PUBLIC ENDPOINTS (no authentication):
- GET /api/v1/courses/ - List published courses with filters (category, difficulty, pricing_type, is_featured, search), pagination, ordering
- GET /api/v1/courses/{id}/ or /{slug}/ - Course detail with full metadata, card breakdown by type, instructor info, reviews summary. Include is_enrolled and user_progress if authenticated.
- GET /api/v1/courses/{id}/preview/ - Return cards where is_preview=True
- GET /api/v1/courses/categories/ - List categories with course counts and subcategories

AUTHENTICATED ENDPOINTS:
- GET /api/v1/courses/{id}/content/ - Full course with all cards (requires enrollment), include user's reveal/completion status per card
- POST /api/v1/courses/{id}/enroll/ - Enroll current user in course (free courses only in Phase 1), return 409 if already enrolled
- POST /api/v1/cards/{id}/reveal/ - Mark card as revealed, update enrollment progress, return updated progress stats
- POST /api/v1/cards/{id}/complete/ - Submit quiz answer or action response, validate, return feedback and points awarded
- GET /api/v1/enrollments/my-courses/ - List user's enrollments with progress, last_accessed, next suggested card
- GET /api/v1/my-progress/ - Overall progress dashboard with statistics across all enrollments
- POST /api/v1/reviews/ - Submit course review (requires enrollment)
- GET /api/v1/courses/{id}/reviews/ - List approved reviews with rating distribution

Create serializers:
- CourseListSerializer (lightweight)
- CourseDetailSerializer (full metadata, nested categories)
- CourseContentSerializer (complete with cards array)
- CardSerializer, EnrollmentSerializer, ReviewSerializer

Use custom permissions:
- IsEnrolledOrAdmin for content access
- IsAuthenticatedOrReadOnly for course listing
- IsOwnerOrReadOnly for reviews

Add proper error handling with meaningful messages.
Use Django REST Framework pagination (CustomPagination from existing codebase).
```

### **1.4 Sample Data Loading**

**PROMPT:**

```jsx
Create a Django management command to load sample course data based on the provided template.

Create: python manage.py load_sample_courses

This should create:
1. Course: "Find Your Why — Skills, Niche & Value Proposition"
   - Category: Freelancing Career Path > Niche
   - Difficulty: Intermediate
   - Duration: 5 hours
   - Age group: 18-30
   - Learning outcomes: ["Identify and categorize your transferable skills", "Define a profitable and sustainable niche", ...]
   - Total: 48 cards (10 knowledge, 15 quiz, 10 action, 8 discussion, 5 power)

2. Create all 48 cards from the template data with proper:
   - card_id (k1, k2, q1, q2, a1, etc.)
   - card_type
   - title and content
   - details JSON with type-specific fields (explanation, example, options, correctAnswer, timeLimit, etc.)
   - points matching template
   - proper ordering

3. Create sample categories, instructor user, and set course as published and featured.

Use bulk_create for efficiency.
Print progress indicators during loading.
Add --clear flag to remove existing sample data before loading.
```

---

## **🎨 PHASE 2: Frontend - Landing Page & Course Discovery**

### **2.1 Project Setup & Configuration**

**PROMPT:**

```jsx
Set up React + TypeScript frontend project with complete configuration.

Requirements:
1. Initialize Vite project with React + TypeScript template
2. Install dependencies:
   - UI: @radix-ui/react-* components, tailwindcss, tailwindcss-animate
   - State: @tanstack/react-query, zustand (for global state)
   - Routing: react-router-dom
   - Animation: framer-motion
   - HTTP: axios
   - Forms: react-hook-form, zod, @hookform/resolvers
   - Icons: lucide-react
   - Utils: clsx, tailwind-merge, date-fns

3. Configure TailwindCSS with custom theme:
   - Colors: deep-teal (#0A3836), accent-teal (#B2C9C6), light-gray (#EDEDED), card colors
   - Typography: Poppins font family with weights 200, 400, 500, 600, 700
   - Font sizes: responsive clamp() for h1, h2, h3, body
   - Animations: fade-in, scale-in, slide-up, float, pulse-glow
   - Extend with custom classes: gradient-primary, gradient-hero, game-card, card-flip effects

4. Create project structure:
   - src/pages/ (all page components)
   - src/components/ (landing/, courses/, cards/, navigation/, ui/)
   - src/api/ (API client functions)
   - src/contexts/ (AuthContext, CoursePlayerContext)
   - src/hooks/ (custom React hooks)
   - src/utils/ (formatters, validators, constants)

5. Set up environment variables in .env:
   - VITE_API_URL
   - VITE_STRIPE_PUBLIC_KEY (for Phase 4)

6. Configure axios defaults with baseURL from env
7. Set up React Query provider in main.tsx
8. Configure React Router with routes structure
```

### **2.2 Landing Page Components**

**PROMPT:**

```jsx
Create landing page for USAM e-learning platform with modern, animated design.

Components to build:

1. HeroSection:
   - Full viewport height with gradient background (deep-teal to accent-teal)
   - Headline with typewriter effect: "Master Skills Through Active Learning"
   - Subheadline about gamified courses
   - Two CTA buttons: "Explore Courses" (scroll to featured section), "Start Free" (open register)
   - Floating illustration on right side (continuous y-axis animation, 3s loop, -10px to +10px)
   - Scroll indicator at bottom (animated bounce)
   - Use framer-motion for entrance animations (staggered: headline 0.6s, subheadline 0.8s, CTAs 1s)

2. AboutSection:
   - Grid layout: image/illustration on left, content on right
   - Title: "Who We Are"
   - Mission statement and credentials
   - Fade-in on scroll animation using Intersection Observer
   - Background: light-gray

3. BenefitsSection:
   - 3-4 benefit cards in grid (1 col mobile, 2 col tablet, 4 col desktop)
   - Each card: icon, title, description
   - Cards slide up on scroll with stagger effect (0.1s delay between)
   - Hover effect: scale(1.05) and shadow elevation

4. FeaturedCoursesSection:
   - Section id="featured-courses" for smooth scroll
   - Fetch from API: /api/v1/courses/?is_featured=true
   - Grid of CourseCard components (1/2/3 columns responsive)
   - Loading state: skeleton cards
   - Empty state: "No featured courses" with browse catalog link
   - Staggered fade-in animation

5. TestimonialsSection:
   - Carousel/slider of testimonial cards
   - Each: avatar, name, rating stars, testimonial text
   - Auto-rotate every 5 seconds
   - Manual navigation arrows

6. CTASection:
   - Full-width with gradient background
   - Compelling headline and CTA button
   - "Start Learning Today" message

Design requirements:
- Responsive breakpoints: 640px, 768px, 1024px, 1280px
- Smooth scroll behavior (CSS scroll-behavior: smooth)
- All animations use framer-motion or CSS transitions
- Colors from design system (deep-teal primary)
- Typography: Poppins font, proper hierarchy
```

### **2.3 Course Catalog & Detail Pages**

**PROMPT:**

```jsx
Create course browsing and detail pages with filtering and interactions.

1. CourseCatalog page:
   - FilterSidebar (left, collapsible on mobile):
     * Categories (hierarchical checkboxes)
     * Difficulty (radio buttons)
     * Pricing type (checkboxes)
     * Price range slider
     * Clear filters button
   
   - Main area:
     * SearchBar at top with debounced search (300ms)
     * Sort dropdown (newest, popular, rating, price)
     * CourseGrid with CourseCard components
     * Pagination or infinite scroll
   
   - Use URL search params for filter state (enables sharing filtered URLs)
   - Loading states with skeleton cards
   - Empty state: "No courses found" with suggestions
   - Filters update URL, back button works properly

2. CourseCard component:
   - Aspect ratio 4/3 thumbnail with gradient overlay
   - Badges: category (top-left), difficulty (top-right)
   - Title (2-line clamp), instructor name
   - Meta: duration, card count, rating stars, enrollment count
   - Price or "FREE" badge
   - Progress bar if user enrolled
   - Hover: scale(1.02), shadow elevation, 300ms transition
   - Click: navigate to course detail
   - Featured courses: special border glow effect

3. CourseDetail page:
   - Header section:
     * Large cover image or thumbnail
     * Breadcrumbs: Home > Category > Course
     * Title, subtitle, instructor info
     * Rating summary and enrollment count
     * Price and enrollment status
   
   - Sticky sidebar (right):
     * Course thumbnail
     * Price
     * EnrollButton (smart: "Enroll Now" if not enrolled, "Continue Learning" if enrolled, disabled if already enrolled)
     * Course meta: duration, cards, difficulty, language
     * "What you'll learn" list (learning outcomes)
   
   - Tabs navigation:
     * Overview: description, prerequisites, instructor bio
     * Curriculum: expandable sections showing card titles (locked icons for non-enrolled), preview cards clickable
     * Reviews: list with rating filter, pagination, submit review form if enrolled
   
   - Preview cards modal: show cards with is_preview=true even if not enrolled
   - If enrolled: show progress stats at top
   - Responsive: sidebar moves to bottom on mobile

Design requirements:
- Skeleton loading for async content
- Error boundaries for failed API calls
- Optimistic UI updates where appropriate
- Accessibility: keyboard navigation, ARIA labels, focus states
```

### **2.4 Authentication Flow**

**PROMPT:**

```jsx
Implement authentication system integrated with existing Django backend.

Components:

1. Navbar:
   - Logo (left), nav links (center), auth buttons (right)
   - Links: Home, Courses, About, Pricing (Phase 4)
   - If authenticated: user avatar dropdown with "My Learning", "Profile", "Logout"
   - Mobile: hamburger menu
   - Sticky with glass morphism effect (backdrop-blur, translucent)
   - Active route highlighting

2. Login page:
   - Form: email, password
   - "Remember me" checkbox
   - "Forgot password?" link
   - Submit to: POST /api/v1/auth/login
   - Handle JWT cookies (ecomm-auth, ecomm-refresh)
   - Redirect param support: /login?redirect=/courses/my-course
   - Error handling with clear messages
   - Link to register page

3. Register page:
   - Form: first_name, last_name, email, password, confirm_password
   - Validation: email format, password strength, passwords match
   - Submit to: POST /api/v1/auth/register/
   - Auto-login after successful registration
   - Terms of service checkbox
   - Link to login page

4. AuthContext:
   - Manage authentication state globally
   - User object, isAuthenticated flag
   - Login, logout, register functions
   - Token refresh logic (use refresh token before expiry)
   - Persist auth state (check cookies on mount)
   - Provide to entire app via Context Provider

5. ProtectedRoute component:
   - Wrapper for routes requiring authentication
   - Redirect to /login?redirect={currentPath} if not authenticated
   - Show loading state while checking auth

6. useAuth hook:
   - Access auth context easily
   - Return: user, isAuthenticated, login, logout, register, isLoading

Integration:
- Use existing backend endpoints (dj-rest-auth with JWT cookies)
- Axios interceptors for token refresh
- Handle 401 responses (logout and redirect)
- Configure axios to send credentials: withCredentials: true
```

---

## **🎮 PHASE 3: Course Player - Card-Based Learning Interface**

### **3.1 Course Player Page**

**PROMPT:**

```jsx
Create immersive course player with UNO-style card game interface.

Layout structure:
- CoursePlayerSidebar (left, 20% width, collapsible):
  * Course thumbnail and title
  * Overall progress bar (circular with percentage)
  * Points earned / total points
  * Card list grouped by type:
    - Each card: small icon, title, status (locked/revealed/completed)
    - Click to jump to card
    - Current card highlighted
  * "Reset Progress" button (with confirmation)

- Main area (80% width):
  * Top bar:
    - Course title
    - Progress indicator (cards revealed / total cards)
    - Points display (animated on changes)
    - Filter buttons (All, Knowledge, Quiz, Action, Discussion, Power)
    - "Reveal All" button (only for admins/testing)
  
  * Card grid:
    - Responsive grid: 1 col mobile, 2 col tablet, 3 col desktop, 4 col large screens
    - GameCard components for each card
    - Cards start face-down (showing USAM logo back)
    - Click to reveal (flip animation) and open detail modal

State management:
- Fetch course content on mount: GET /api/v1/courses/{slug}/content/
- Store in React Query cache
- Track selected card in local state
- Filter cards by type when filter active

Card interaction flow:
1. User clicks unrevealed card
2. Trigger flip animation (3D transform, 500ms)
3. API call: POST /api/v1/cards/{id}/reveal/
4. Update card's is_revealed status
5. Open CardDetail modal automatically
6. Update progress stats in real-time

Error handling:
- Network errors: show retry button
- Unauthorized: redirect to enrollment page
- Not enrolled: show "Enroll to access" message

Performance:
- Lazy load card details on reveal
- Virtualize card list in sidebar if >100 cards
- Debounce filter changes
```

### **3.2 GameCard Component with 3D Flip**

**PROMPT:**

```jsx
Create UNO-style game card component with 3D flip animation.

Design specifications:
- Dimensions: aspect-ratio 2.5/3.5 (portrait playing card)
- Card structure: outer container, inner rotatable container, two faces (front/back)

Card back (unrevealed state):
- Gradient background: deep-teal to darker teal (vertical)
- USAM logo or pattern in center (large, semi-transparent white)
- Lock icon overlay if not revealed
- Border: 2px solid white/transparent pattern

Card front (revealed state):
- Background gradient by card_type:
  * knowledge: red-500 to red-600
  * quiz: blue-500 to blue-600
  * action: emerald-500 to emerald-600
  * discussion: amber-400 to amber-500
  * power: gray-800 to gray-900

- Layout (padding: 1.5rem):
  * Header: card_type label (uppercase, small) | points (large, bold)
  * Title: centered, 2-3 line clamp, font-semibold
  * Footer: "Click to expand" text | completion checkmark if completed

- Text color: white for all except discussion (gray-900)

3D Flip animation:
- Transform-style: preserve-3d
- Backface-visibility: hidden
- Rotation: rotateY(0deg) → rotateY(180deg)
- Duration: 500ms
- Timing: ease-in-out
- Front face starts rotated 180deg, back face at 0deg
- On flip: add class to trigger rotation

Hover effects (revealed cards):
- Scale: 1.05
- Shadow: elevated (0 20px 40px rgba(0,0,0,0.15))
- Cursor: pointer
- Transition: all 300ms cubic-bezier

States:
- default (unrevealed): back face showing
- flipped (revealed): front face showing
- completed: show checkmark badge
- active (selected): add glow effect or border

Responsive:
- Maintain aspect ratio on all screen sizes
- Touch-friendly sizing on mobile (min height)
```

### **3.3 Card Detail Modal**

**PROMPT:**

```jsx
Create modal for expanded card view with interactive content.

Modal structure:
- Overlay: fixed inset-0, bg-black/70, backdrop-blur
- Content card: max-w-3xl, max-h-90vh, centered, rounded-2xl, shadow-2xl
- Close button: top-right, X icon
- Scrollable content area

Header:
- Card type badge (color-coded)
- Title (large, bold)
- Points display

Content area (varies by card type):

KNOWLEDGE cards:
- Main content (text)
- Expandable sections:
  * Explanation (detailed)
  * Example (real-world scenario)
  * Why It Matters (importance)
- "Got it" button at bottom

QUIZ cards:
- Question (main content)
- Multiple choice options (radio buttons or cards)
- Submit button (disabled until option selected)
- After submission:
  * Show correct/incorrect feedback
  * Display explanation
  * Show points earned (animated)
  * Disable further changes
  * "Next Card" button

ACTION cards:
- Challenge description (main content)
- Timer display if timeLimit exists
- Text area or form for user response
- expectedOutput hint
- instructorTip (collapsible)
- Submit button
- After submission:
  * Confirmation message
  * Points awarded
  * Can view response later

DISCUSSION cards:
- Discussion prompt (main content)
- discussionGoal explanation
- followUp questions
- Text area for reflection (optional, saved locally)
- "Mark as Complete" button

POWER cards:
- Special card description
- usageRule explanation
- learningEffect details
- Activation button (if applicable)
- Some power cards are instant (like Skip), others require action

API interactions:
- Quiz/Action cards: POST /api/v1/cards/{id}/complete/ with user_answer
- Handle validation errors
- Update enrollment progress on success
- Animate points counter

Animations:
- Modal entrance: scale-in + fade-in (300ms)
- Modal exit: scale-out + fade-out
- Points awarded: count-up animation with confetti (use react-confetti for course completion)

Keyboard support:
- Escape to close
- Tab navigation through interactive elements
```

### **3.4 Progress Tracking & Dashboard**

**PROMPT:**

```jsx
Create comprehensive progress tracking and student dashboard.

1. ProgressIndicator component (used in player top bar):
   - Circular progress ring (SVG)
   - Percentage in center
   - Color-coded:
     * 0-30%: red
     * 31-70%: blue
     * 71-99%: orange
     * 100%: green with checkmark
   - Smooth animation on updates
   - Tooltip: "X of Y cards revealed"

2. PointsDisplay component:
   - Current points / Total possible
   - Animated counter (count-up on changes)
   - Trophy icon
   - Level indicator (optional gamification)

3. MyLearning page (/my-learning):
   - Fetch: GET /api/v1/enrollments/my-courses/
   
   - Hero section:
     * "Welcome back, {firstName}!"
     * Overall statistics cards:
       - Total enrollments
       - Active courses
       - Completed courses
       - Total points earned
     * Quick action buttons: "Browse Courses", "Continue Learning"
   
   - Course list:
     * Each enrollment as a card:
       - Thumbnail
       - Title and category
       - Progress bar with percentage
       - Points earned
       - Last accessed date
       - "Continue" button → jump to player
       - Context menu: unenroll, review, certificate (if complete)
     * Sorting: recent, progress, alphabetical
     * Filtering: active, completed
   
   - Empty state:
     * "You haven't enrolled in any courses yet"
     * Browse courses CTA

4. Course completion celebration:
   - When progress reaches 100%:
     * Full-screen confetti animation
     * Congratulations modal
     * Display total points earned
     * "Download Certificate" button (future)
     * Social share buttons
     * "Review Course" CTA
     * "Browse More Courses" link

5. Progress persistence:
   - All progress saved to backend automatically
   - No "save" button needed
   - Show saving indicator (subtle) during API calls
   - Handle offline mode gracefully (queue actions)

Real-time updates:
- Use React Query to automatically refetch on window focus
- Optimistic updates for instant feedback
- Invalidate queries after mutations
```

---

## **💳 PHASE 4: Payments & Subscriptions**

### **4.1 Payment Models & Backend Setup**

**PROMPT:**

```jsx
Create comprehensive payment and subscription system with Stripe integration.

Django models:

1. SubscriptionPlan:
   - name, slug, description
   - price, billing_period (monthly/yearly/lifetime)
   - course_access (JSON: {"type": "all"} or {"type": "categories", "ids": [1,2,3]})
   - features (JSON array of feature strings)
   - stripe_price_id (for recurring payments)
   - is_active, is_featured, order

2. CourseBundle:
   - name, slug, description
   - courses (ManyToMany)
   - original_price (sum of individual prices)
   - bundle_price (discounted)
   - discount_percentage
   - thumbnail
   - stripe_price_id
   - is_active, is_featured

3. Purchase:
   - user FK
   - content_type (course/bundle/subscription)
   - course FK (nullable)
   - bundle FK (nullable)
   - subscription_plan FK (nullable)
   - amount, currency, payment_method
   - stripe_session_id, stripe_payment_intent_id
   - status (pending/completed/failed/refunded)
   - receipt_url, refund_reason
   - Method: grant_access() - create enrollments after successful payment

4. UserSubscription:
   - user FK, plan FK, purchase FK
   - start_date, end_date
   - status (active/past_due/canceled/expired)
   - stripe_subscription_id
   - auto_renew, canceled_at
   - Method: is_valid() - check if currently active
   - Method: grant_course_access() - enroll in courses based on plan

Admin configuration:
- SubscriptionPlanAdmin: show pricing, features, subscriber count
- CourseBundleAdmin: show courses in bundle, savings calculation
- PurchaseAdmin: show content purchased, amount, status, receipt link
- UserSubscriptionAdmin: show plan, status, renewal date, cancel action

Stripe setup:
- Install: pip install stripe
- Configure in settings: STRIPE_PUBLIC_KEY, STRIPE_SECRET_KEY, STRIPE_WEBHOOK_SECRET
- Create Stripe products and prices in Stripe Dashboard
- Store stripe_price_id in models
```

### **4.2 Payment API Endpoints**

**PROMPT:**

```jsx
Create payment processing endpoints with Stripe Checkout integration.

Endpoints:

1. POST /api/v1/payments/create-checkout-session/
   - Permission: IsAuthenticated
   - Request body: {"item_type": "course|bundle|subscription", "item_id": 123}
   - Logic:
     * Fetch item (course/bundle/plan) and validate
     * Create Stripe Checkout Session:
       - For one-time (course/bundle): mode='payment', line_items with price_data
       - For subscription: mode='subscription', line_items with stripe_price_id
     * success_url: {FRONTEND_URL}/payment/success?session_id={CHECKOUT_SESSION_ID}
     * cancel_url: {FRONTEND_URL}/payment/canceled
     * metadata: user_id, item_type, item_id
   - Create pending Purchase record
   - Return: {session_id, checkout_url}

2. POST /api/v1/payments/webhook/ (csrf_exempt)
   - Validate Stripe signature with STRIPE_WEBHOOK_SECRET
   - Handle events:
     * checkout.session.completed:
       - Find Purchase by stripe_session_id
       - Update status to 'completed'
       - Call purchase.grant_access() to create enrollments
       - Send confirmation email
     * invoice.payment_succeeded:
       - Handle subscription renewals
       - Update UserSubscription.end_date
     * customer.subscription.deleted:
       - Mark UserSubscription as canceled
       - Update status and canceled_at timestamp
   - Return 200 OK

3. GET /api/v1/payments/purchase-history/
   - Permission: IsAuthenticated
   - Return user's completed purchases with:
     * Purchase details
     * Item name and type
     * Amount and date
     * Receipt URL
   - Order by most recent

4. GET /api/v1/subscriptions/my-subscription/
   - Return current active subscription if exists
   - Include plan details, end_date, auto_renew status
   - Return null if no active subscription

5. POST /api/v1/subscriptions/cancel/
   - Cancel user's active subscription in Stripe
   - Update UserSubscription (status='canceled', auto_renew=false)
   - Keep access until end_date

Configuration:
- Set up Stripe CLI for webhook testing: stripe listen --forward-to localhost:8000/api/v1/payments/webhook/
- Add webhook endpoint in Stripe Dashboard for production
- Test with Stripe test cards: 4242 4242 4242 4242
```

### **4.3 Frontend Checkout & Pricing Pages**

**PROMPT:**

```jsx
Create seamless checkout experience with Stripe integration.

1. Pricing page (/pricing):
   - Hero section with headline: "Choose Your Learning Path"
   - Billing toggle: Monthly / Annual (show savings percentage on annual)
   
   - Subscription plans (3-tier cards):
     * Free tier: "Explore" - limited course access
     * Mid tier: "Pro" - all courses, marked as "Most Popular"
     * High tier: "Enterprise" - custom features
     
     Each card:
     - Plan name and description
     - Price (strike-through original price for annual)
     - Billing period
     - Feature list with checkmarks
     - CTA button: "Get Started" or "Current Plan"
     - Hover effect: scale and shadow
   
   - Course bundles section:
     * Grid of featured bundles
     * Each: thumbnail, title, course count, savings badge, price comparison
     * "Buy Bundle" CTA
   
   - FAQ accordion below
   - Comparison table (optional)

2. Checkout page (/checkout/:itemType/:itemId):
   - Fetch item details (course/bundle/plan)
   
   - Layout (2 columns desktop, stacked mobile):
     * Left: Order summary
       - Item thumbnail and title
       - Price breakdown
       - Discount if applicable
       - Total
     
     * Right: Payment CTA card (sticky)
       - "Proceed to Payment" button
       - Security badges: SSL, Stripe logo
       - Money-back guarantee text
       - "Cancel anytime" for subscriptions
   
   - On "Proceed to Payment":
     * Call API: POST /api/v1/payments/create-checkout-session/
     * Redirect to Stripe hosted checkout: window.location.href = checkout_url
     * Show loading state during API call

3. Payment success page (/payment/success):
   - Parse session_id from URL
   - Fetch purchase details from backend
   - Show success message with confetti
   - Display:
     * Purchase confirmation
     * Item purchased
     * Amount paid
     * Receipt link
     * "Start Learning" CTA → navigate to course/courses
   
   - Send analytics event

4. Payment canceled page (/payment/canceled):
   - Friendly message: "Payment Canceled"
   - Reassurance: "No charges made"
   - CTAs: "Try Again" (back to checkout), "Browse Courses"

5. Purchase history page (/account/purchases):
   - Table of past purchases
   - Columns: Date, Item, Amount, Status, Receipt
   - Filter by status
   - Download receipt button

Components:
- PricingCard with responsive design
- PricingToggle (monthly/annual switch)
- TrustBadges component (reusable)
- PaymentSuccessConfetti animation

Stripe Elements integration:
- Install: npm install @stripe/stripe-js @stripe/react-stripe-js
- Not needed for Checkout flow (hosted by Stripe)
- For future custom payment forms (Phase 5+)

User experience:
- Clear pricing with no hidden fees
- Transparent refund policy
- Easy subscription management
- Mobile-optimized checkout
```

### **4.4 Subscription Management**

**PROMPT:**

```jsx
Create user subscription management interface.

1. Account settings page (/account/subscription):
   - If subscribed:
     * Current plan card:
       - Plan name and features
       - Price and billing period
       - Next billing date
       - Auto-renew status
       - "Manage Subscription" dropdown:
         * Change plan (upgrade/downgrade)
         * Update payment method (link to Stripe portal)
         * Cancel subscription
     
     * Usage statistics:
       - Courses accessed this month
       - Total courses available
       - Download/resource usage
     
     * Billing history table
   
   - If not subscribed:
     * "Upgrade to Pro" promotional card
     * Benefits list
     * CTA to pricing page

2. Cancel subscription modal:
   - Confirmation dialog
   - "Are you sure?" message
   - Explain what happens:
     * Access continues until end date
     * No further charges
     * Can resubscribe anytime
   - Reasons checkboxes (optional feedback)
   - "Keep Subscription" / "Cancel Subscription" buttons
   - On confirm:
     * API call: POST /api/v1/subscriptions/cancel/
     * Show success message
     * Update UI to reflect canceled status

3. Plan change flow:
   - Show available plans
   - Highlight differences from current plan
   - Calculate prorated amount (if upgrading)
   - "Confirm Change" button
   - Immediately update access after payment

4. Access control logic:
   - Create middleware/hook: useHasAccess(courseId)
   - Check:
     * Is course free? → allow
     * User purchased course directly? → allow
     * Course in user's bundle? → allow
     * User has active subscription covering this course? → allow
     * Otherwise → redirect to pricing/purchase page
   
   - Use throughout app:
     * CourseDetail enroll button
     * CoursePlayer access check
     * Course preview vs full content

5. Admin-side subscription management:
   - View all active subscriptions
   - Manual grant/revoke access
   - Refund handling
   - Revenue analytics dashboard

Backend updates needed:
- Check course access in API permissions
- Custom permission class: HasPurchasedOrSubscribed
- Apply to content endpoints
- Return 403 with clear message if no access

Testing:
- Test proration calculations
- Verify access grants immediately after payment
- Ensure cancellation doesn't affect until period end
- Test subscription renewals (use Stripe test clock)
```

---

## **🔧 Cross-Phase Instructions**

### **API Client Setup**

**PROMPT:**

```jsx
Create organized API client structure with axios.

File structure:
src/api/
  ├── client.ts (axios instance with config)
  ├── courses.ts (course endpoints)
  ├── cards.ts (card interaction endpoints)
  ├── enrollments.ts (enrollment endpoints)
  ├── reviews.ts (review endpoints)
  ├── payments.ts (payment endpoints)
  └── index.ts (export all)

client.ts:
- Create axios instance with baseURL from env
- Add interceptors for:
  * Request: attach auth token/credentials
  * Response: handle 401 (logout), common errors
- Configure timeout (30s)
- Enable credentials for cookies

Each API file:
- Export object with methods (fetchCourses, enrollCourse, etc.)
- Use TypeScript interfaces for request/response types
- Handle errors with try/catch
- Return typed responses

Example structure:
export const coursesApi = {
  fetchAll: (params) => client.get('/courses/', { params }),
  fetchDetail: (id) => client.get(`/courses/${id}/`),
  fetchContent: (id) => client.get(`/courses/${id}/content/`),
  // ...
};
```

### **React Query Integration**

**PROMPT:**

```jsx
Set up React Query for efficient data fetching and caching.

Configuration (in main.tsx or App.tsx):
- Wrap app with QueryClientProvider
- Configure QueryClient with:
  * defaultOptions:
    - queries: staleTime (5 min), cacheTime (10 min), retry (2)
    - mutations: retry (1)
  * QueryCache for global error handling

Custom hooks:
1. useCourses(filters):
   - useQuery with ['courses', filters] key
   - Fetch courses with filters
   - Enabled pagination
   - Return: data, isLoading, error, refetch

2. useCourse(id):
   - Fetch single course detail
   - Cache for 10 minutes
   - Prefetch on hover (optional)

3. useEnrollment(courseId):
   - Check enrollment status
   - useMutation for enroll action
   - Optimistic updates
   - Invalidate queries on success

4. useCardReveal():
   - useMutation for revealing cards
   - Optimistic UI update
   - Invalidate course content query

5. useCardComplete():
   - useMutation for completing cards
   - Show success toast
   - Update local cache

Query key structure:
- ['courses'] - all courses
- ['courses', filters] - filtered courses
- ['course', id] - specific course
- ['course-content', id] - full content
- ['enrollments'] - user enrollments
- ['reviews', courseId] - course reviews

Best practices:
- Prefetch data on hover for better UX
- Use optimistic updates for instant feedback
- Invalidate related queries after mutations
- Show loading states appropriately
- Handle errors with retry logic
```

### **Responsive Design System**

**PROMPT:**

```jsx
Implement comprehensive responsive design system.

Breakpoints (TailwindCSS):
- sm: 640px (mobile landscape)
- md: 768px (tablet)
- lg: 1024px (desktop)
- xl: 1280px (large desktop)
- 2xl: 1536px (wide screens)

Layout patterns:
1. Mobile-first approach:
   - Base styles for mobile
   - Use min-width media queries
   - Progressive enhancement

2. Container system:
   - Max widths: sm (640px), md (768px), lg (1024px), xl (1280px)
   - Horizontal padding: 4 (mobile), 6 (tablet), 8 (desktop)
   - Centered with margin auto

3. Grid systems:
   - Course cards: 1/2/3/4 columns
   - Benefits: 1/2/4 columns
   - Generic: grid-cols-1 md:grid-cols-2 lg:grid-cols-3

4. Navigation:
   - Mobile: hamburger menu, full-screen overlay
   - Desktop: horizontal nav bar, inline items

5. Typography scale:
   - h1: text-3xl/4xl/5xl (mobile/tablet/desktop)
   - h2: text-2xl/3xl/4xl
   - h3: text-xl/2xl/3xl
   - body: text-sm/base/lg

6. Spacing scale:
   - Consistent use of Tailwind spacing (0.25rem units)
   - Vertical rhythm: mb-4/6/8 for sections

Touch targets:
- Minimum 44x44px for interactive elements
- Increased padding on mobile
- Larger font sizes for readability

Testing checklist:
- Test all breakpoints in dev tools
- Physical device testing (iOS, Android)
- Touch gesture support
- Landscape orientation
- Accessibility on mobile (zoom, screen readers)
```

### **Performance Optimization**

**PROMPT:**

```jsx
Implement performance best practices across the platform.

Frontend optimizations:

1. Code splitting:
   - Route-based splitting with React.lazy()
   - Lazy load heavy components (charts, editors)
   - Separate vendor bundles

2. Image optimization:
   - Use WebP format with fallback
   - Responsive images with srcset
   - Lazy loading: loading="lazy"
   - Placeholder blur effect

3. Component optimization:
   - React.memo for expensive components
   - useMemo for computed values
   - useCallback for stable function references
   - Virtualization for long lists (react-window)

4. Bundle size:
   - Analyze with webpack-bundle-analyzer
   - Tree-shake unused code
   - Import specific components (lodash-es)
   - Dynamic imports for routes

5. Caching strategy:
   - Service worker for offline support
   - React Query caching
   - LocalStorage for user preferences
   - CDN for static assets

Backend optimizations:

1. Database queries:
   - Use select_related() for FKs
   - Use prefetch_related() for reverse FKs and M2M
   - Add indexes on filtered/sorted fields
   - Avoid N+1 queries

2. API response optimization:
   - Pagination for lists (25 per page)
   - Field selection in serializers
   - Compress responses (gzip)
   - ETag headers for caching

3. Caching layers:
   - Redis for API responses
   - Cache course catalog for 5 minutes
   - Cache user enrollments for 1 minute
   - Clear cache on data mutations

4. Media handling:
   - Thumbnail generation on upload
   - Multiple sizes for responsive images
   - CDN for media files
   - Lazy loading video content

Monitoring:
- Lighthouse scores (target: >90)
- Core Web Vitals (LCP, FID, CLS)
- Bundle size tracking
- API response times
```

### **Testing Strategy**

**PROMPT:**

```jsx
Implement comprehensive testing across frontend and backend.

Backend tests (Django):

1. Model tests:
   - Test model creation, validation
   - Test custom methods (calculate_totals, update_progress)
   - Test model relationships
   - Test signals

2. API tests:
   - Test all endpoints (public and authenticated)
   - Test permissions
   - Test pagination
   - Test filtering and search
   - Test error cases (404, 403, 400)

3. Integration tests:
   - Test enrollment flow end-to-end
   - Test payment webhook handling
   - Test progress tracking accuracy

Structure:
api/courses/tests/
  ├── test_models.py
  ├── test_views.py
  ├── test_permissions.py
  └── test_serializers.py

Run: python manage.py test
Coverage: coverage run --source='.' manage.py test && coverage report

Frontend tests (Vitest + React Testing Library):

1. Component tests:
   - CourseCard rendering and interactions
   - GameCard flip animation
   - Modal open/close
   - Form validation

2. Hook tests:
   - useCourses data fetching
   - useAuth state management
   - Custom hook logic

3. Integration tests:
   - Complete user flows (browse → enroll → learn)
   - API integration tests (mock axios)
   - Navigation and routing

Structure:
src/__tests__/
  ├── components/
  ├── hooks/
  ├── pages/
  └── utils/

Run: npm test
Coverage: npm test -- --coverage

E2E tests (Playwright):
- Critical user journeys:
  * Browse and search courses
  * Registration and login
  * Course enrollment
  * Card revealing and completion
  * Purchase flow (with Stripe test mode)

Configure in playwright.config.ts
Run: npx playwright test

Test coverage goals:
- Backend: >80% coverage
- Frontend: >70% coverage
- E2E: Cover critical paths
```

---

## **📚 Deployment Instructions**

### **Backend Deployment**

**PROMPT:**

```jsx
Deploy Django backend to production server (DigitalOcean, AWS, or Heroku).

Prerequisites:
- PostgreSQL database set up
- Redis instance for caching and RQ
- Domain name configured
- SSL certificate (Let's Encrypt)

Environment setup:
1. Create production settings (config/settings/prod.py):
   - DEBUG = False
   - ALLOWED_HOSTS with domain
   - CORS_ALLOWED_ORIGINS with frontend domain
   - CSRF_TRUSTED_ORIGINS
   - Database connection (use dj-database-url)
   - Secure cookie settings (SESSION_COOKIE_SECURE, etc.)
   - Static/media files configuration

2. Install production dependencies:
   - gunicorn or uWSGI
   - psycopg2-binary
   - django-redis

3. Set environment variables:
   - SECRET_KEY (generate new, never commit)
   - DATABASE_URL
   - REDIS_URL
   - STRIPE_SECRET_KEY
   - STRIPE_WEBHOOK_SECRET
   - DEFAULT_FROM_EMAIL
   - BREVO_API_KEY

Server configuration:
1. Application server (Gunicorn):
   - gunicorn config.wsgi:application
   - Workers: (2 × CPU cores) + 1
   - Bind to socket or port

2. Nginx reverse proxy:
   - Proxy requests to Gunicorn
   - Serve static files directly
   - Serve media files directly
   - SSL termination
   - Gzip compression
   - Security headers

3. Systemd service:
   - Create service file for Gunicorn
   - Auto-restart on failure
   - Start on boot

4. RQ worker service:
   - python manage.py rqworker default
   - Systemd service
   - Monitor and restart

5. Cron jobs:
   - python manage.py crontab add
   - Deactivate expired subscriptions
   - Generate reports

Database migrations:
- python manage.py migrate
- Create superuser: python manage.py createsuperuser

Static files:
- python manage.py collectstatic --noinput
- Configure Nginx to serve from STATIC_ROOT

Monitoring:
- Set up Sentry for error tracking
- Configure logging to file
- Set up uptime monitoring
- Database backup script (daily)

Checklist:
□ Database configured and migrated
□ Environment variables set
□ Static files collected
□ Gunicorn running
□ Nginx configured
□ SSL certificate installed
□ RQ worker running
□ Cron jobs scheduled
□ Stripe webhooks configured
□ Monitoring set up
□ Backup strategy in place
```

### **Frontend Deployment**

**PROMPT:**

```jsx
Deploy React frontend to Vercel, Netlify, or static hosting.

Build configuration:
1. Update vite.config.ts:
   - Set base URL if needed
   - Configure build output directory
   - Add environment-specific settings

2. Environment variables (.env.production):
   - VITE_API_URL (production backend URL)
   - VITE_STRIPE_PUBLIC_KEY (live key)

3. Build command:
   - npm run build
   - Generates optimized production bundle in dist/

Vercel deployment:
1. Install Vercel CLI: npm i -g vercel
2. Link project: vercel link
3. Set environment variables in Vercel dashboard
4. Deploy: vercel --prod
5. Configure custom domain

Netlify deployment:
1. Connect GitHub repository
2. Configure build settings:
   - Build command: npm run build
   - Publish directory: dist
3. Set environment variables
4. Configure redirects for SPA (netlify.toml):
   [[redirects]]
     from = "/*"
     to = "/index.html"
     status = 200
5. Deploy automatically on push

Static hosting (S3 + CloudFront):
1. Build locally
2. Upload dist/ to S3 bucket
3. Configure bucket for static website hosting
4. Create CloudFront distribution
5. Point domain to CloudFront

Post-deployment:
- Verify all environment variables
- Test authentication flow
- Verify API connectivity
- Check Stripe integration (test mode first)
- Run Lighthouse audit
- Set up analytics (Google Analytics, Mixpanel)
- Configure error tracking (Sentry)

Checklist:
□ Build completes without errors
□ Environment variables configured
□ API requests working (check network tab)
□ Authentication working
□ Images loading correctly
□ Stripe checkout working
□ Mobile responsive
□ HTTPS enabled
□ DNS configured
□ Analytics tracking
□ Error monitoring active
```

---

## **🎯 Final Integration & Testing**

**PROMPT:**

```jsx
Perform end-to-end integration testing and launch preparation.

Integration checklist:

1. Full user journey testing:
   □ Landing page loads correctly
   □ Course catalog browsing and filtering
   □ Course detail page shows complete info
   □ Registration and email verification
   □ Login and authentication persistence
   □ Course enrollment (free courses)
   □ Course player loads with all cards
   □ Card reveal and flip animation
   □ Quiz submission and feedback
   □ Action card completion
   □ Progress tracking updates
   □ My Learning dashboard accurate
   □ Course completion celebration
   □ Review submission

2. Payment flow testing (Stripe test mode):
   □ Checkout session creation
   □ Redirect to Stripe
   □ Test card payment (4242 4242 4242 4242)
   □ Webhook received and processed
   □ Course access granted immediately
   □ Confirmation email sent
   □ Purchase appears in history

3. Subscription testing:
   □ Subscription plan purchase
   □ Course access based on plan
   □ Renewal simulation (Stripe test clock)
   □ Cancellation flow
   □ Access retained until period end

4. Edge cases and error scenarios:
   □ Network errors (offline mode)
   □ 404 pages (course not found)
   □ 403 errors (unauthorized access)
   □ 500 errors (server errors)
   □ Payment failures
   □ Session expiration
   □ Concurrent enrollment attempts

5. Performance testing:
   □ Lighthouse scores (>90 target)
   □ Page load times (<3s)
   □ API response times (<500ms)
   □ Large course (100+ cards) performance
   □ Mobile device testing

6. Cross-browser testing:
   □ Chrome (latest)
   □ Firefox (latest)
   □ Safari (latest)
   □ Edge (latest)
   □ Mobile Safari (iOS)
   □ Mobile Chrome (Android)

7. Accessibility audit:
   □ Keyboard navigation
   □ Screen reader compatibility
   □ Color contrast ratios
   □ Focus indicators
   □ ARIA labels
   □ Alt text for images

8. Security audit:
   □ HTTPS enforced
   □ CORS configured correctly
   □ CSRF protection active
   □ SQL injection prevention
   □ XSS prevention
   □ Secure cookie settings
   □ Rate limiting active
   □ Stripe webhook signature validation

Launch preparation:
□ Database backups configured
□ Monitoring and alerts set up
□ Error tracking functional
□ Analytics tracking
□ Documentation complete
□ Admin trained on content creation
□ Support documentation ready
□ Terms of service and privacy policy
□ Beta tester feedback incorporated
□ Soft launch to small audience
□ Marketing materials prepared

Post-launch monitoring (first week):
- Monitor error rates (target: <0.1%)
- Check API response times
- Watch payment success rates
- Track user registration/enrollment
- Review user feedback
- Fix critical bugs immediately
- Plan first content updates
```

---

## **📖 Documentation Requirements**

**PROMPT:**

```jsx
Create comprehensive documentation for the USAM platform.

1. README.md (root):
   - Project overview and mission
   - Features list
   - Tech stack
   - Prerequisites (Node, Python versions)
   - Setup instructions:
     * Backend: virtualenv, pip install, migrations, runserver
     * Frontend: npm install, env setup, npm run dev
   - Environment variables reference
   - Project structure overview
   - Contributing guidelines
   - License

2. API Documentation:
   - Use DRF Spectacular (already configured)
   - Access at /swagger/ or /api/schema/
   - Document all endpoints with:
     * Description
     * Request parameters
     * Request body schema
     * Response schema
     * Example requests/responses
     * Authentication requirements
     * Error codes

3. Admin Guide (docs/ADMIN_GUIDE.md):
   - How to access admin panel
   - Creating courses:
     * Step-by-step with screenshots
     * Card creation guidelines
     * JSON structure for card details
     * Best practices for content
   - Managing enrollments
   - Handling reviews
   - Processing refunds
   - Analytics and reporting

4. Developer Guide (docs/DEVELOPER_GUIDE.md):
   - Architecture overview with diagrams
   - Database schema
   - API design decisions
   - Frontend component structure
   - State management patterns
   - Testing strategy
   - Deployment process
   - Common troubleshooting

5. User Guide (in-app or separate):
   - How to browse courses
   - How to enroll
   - Understanding the card system
   - Tracking progress
   - Managing subscriptions
   - Getting support

6. Code comments:
   - Docstrings for all Python functions/classes
   - JSDoc for TypeScript functions
   - Explain complex logic
   - Note any workarounds or quirks

7. Changelog (CHANGELOG.md):
   - Version history
   - Feature additions
   - Bug fixes
   - Breaking changes
   - Migration notes
```

---

## **✅ Success Criteria Summary**

### **Phase 1 Success:**

- ✅ Admin can create course with 48 cards matching template
- ✅ API returns proper JSON for all endpoints
- ✅ Public endpoints accessible without auth
- ✅ Authenticated endpoints require login
- ✅ Course preview works for unauthenticated users

### **Phase 2 Success:**

- ✅ Landing page fully responsive with smooth animations
- ✅ Course catalog with working filters and search
- ✅ Course detail page shows complete information
- ✅ Users can register, login, logout
- ✅ Authentication persists across sessions

### **Phase 3 Success:**

- ✅ Course player displays cards in grid
- ✅ Card flip animation smooth and 3D
- ✅ Cards reveal properly with API update
- ✅ Quiz completion provides feedback
- ✅ Progress updates in real-time
- ✅ My Learning dashboard accurate

### **Phase 4 Success:**

- ✅ Stripe checkout completes successfully
- ✅ Webhooks process payments
- ✅ Course access granted after purchase
- ✅ Subscriptions renew automatically
- ✅ Users can cancel subscriptions

### **Final Success:**

- ✅ Platform handles 1000+ concurrent users
- ✅ Page load times under 3 seconds
- ✅ Mobile experience excellent
- ✅ Zero critical bugs
- ✅ Positive user feedback
- ✅ Revenue tracking functional

---

## **🚀 Next Steps After MVP**

**Future enhancements to consider:**

1. **Certificates**: Generate PDF certificates on course completion
2. **Social features**: Student forums, peer reviews, leaderboards
3. **Advanced analytics**: Detailed student performance tracking
4. **Live sessions**: Integrate video conferencing for live Q&A
5. **Mobile apps**: Native iOS/Android apps
6. **AI features**: Personalized learning paths, content recommendations
7. **Content tools**: Built-in video editor, quiz generator
8. **White-label**: Allow organizations to brand platform
9. **Affiliate program**: Instructor revenue sharing
10. **Internationalization**: Multi-language support

---

This comprehensive prompt collection provides everything needed to build the USAM platform from scratch. Use each section as a standalone prompt with AI assistants or as specifications for development teams. Good luck with your build! 🎓