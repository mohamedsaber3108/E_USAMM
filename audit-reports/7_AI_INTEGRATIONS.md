# E-USAM PLATFORM - AI INTEGRATIONS & API REQUIREMENTS

**Date:** 2026-06-21  
**AI Provider:** Anthropic Claude  
**Status:** ⚠️ **PARTIAL IMPLEMENTATION** (30% complete)

---

## EXECUTIVE SUMMARY

The E-USAM platform relies heavily on Anthropic's Claude AI for **7 core features**, but only **1 is partially implemented**. The platform requires an **Anthropic API key** and additional external service APIs for full functionality.

**Current AI Integration Status:**
- ✅ AIService class exists (500 lines)
- ⚠️ 1 method functional (analyze_assessment - 30% complete)
- ❌ 6 methods not implemented
- ❌ No API key in .env.example
- ❌ No error handling or cost tracking
- ❌ No background job processing

**Estimated Monthly AI Costs:**
- Beta (100 users): $50-100/month
- Launch (1,000 users): $200-500/month
- Scale (10,000 users): $1,500-3,000/month

---

## SECTION 1: ANTHROPIC CLAUDE INTEGRATION

### 1.1 API Configuration

**File:** `backend/services/ai_service.py`

**Current Configuration:**
```python
class AIService:
    def __init__(self):
        self.api_key = getattr(settings, 'ANTHROPIC_API_KEY', '')
        self.model = 'claude-sonnet-4-6'
        self._client = None
```

**Issues:**
1. ❌ API key not in `.env.example`
2. ⚠️ Model hardcoded (should be configurable)
3. ❌ No fallback model
4. ❌ No region configuration

**Required Configuration:**
```bash
# backend/.env.example (ADD THESE)
ANTHROPIC_API_KEY=                  # Get from console.anthropic.com
AI_MODEL=claude-sonnet-4-6          # Default model
AI_FALLBACK_MODEL=claude-haiku-4    # Cheaper fallback
AI_MAX_TOKENS=4000                  # Default max tokens
AI_TEMPERATURE=0.7                  # Default temperature
AI_ENABLE_COST_TRACKING=True        # Track costs
```

---

### 1.2 How to Get API Key

**Step 1: Create Anthropic Account**
```
1. Go to https://console.anthropic.com/
2. Sign up with email
3. Verify email
4. Add payment method (credit card required)
```

**Step 2: Generate API Key**
```
1. Go to console.anthropic.com/settings/keys
2. Click "Create Key"
3. Name: "E-USAM Production"
4. Copy key (starts with "sk-ant-api03-...")
5. Save to .env file
```

**Step 3: Set Billing Alerts**
```
1. Go to console.anthropic.com/settings/billing
2. Set up budget alert (e.g., $200/month)
3. Add notification email
```

---

### 1.3 Model Selection & Pricing

**Available Models (June 2026):**

| Model | Input Cost | Output Cost | Use Case | Speed |
|-------|-----------|------------|----------|-------|
| Claude Opus 4 | $15/1M tokens | $75/1M tokens | Complex reasoning | Slow |
| **Claude Sonnet 4.6** | $3/1M tokens | $15/1M tokens | **Balanced (recommended)** | **Fast** |
| Claude Haiku 4 | $0.25/1M tokens | $1.25/1M tokens | Simple tasks | Very Fast |

**Current Selection:** Claude Sonnet 4.6 ✅ (Good balance)

**Recommendation:**
- Use **Sonnet 4.6** for: Assessment analysis, path generation, coach conversations
- Use **Haiku 4** for: Simple tutor help, quick hints, simple grading
- Use **Opus 4** for: Complex assignment grading, in-depth analysis

**Cost Optimization:**
```python
# Dynamic model selection
def get_model_for_task(task_type):
    if task_type in ['simple_hint', 'quick_question']:
        return 'claude-haiku-4'  # Cheap & fast
    elif task_type in ['assessment', 'coach', 'path']:
        return 'claude-sonnet-4-6'  # Balanced
    elif task_type in ['complex_grade', 'deep_analysis']:
        return 'claude-opus-4'  # Most capable
```

---

## SECTION 2: AI FEATURES BREAKDOWN

### 2.1 Feature: Career Assessment Analysis ⚠️ 30% Complete

**Status:** Method exists but incomplete

**File:** `services/ai_service.py:69`

**Current Implementation:**
```python
def analyze_assessment(self, answers: dict) -> dict:
    prompt = f"""
    Analyze this user assessment and provide insights:
    {json.dumps(answers, indent=2)}
    
    Provide:
    1. skill_level (beginner/intermediate/advanced)
    2. strengths (list of 3-5 strengths)
    3. gaps (list of 3-5 areas for improvement)
    4. learning_pace (slow/moderate/fast)
    5. focus_areas (list of 3-5 recommended focus areas)
    
    Return as JSON.
    """
    
    response = self._call_api(prompt, max_tokens=1500)
    result = self._parse_json_response(response)
    # ... returns result or fallback
```

**Issues:**
1. ⚠️ Prompt is generic (needs improvement)
2. ❌ No context about available courses
3. ❌ No error handling
4. ❌ Returns empty fallback on failure

**When Used:**
- User completes career assessment (Phase 4)
- Triggers after final question submitted

**Estimated Cost per Call:**
- Input: ~500 tokens (assessment answers)
- Output: ~300 tokens (analysis)
- Total: ~800 tokens × $3/$15 per 1M = **$0.012 per analysis**

**Expected Usage:**
- Beta: 100 assessments/month = $1.20/month
- Launch: 1,000 assessments/month = $12/month
- Scale: 10,000 assessments/month = $120/month

---

### 2.2 Feature: Learning Path Generation ❌ 0% Complete

**Status:** Stub only (line 100)

**File:** `services/ai_service.py:100`

**Required Implementation:**
```python
def recommend_path(self, user_profile: dict, career_goal: str, skill_level: str) -> dict:
    """
    Generate personalized learning path
    
    Args:
        user_profile: {
            'current_level': int,
            'strengths': [str],
            'gaps': [str],
            'learning_pace': str,
            'time_availability': int,  # hours per week
        }
        career_goal: Career goal slug (e.g., 'full-stack-developer')
        skill_level: 'beginner' | 'intermediate' | 'advanced'
    
    Returns:
        {
            'roadmap_stages': [
                {
                    'stage_title': 'Foundations',
                    'estimated_weeks': 4,
                    'courses': [course_ids],
                    'milestones': ['Build portfolio', ...],
                }
            ],
            'total_estimated_months': 6,
            'recommended_daily_minutes': 60,
            'first_course_id': 42,
        }
    """
    # TODO: Implement
    pass
```

**When Used:**
- After assessment analysis
- When user selects career goal

**Estimated Cost per Call:**
- Input: ~1,000 tokens (user profile + goal context + available courses)
- Output: ~800 tokens (full path recommendations)
- Total: ~1,800 tokens = **$0.027 per path**

**Expected Usage:**
- Beta: 100 paths/month = $2.70/month
- Launch: 1,000 paths/month = $27/month
- Scale: 10,000 paths/month = $270/month

**API Key Required:** ✅ Same Anthropic key

---

### 2.3 Feature: AI Career Coach ❌ 0% Complete

**Status:** Model exists, no endpoints

**File:** `api/ai_coach/models.py:9` (CoachSession model)

**Required Implementation:**
```python
def coach_conversation(self, session_id: int, user_message: str) -> dict:
    """
    Handle career coach conversation
    
    Args:
        session_id: CoachSession ID (for context loading)
        user_message: User's question/message
    
    Returns:
        {
            'message': 'AI coach response',
            'suggestions': ['Try this course', ...],
            'action_items': ['Set a goal', ...],
            'tokens_used': {input: 1200, output: 600},
        }
    """
    
    # Load session history
    session = CoachSession.objects.get(id=session_id)
    user = session.user
    
    # Build context prompt
    context = f"""
    You are a career coach for {user.get_full_name()}.
    
    User Profile:
    - Career Goal: {user.career_goals.first().title}
    - Current Level: {user.profile.current_level}
    - Total XP: {user.profile.total_xp}
    - Completed Courses: {user.enrollments.filter(status='completed').count()}
    - Current Streak: {user.profile.current_streak} days
    
    Previous conversation:
    {json.dumps(session.messages[-5:], indent=2)}  # Last 5 messages
    
    User's new message: "{user_message}"
    
    Provide helpful, actionable coaching advice. Be encouraging but realistic.
    """
    
    response = self._call_api(context, max_tokens=800)
    
    # Save to session
    session.messages.append({
        'role': 'user',
        'content': user_message,
        'timestamp': timezone.now().isoformat()
    })
    session.messages.append({
        'role': 'assistant',
        'content': response,
        'timestamp': timezone.now().isoformat()
    })
    session.message_count += 2
    session.save()
    
    return {'message': response, 'tokens_used': {...}}
```

**When Used:**
- User clicks "Ask Career Coach" (Phase 6)
- Continuous conversation (multiple messages per session)

**Estimated Cost per Message:**
- Input: ~1,500 tokens (context + user message)
- Output: ~500 tokens (coach response)
- Total: ~2,000 tokens = **$0.030 per message**

**Expected Usage:**
- Average 5 messages per session
- Beta: 50 sessions/month × 5 = 250 messages = $7.50/month
- Launch: 500 sessions/month × 5 = 2,500 messages = $75/month
- Scale: 5,000 sessions/month × 5 = 25,000 messages = $750/month

**Rate Limiting Required:** ⚠️ 10 messages/hour per user

**API Key Required:** ✅ Same Anthropic key

---

### 2.4 Feature: AI Tutor (Card-Level Help) ❌ 0% Complete

**Status:** Model exists, no implementation

**File:** `api/ai_coach/models.py:64` (TutorSession model)

**Required Implementation:**
```python
def tutor_help(self, card_id: int, user_question: str, context: dict) -> dict:
    """
    Provide tutoring help for a specific card
    
    Args:
        card_id: Card ID
        user_question: User's question
        context: {
            'previous_attempts': [answers],
            'time_spent_seconds': int,
            'course_title': str,
        }
    
    Returns:
        {
            'explanation': 'Simplified explanation',
            'hint': 'Step-by-step hint',
            'example': 'Concrete example',
            'related_resources': [urls],
        }
    """
    
    card = Card.objects.get(id=card_id)
    
    prompt = f"""
    You are an AI tutor helping a student with this card:
    
    Card Type: {card.card_type}
    Title: {card.title}
    Content: {card.content}
    
    Student's question: "{user_question}"
    
    Context:
    - Previous attempts: {context.get('previous_attempts', [])}
    - Time spent: {context.get('time_spent_seconds', 0)} seconds
    
    Provide:
    1. A clear, simplified explanation
    2. A step-by-step hint (don't give the answer)
    3. A concrete example
    
    Be encouraging and patient.
    """
    
    response = self._call_api(prompt, max_tokens=600)
    # ... parse and return
```

**When Used:**
- User clicks "Get Help" on card (Phase 6)
- During quiz attempt
- When stuck on action card

**Estimated Cost per Help Request:**
- Input: ~600 tokens (card content + question)
- Output: ~400 tokens (help response)
- Total: ~1,000 tokens = **$0.015 per help**

**Expected Usage:**
- Beta: 200 helps/month = $3/month
- Launch: 2,000 helps/month = $30/month
- Scale: 20,000 helps/month = $300/month

**Rate Limiting Required:** ⚠️ 5 helps/hour per user

**API Key Required:** ✅ Same Anthropic key

---

### 2.5 Feature: Assignment Grading ❌ 0% Complete

**Status:** Not started (Phase 9)

**Required Implementation:**
```python
def grade_assignment(self, assignment_id: int, submission_text: str) -> dict:
    """
    AI-powered assignment grading
    
    Args:
        assignment_id: Assignment ID (contains rubric)
        submission_text: Student's submission
    
    Returns:
        {
            'score': 85,  # Out of 100
            'feedback': 'Your solution demonstrates...',
            'strengths': ['Good structure', ...],
            'improvements': ['Consider edge cases', ...],
            'suggestions': ['Try using...', ...],
            'rubric_scores': {
                'correctness': 90,
                'code_quality': 80,
                'documentation': 85,
            }
        }
    """
    
    assignment = Assignment.objects.get(id=assignment_id)
    
    prompt = f"""
    You are grading a student assignment.
    
    Assignment: {assignment.title}
    Instructions: {assignment.instructions}
    Grading Rubric:
    {json.dumps(assignment.rubric, indent=2)}
    
    Student Submission:
    {submission_text}
    
    Provide:
    1. Overall score (0-100)
    2. Detailed feedback (2-3 paragraphs)
    3. Strengths (3-5 bullet points)
    4. Areas for improvement (3-5 bullet points)
    5. Actionable suggestions
    6. Scores for each rubric criterion
    
    Return as JSON.
    """
    
    response = self._call_api(prompt, max_tokens=1500)
    # ... parse and save
```

**When Used:**
- Student submits assignment (Phase 9)
- Instructor requests re-grade

**Estimated Cost per Grading:**
- Input: ~1,500 tokens (assignment + rubric + submission)
- Output: ~1,000 tokens (detailed feedback)
- Total: ~2,500 tokens = **$0.0375 per grading**

**Expected Usage:**
- Beta: 100 submissions/month = $3.75/month
- Launch: 1,000 submissions/month = $37.50/month
- Scale: 10,000 submissions/month = $375/month

**API Key Required:** ✅ Same Anthropic key

---

### 2.6 Feature: AI Insights Generation ❌ 0% Complete

**Status:** Model exists, no implementation

**File:** `api/ai_coach/models.py:108` (AIInsight model)

**Required Implementation:**
```python
def generate_user_insights(self, user_id: int) -> list:
    """
    Generate personalized learning insights
    
    Args:
        user_id: User ID
    
    Returns:
        [
            {
                'type': 'strength',
                'title': 'Python Mastery',
                'description': 'You excel at Python challenges',
                'confidence': 85,
                'action_suggested': 'Try advanced Python course',
            }
        ]
    """
    
    user = User.objects.get(id=user_id)
    
    # Gather user data
    context = {
        'completed_courses': list(user.enrollments.filter(
            status='completed'
        ).values('course__title', 'progress_percentage', 'points_earned')),
        'card_progress': list(user.enrollments.first().card_progress.filter(
            is_revealed=True
        ).values('card__card_type', 'is_correct', 'user_answer')),
        'learning_pace': self._calculate_learning_pace(user),
        'struggle_points': self._identify_struggle_points(user),
    }
    
    prompt = f"""
    Analyze this learner's data and generate 3-5 insights:
    {json.dumps(context, indent=2)}
    
    Provide insights in these categories:
    - Strengths (skills they excel at)
    - Gaps (knowledge gaps)
    - Recommendations (next courses to take)
    - Milestones (predicted achievements)
    
    Return as JSON array.
    """
    
    response = self._call_api(prompt, max_tokens=1000)
    # ... parse and save to AIInsight model
```

**When Used:**
- Weekly (background job)
- On dashboard load (if stale)
- After course completion

**Estimated Cost per Insight Generation:**
- Input: ~1,200 tokens (user data)
- Output: ~600 tokens (insights)
- Total: ~1,800 tokens = **$0.027 per insight**

**Expected Usage:**
- Weekly for all active users
- Beta: 100 users = $2.70/month
- Launch: 1,000 users = $27/month
- Scale: 10,000 users = $270/month

**API Key Required:** ✅ Same Anthropic key

---

### 2.7 Feature: AI Content Generation (Future) ❌ NOT PLANNED

**Potential Use Cases:**
- Generate quiz questions from knowledge cards
- Create action challenge ideas
- Generate discussion prompts
- Write course summaries

**Estimated Cost:** TBD

**API Key Required:** ✅ Same Anthropic key

---

## SECTION 3: COST PROJECTIONS

### 3.1 Monthly AI Cost Breakdown

**Beta (100 active users):**
```
Assessment Analysis:        100 × $0.012 = $1.20
Path Generation:            100 × $0.027 = $2.70
Coach Sessions:             50 × 5 × $0.030 = $7.50
Tutor Help:                 200 × $0.015 = $3.00
Assignment Grading:         100 × $0.0375 = $3.75
Insights Generation:        100 × $0.027 = $2.70

Total: $20.85/month
```

**Launch (1,000 active users):**
```
Assessment Analysis:        1,000 × $0.012 = $12
Path Generation:            1,000 × $0.027 = $27
Coach Sessions:             500 × 5 × $0.030 = $75
Tutor Help:                 2,000 × $0.015 = $30
Assignment Grading:         1,000 × $0.0375 = $37.50
Insights Generation:        1,000 × $0.027 = $27

Total: $208.50/month
```

**Scale (10,000 active users):**
```
Assessment Analysis:        10,000 × $0.012 = $120
Path Generation:            10,000 × $0.027 = $270
Coach Sessions:             5,000 × 5 × $0.030 = $750
Tutor Help:                 20,000 × $0.015 = $300
Assignment Grading:         10,000 × $0.0375 = $375
Insights Generation:        10,000 × $0.027 = $270

Total: $2,085/month
```

---

### 3.2 Cost Optimization Strategies

**1. Use Cheaper Models for Simple Tasks**
```python
# tutor_help() - switch to Haiku
self.model = 'claude-haiku-4'  # $0.25/$1.25 per 1M tokens
# Savings: 85% per call
```

**2. Cache Common Responses**
```python
# Cache frequently asked questions
cache_key = f"tutor_help_{card_id}_{question_hash}"
cached_response = cache.get(cache_key)
if cached_response:
    return cached_response
# ... call AI and cache for 1 hour
```

**3. Limit Messages per User**
```python
# Rate limiting
@ratelimit(key='user', rate='10/h')
def coach_message(request):
    # User can only send 10 messages per hour
```

**4. Summarize Long Conversations**
```python
# After 10 messages, summarize history to reduce input tokens
if len(session.messages) > 10:
    summary = self.summarize_conversation(session.messages)
    context = summary  # Use summary instead of full history
```

**5. Background Jobs for Non-Time-Sensitive Tasks**
```python
# Insights generation - run weekly in background
@job
def generate_weekly_insights():
    for user in User.objects.filter(is_active=True):
        ai_service.generate_user_insights(user.id)
# No user waiting, can batch process during off-hours
```

**Estimated Savings:** 30-50% with all optimizations

---

## SECTION 4: OTHER EXTERNAL SERVICES

### 4.1 Email Service: Brevo (Sendinblue)

**Purpose:** Send notification emails, digests, reminders

**Status:** ⚠️ Configured but no API key in .env

**How to Get API Key:**
```
1. Sign up at https://www.brevo.com/ (free tier)
2. Verify email
3. Go to Settings → SMTP & API → API Keys
4. Create key: "E-USAM Production"
5. Copy key (starts with "xkeysib-")
```

**Required Configuration:**
```bash
# backend/.env (ADD THESE)
BREVO_API_KEY=xkeysib-xxxxx
DEFAULT_FROM_EMAIL=noreply@eusam.com
BREVO_SENDER_NAME=E-USAM Platform
```

**Pricing:**
```
Free Tier:   300 emails/day
Starter:     $25/month (20,000 emails/month)
Business:    $65/month (100,000 emails/month)
```

**Expected Usage:**
```
Beta:    50 users × 10 emails/month = 500 emails/month (free)
Launch:  1,000 users × 10 emails/month = 10,000 emails/month (free or $25)
Scale:   10,000 users × 10 emails/month = 100,000 emails/month ($65)
```

---

### 4.2 File Storage: AWS S3

**Purpose:** Store user uploads, course media, certificates

**Status:** ⚠️ Configured but not active

**How to Setup:**
```
1. Create AWS account at aws.amazon.com
2. Create IAM user with S3 permissions
3. Create S3 bucket: "eusam-media"
4. Generate access keys
5. Configure bucket policy (public read for media)
```

**Required Configuration:**
```bash
# backend/.env (ADD THESE)
AWS_ACCESS_KEY_ID=AKIAXXXXXXXXX
AWS_SECRET_ACCESS_KEY=xxxxxx
AWS_STORAGE_BUCKET_NAME=eusam-media
AWS_S3_REGION_NAME=us-east-1
USE_S3=True  # Set to True in production
```

**Pricing:**
```
Storage:    $0.023/GB/month (first 50TB)
Requests:   $0.005/1,000 PUT requests
            $0.0004/1,000 GET requests
Transfer:   Free within AWS, $0.09/GB outside
```

**Expected Costs:**
```
Beta:    1GB storage + 1,000 requests = $1/month
Launch:  50GB storage + 10,000 requests = $2/month
Scale:   500GB storage + 100,000 requests = $15/month
```

---

### 4.3 Payment Processing: Stripe

**Purpose:** Process course purchases, subscriptions

**Status:** ❌ Not configured (Phase 10)

**How to Setup:**
```
1. Create Stripe account at stripe.com
2. Complete business verification
3. Get API keys (test + production)
4. Install Stripe SDK: pip install stripe
```

**Required Configuration:**
```bash
# backend/.env (ADD THESE)
STRIPE_PUBLIC_KEY=pk_live_xxxxx
STRIPE_SECRET_KEY=sk_live_xxxxx
STRIPE_WEBHOOK_SECRET=whsec_xxxxx
```

**Pricing:**
```
Per transaction:  2.9% + $0.30
Subscription:     Additional $3/month per active subscription
```

**Required for:** Phase 10 (paid courses/bundles)

---

### 4.4 Error Tracking: Sentry

**Purpose:** Track production errors, performance issues

**Status:** ❌ Not configured

**How to Setup:**
```
1. Sign up at sentry.io
2. Create project: "E-USAM Backend"
3. Copy DSN
4. Install SDK: pip install sentry-sdk
```

**Required Configuration:**
```bash
# backend/.env (ADD THIS)
SENTRY_DSN=https://xxxxx@sentry.io/xxxxx
```

**Pricing:**
```
Free:       5,000 errors/month
Team:       $26/month (50,000 errors/month)
Business:   $80/month (250,000 errors/month)
```

**Required for:** Production deployment

---

### 4.5 Monitoring: UptimeRobot

**Purpose:** Monitor uptime, alert on downtime

**Status:** ❌ Not configured

**How to Setup:**
```
1. Sign up at uptimerobot.com (free)
2. Add monitor for https://eusam.com/api/health/
3. Set check interval: 5 minutes
4. Add email/SMS alerts
```

**Pricing:** Free tier (50 monitors)

**Required for:** Production deployment

---

## SECTION 5: API KEYS CHECKLIST

**Before Launch, You Must Obtain:**

### Required (Cannot launch without):
- [ ] **Anthropic API Key** - AI features
  - Get from: https://console.anthropic.com/
  - Add to: `.env` as `ANTHROPIC_API_KEY`
  - Setup: Billing alert at $200/month

- [ ] **Brevo API Key** - Email notifications
  - Get from: https://www.brevo.com/
  - Add to: `.env` as `BREVO_API_KEY`
  - Free tier: 300 emails/day

- [ ] **Sentry DSN** - Error tracking
  - Get from: https://sentry.io/
  - Add to: `.env` as `SENTRY_DSN`
  - Free tier: 5,000 errors/month

### Recommended (Improve experience):
- [ ] **AWS S3 Credentials** - File storage
  - Get from: AWS IAM console
  - Add to: `.env` as `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`
  - Cost: ~$2/month

### Optional (Phase 10):
- [ ] **Stripe API Keys** - Payment processing
  - Get from: https://dashboard.stripe.com/
  - Add to: `.env` as `STRIPE_PUBLIC_KEY`, `STRIPE_SECRET_KEY`
  - Required for: Paid courses

---

## SECTION 6: IMPLEMENTATION CHECKLIST

**To Enable AI Features:**

### Backend:
- [ ] Add `ANTHROPIC_API_KEY` to `.env.example`
- [ ] Generate Anthropic API key
- [ ] Implement missing AIService methods (6 methods)
- [ ] Add error handling to AI calls
- [ ] Add retry logic (exponential backoff)
- [ ] Add cost tracking (`AIUsage` model)
- [ ] Add rate limiting decorators
- [ ] Move AI calls to background jobs
- [ ] Create AI endpoints (coach, tutor, etc.)

### Frontend:
- [ ] Create AI Coach page (`AICoach.tsx`)
- [ ] Add "Get Help" button to cards
- [ ] Create Tutor help modal
- [ ] Show AI cost to admin (dashboard)

### Testing:
- [ ] Test with $5 test credit
- [ ] Verify all 7 AI features work
- [ ] Test rate limiting
- [ ] Test error handling (API down)
- [ ] Monitor costs during testing

---

## CONCLUSION

**AI Integration Status:** ⚠️ 30% Complete

**Missing Work:**
- 6 AI methods not implemented (4-5 days)
- No error handling (1 day)
- No cost tracking (1 day)
- No background jobs (1 day)
- No rate limiting (2 hours)

**Estimated Time to Complete:** 7-8 days

**Monthly AI Costs:**
- Beta: $50-100
- Launch: $200-500
- Scale: $1,500-3,000

**Required API Keys for Launch:**
1. ✅ Anthropic (AI) - **CRITICAL**
2. ✅ Brevo (Email) - **CRITICAL**
3. ✅ Sentry (Errors) - **CRITICAL**
4. ⚠️ AWS S3 (Storage) - **RECOMMENDED**
5. 🟡 Stripe (Payments) - **PHASE 10**

**Next Steps:**
1. Obtain Anthropic API key (today)
2. Complete AIService implementation (week 1)
3. Setup error tracking (week 1)
4. Test AI features with test credit (week 1)
5. Monitor costs during beta (ongoing)

---

**Document Status:** ✅ COMPLETE  
**Prepared By:** Senior Software Architect  
**Date:** 2026-06-21
