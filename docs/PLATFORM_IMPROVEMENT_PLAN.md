# E-USAM Platform Improvement Plan
## Complete Implementation-Ready Analysis & Roadmap

**Date:** 2026-08-09
**Status:** Implementation-Ready
**Scope:** Full platform audit, improvement, integration, and 10-year scalability preparation

---

## Table of Contents

1. [Current State Assessment](#1-current-state-assessment)
2. [What Works — Preserve](#2-what-works--preserve)
3. [What Is Incomplete — Complete](#3-what-is-incomplete--complete)
4. [What Is Weak — Strengthen](#4-what-is-weak--strengthen)
5. [Architectural Conflicts — Resolve](#5-architectural-conflicts--resolve)
6. [Educational Standards Integration](#6-educational-standards-integration)
7. [Engine Architecture — Strengthen & Unify](#7-engine-architecture--strengthen--unify)
8. [AI Generation Engine — Multi-Pass Pipeline](#8-ai-generation-engine--multi-pass-pipeline)
9. [Knowledge & Research Library](#9-knowledge--research-library)
10. [Admin Dashboard Transformation](#10-admin-dashboard-transformation)
11. [Guided Feature Tour — Restore & Strengthen](#11-guided-feature-tour--restore--strengthen)
12. [Frontend Architecture Improvements](#12-frontend-architecture-improvements)
13. [Infrastructure & Scalability](#13-infrastructure--scalability)
14. [Implementation Order & Dependencies](#14-implementation-order--dependencies)
15. [Acceptance Criteria](#15-acceptance-criteria)

---

## 1. Current State Assessment

### Platform Architecture

| Layer | Technology | Status |
|-------|-----------|--------|
| Backend | Django 5.2 + DRF + SimpleJWT | Production-ready |
| Frontend | React 18 + Vite + TypeScript + Tailwind + shadcn/ui (Radix) | Production-ready |
| Database | PostgreSQL 15 (prod) / SQLite (dev) | Configured |
| Cache | Redis 7 | Configured (docker-compose) |
| AI | AWS Bedrock (Nova Lite, DeepSeek v3.2, Llama4 Maverick) | Active |
| Email | Gmail OAuth2 | Working |
| Auth | JWT cookies (dj-rest-auth + allauth) | Working |
| Deployment | Docker Compose + Nginx + systemd | Ready |
| State Mgmt | Zustand + React Query + XState | Implemented |
| i18n | react-i18next (frontend) + modeltranslation (backend) | Bilingual EN/AR |

### Apps Inventory (16 Django apps)

| App | Models | Status |
|-----|--------|--------|
| users | User, UserProfile | Complete |
| core | PlatformSettings, engines | Complete |
| courses | 14+ models (Domain→Category→Course→Module→Lesson→Card) | Complete |
| simulations | 14+ models (Template→Phase→Session→Result→World→Task) | Complete |
| gamification | Badge, UserBadge, XPTransaction | Complete |
| ai_coach | AICoachSession, SmartNudge, StudySession, UserLearningPattern | Complete |
| ai_workspace | WorkspaceSession, WorkspaceMessage | Complete |
| onboarding | OnboardingQuiz, LearningPath, OnboardingStep, TourAnalytics, TourConfig | Complete |
| notifications | Notification, NotificationPreference, EmailLog | Complete |
| analytics | (uses service layer, no custom models) | Complete |
| careers | CareerGoal, CareerPath (shared with simulations) | Complete |
| bundles | (merged into courses app as CourseBundle) | Complete |
| admin_ai | (views only, no models) | Complete |
| translation | (management commands, no models) | Complete |
| marketing | (models for campaigns/promotions) | Complete |
| sandbox | (no models, subprocess code execution) | Complete |

### Services Layer (19 services — ALL implemented)

| Service | Purpose | Model Used |
|---------|---------|-----------|
| ai_service.py | Core AI orchestrator (coaching, generation, detection) | Nova Lite, Llama4 |
| ai_context.py | Secure read-only DB context for AI | N/A |
| enhanced_course_generator.py | 30+ card bilingual course generation | Nova Lite |
| simulation_ai_service.py | Full simulation AI (narrative, eval, NPC, world) | DeepSeek v3.2 |
| assessment_generator.py | Bilingual assessment question generation | Nova Lite |
| roadmap_service.py | Intelligent roadmap with gap analysis | Nova Lite |
| quality_assurance_service.py | Course quality scoring (0-100) | Rule-based |
| simulation_quality_service.py | Simulation quality scoring (0-100) | Rule-based |
| gamification_service.py | XP, badges, levels, streaks | N/A |
| certificate_service.py | PDF certificate generation | N/A |
| path_service.py | Learning path management | N/A |
| risk_mitigation_service.py | Simulation lifecycle management | N/A |
| notification_service.py | Email + in-app notifications | N/A |
| email_service.py | Gmail OAuth2 | N/A |
| analytics_service.py | Platform statistics | N/A |
| admin_ai_service.py | NLU for admin commands | Nova Lite |
| admin_settings_service.py | Admin preferences | N/A |
| image_service.py | Image optimization | N/A |
| masar_personalization_service.py | Character messaging | Rule-based |

### Frontend Pages (37 routes)

Landing, Login, Register, Dashboard, CourseCatalog, CourseDetail, CoursePlayer, CourseAssessment, Simulations, SimulationPlayer, DynamicSimulationPlayer, AICoach, Bundles, BundleDetail, CareerPaths, CareerJourney, MyCareerPath, MyLearning, Leaderboard, Badges, Certificates, CertificateVerify, Notifications, Profile, Onboarding, AdminDashboard, AdminChallenges, AdminSimulationGenerator, Categories, Pricing, RoadmapDetail, MasarShowcase, About, Contact, FAQ, NotFound

---

## 2. What Works — Preserve

These systems are fully functional and must NOT be rebuilt:

### PRESERVE COMPLETELY
- [ ] **Course Engine** — Full 6-level hierarchy, card-based learning, bilingual, quality scoring
- [ ] **Simulation Engine** — Guided + Dynamic modes, 14 models, career journeys, AI-driven
- [ ] **Gamification Engine** — 10 levels, 25+ XP reward types, badges, streaks, leaderboard
- [ ] **AI Coaching (Masar)** — Conversational coach with course detection, enrollment, bundle creation
- [ ] **Certificate Engine** — PDF generation, QR verification, templates, revocation
- [ ] **Notification Engine** — Email + in-app, preferences, retry logic, templates
- [ ] **Authentication** — JWT cookies, email-based, refresh rotation
- [ ] **Bilingual Architecture** — modeltranslation + `_ar` fields everywhere
- [ ] **AI Workspace** — Per-card tutoring, submission evaluation, graduated hints
- [ ] **Assessment System** — AI-generated questions, difficulty distribution, attempt tracking
- [ ] **Image Optimization** — WebP conversion, multiple sizes, responsive variants
- [ ] **Admin AI Chat** — Natural language course/bundle/roadmap creation
- [ ] **Risk Mitigation** — Progressive unlocking, versioning, feedback, domain review cycles
- [ ] **Sandbox** — Code execution (Python, JavaScript, Bash) with timeout/output limits
- [ ] **Docker Deployment** — PostgreSQL + Redis + Nginx + health checks

---

## 3. What Is Incomplete — Complete

### 3.1 Path Service Stubs
**File:** `backend/services/path_service.py`
**Issue:** `create_ai_path()` and `create_bundle_path()` return dicts instead of persisting to DB. `mark_course_complete_in_paths()` is a no-op.
**Fix:**
- Implement `create_ai_path()` to create `LearningPath` records with structured `path_data`
- Implement `create_bundle_path()` to create `LearningPath` from bundle courses
- Implement `mark_course_complete_in_paths()` to update path progress and trigger next-course recommendations
**Priority:** HIGH
**Depends on:** Nothing

### 3.2 Admin AI Intent Fallback
**File:** `backend/services/admin_ai_service.py`
**Issue:** `_ai_analyze_intent()` returns a static help message instead of calling AI when regex patterns don't match.
**Fix:** Implement actual Bedrock call for unrecognized intents with structured output parsing
**Priority:** MEDIUM
**Depends on:** Nothing

### 3.3 Guided Feature Tour (Frontend)
**Status:** Code exists but may not be activating correctly (recent commits show debugging efforts)
**Files:** `frontend/src/lib/onboarding/`, `frontend/src/components/TourEngine.tsx`, `frontend/src/hooks/useTour.ts`, `frontend/src/contexts/TourContext.tsx`
**Issue:** Tour system uses driver.js, steps are defined, but activation flow may be broken
**Fix:** See Section 11 for complete restoration plan
**Priority:** HIGH
**Depends on:** Nothing

### 3.4 Masar Personalization — Limited Message Pools
**File:** `backend/services/masar_personalization_service.py`
**Issue:** Only 1-3 message variants per scenario. Repetitive with frequent users.
**Fix:** Expand each message pool to 8-12 variants. Add seasonal/time-aware variants.
**Priority:** LOW
**Depends on:** Nothing

### 3.5 Weekly Digest Email
**File:** `backend/services/notification_service.py`
**Issue:** `send_weekly_digest()` exists but no scheduled task triggers it.
**Fix:** Add django_crontab entry or Redis Queue scheduled task
**Priority:** MEDIUM
**Depends on:** Redis (already in docker-compose)

---

## 4. What Is Weak — Strengthen

### 4.1 AI Content Quality — No Standards Enforcement

**Current state:** Generated courses pass only structural validation (card count, field presence, Arabic character detection). No pedagogical quality gates.

**Weaknesses:**
- No Diátaxis classification (tutorial vs how-to vs reference vs explanation)
- No Flesch-Kincaid readability scoring
- No Bloom's taxonomy alignment for learning outcomes
- No worked-example detection or fading verification
- No progressive difficulty curve validation
- No content density checks (word count per card)
- No style guide enforcement
- No factual accuracy verification
- Single-shot generation (no planning phase, no review pass)

**Fix:** See Section 8 (AI Generation Engine overhaul)

### 4.2 Quality Assurance — Superficial Arabic Check

**Current state:** `_contains_arabic()` only checks if Arabic characters exist, not quality.

**Fix:**
- Add minimum Arabic word count per field (not just character detection)
- Add Arabic sentence structure validation (subject-verb agreement hints)
- Add consistency check between EN and AR content (same information conveyed)
- Consider Arabic readability metrics (average word length, sentence length)

### 4.3 Two Competing Course Generators

**Current state:**
- `backend/api/ai/course_generator.py` — Uses Anthropic Claude directly (not Bedrock)
- `backend/services/enhanced_course_generator.py` — Uses Amazon Nova Lite via Bedrock

**Problem:** Two different pipelines, different quality, different prompts, different outputs. Maintenance burden.

**Fix:**
- Deprecate `api/ai/course_generator.py` (the legacy Anthropic direct one)
- Consolidate all generation through `enhanced_course_generator.py`
- Add model routing so stronger models (Claude via Bedrock if available) handle planning
- Single entry point: `GenerationEngine.generate_course()`

### 4.4 No Content Versioning

**Current state:** Courses can be updated but there's no version history for cards/content.

**Fix:**
- Add `CardVersion` model (card FK, version number, content snapshot, changed_by, changed_at)
- Track which version users completed (for analytics accuracy)
- Enable rollback to previous versions

### 4.5 No Search Engine

**Current state:** Django Filter + SearchFilter on specific viewsets. No full-text search, no fuzzy matching, no cross-entity search.

**Fix:**
- Phase 1: PostgreSQL full-text search with `SearchVector` + `SearchRank` (no new dependency)
- Phase 2 (future): Elasticsearch/Meilisearch for advanced search with Arabic morphology
- Unified search endpoint: `/api/v1/search/?q=` returning courses, simulations, paths, resources

### 4.6 No Event System / Activity Stream

**Current state:** Actions are handled inline (gamification triggers in views, notifications sent synchronously).

**Fix:**
- Add Django signals or a lightweight event bus
- Events: `course_enrolled`, `card_completed`, `simulation_started`, `badge_earned`, `level_up`, etc.
- Decouple gamification, notifications, analytics from direct view calls
- Enables future: webhooks, real-time updates (WebSocket), audit trail

### 4.7 Sandbox Security

**Current state:** Code execution via `subprocess` with 10s timeout and output limit. No containerization.

**Fix:**
- Phase 1: Add resource limits (memory, file system access, network disabled)
- Phase 2: Move to containerized execution (Docker-in-Docker or Firecracker microVM)
- Add language-specific security (disable `os`, `sys`, `subprocess` imports in Python)
- Rate limit code executions per user

---

## 5. Architectural Conflicts — Resolve

### 5.1 Cards Bypass Module/Lesson Hierarchy

**Conflict:** `Card` has direct FK to `Course`, not to `Lesson`. The Module→Lesson hierarchy exists but cards don't use it.

**Resolution:** This is actually a DELIBERATE design choice for flexibility. Cards are the atomic delivery unit and the flat structure enables easy reordering. However:
- Add optional `lesson` FK to Card (nullable) for courses that want hierarchical structure
- Keep flat access as the primary query path
- Module/Lesson become optional organizational layers for the course detail page

### 5.2 JWT Cookie Name Mismatch

**Conflict:** Cookie is named `ecomm-auth` (leftover from e-commerce template origin).

**Resolution:** Rename to `eusam-auth` in settings. This is a breaking change requiring:
- Frontend cookie name update
- Coordinated deployment (clear old cookies on first load)
- Add backward-compatibility period (accept both names temporarily)

### 5.3 Dev vs Production Database

**Conflict:** Dev uses SQLite, production uses PostgreSQL. Migration behavior can differ.

**Resolution:** 
- Require PostgreSQL for local development via docker-compose dev profile
- Keep SQLite as emergency fallback only
- Add `docker-compose.dev.yml` for local PostgreSQL + Redis

### 5.4 Duplicate Course Generation Entry Points

**Conflict:** Multiple paths trigger course generation:
- Admin AI chat → `enhanced_course_generator`
- API endpoint `/courses/generate-ai/` → unclear which generator
- Management commands → various generators

**Resolution:** Single `CourseGenerationEngine` class that all entry points call. Remove direct generator instantiation from views/commands.

---

## 6. Educational Standards Integration

### 6.1 Diátaxis Framework Implementation

Every card must be classified by its pedagogical purpose:

| Card Type | Diátaxis Category | Purpose |
|-----------|------------------|---------|
| knowledge | Explanation OR Reference | Understanding concepts or looking up facts |
| action | Tutorial OR How-to | Learning by doing (guided) or solving tasks (goal-oriented) |
| quiz | Assessment | Retrieval practice |
| discussion | Explanation | Deep understanding through discourse |
| power | Reference | Quick-access tools/formulas |

**Implementation:**
- Add `diataxis_type` field to Card model: `tutorial`, `howto`, `reference`, `explanation`
- AI generation prompts must specify Diátaxis type per card
- Quality validation checks for proper distribution (not all explanation, not all tutorial)
- Target distribution per difficulty level:
  - Beginner: 40% tutorial, 20% explanation, 20% howto, 20% reference
  - Intermediate: 25% tutorial, 25% explanation, 30% howto, 20% reference
  - Advanced: 15% tutorial, 20% explanation, 40% howto, 25% reference

### 6.2 Bloom's Taxonomy for Learning Outcomes

Add `bloom_level` to learning outcomes (JSON field structure):

```json
{
  "learning_outcomes": [
    {"text": "...", "text_ar": "...", "bloom_level": "apply", "assessment_method": "action_card"},
    {"text": "...", "text_ar": "...", "bloom_level": "analyze", "assessment_method": "simulation"}
  ]
}
```

Bloom levels: `remember`, `understand`, `apply`, `analyze`, `evaluate`, `create`

**Quality gate:** Advanced courses must have 60%+ outcomes at `apply` level or higher. Beginner courses must start with `remember`/`understand` but reach `apply` by end.

### 6.3 Worked Examples with Fading

For technical courses (Web Dev, Data Science, AI), enforce worked example pattern:

1. **Full worked example** (knowledge card with complete solution + explanation)
2. **Partially worked example** (action card with scaffolding, some blanks)
3. **Independent practice** (action card, no scaffolding)

**Implementation:**
- Add `example_progression` field to Card: `full_example`, `partial_example`, `independent`, `none`
- AI generation must produce this sequence for every new concept introduced
- Quality gate: Technical courses must have ≥1 full→partial→independent sequence per module

### 6.4 Readability Scoring

**Implementation:**
- Add `readability_score` to Card model (computed field, updated on save)
- Flesch-Kincaid for English content (target: grade 8-10 for general, 10-12 for advanced)
- Arabic readability: average sentence length + average word length proxy metric
- Quality gate in generation pipeline: reject cards with readability outside target range
- Library: Use `textstat` Python package for English FK scoring

### 6.5 EPPO (Every Page is Page One)

Each card/lesson must be understandable without reading previous cards:

**Implementation:**
- AI generation prompt rule: "Each card must define any term it uses for the first time, or link to the card where it was defined"
- Add `key_terms` JSON field to Card (terms defined in this card)
- Add `prerequisite_terms` JSON field (terms assumed known)
- Quality gate: `prerequisite_terms` must be subset of `key_terms` from prior cards

### 6.6 Constructive Alignment

Every learning outcome must have:
1. A teaching activity (cards that teach it)
2. An assessment activity (quiz/action/simulation that tests it)

**Implementation:**
- Add `outcome_id` to relevant cards (which outcome does this card serve?)
- Quality gate: Every declared learning outcome must have ≥1 teaching card AND ≥1 assessment card
- Gaps flagged in quality score

---

## 7. Engine Architecture — Strengthen & Unify

### 7.1 Engine Registry Pattern

Create a unified engine interface at `backend/engines/`:

```
backend/engines/
├── __init__.py          # Engine registry
├── base.py              # BaseEngine abstract class
├── course_engine.py     # Course lifecycle
├── bundle_engine.py     # Bundle management
├── simulation_engine.py # Simulation lifecycle
├── learning_path_engine.py
├── roadmap_engine.py
├── exam_engine.py
├── certificate_engine.py
├── gamification_engine.py
├── achievement_engine.py
├── leaderboard_engine.py
├── challenge_engine.py
├── notification_engine.py
├── analytics_engine.py
├── recommendation_engine.py
├── search_engine.py
├── generation_engine.py  # AI content generation
├── admin_workflow_engine.py
└── tour_engine.py
```

**BaseEngine interface:**
```python
class BaseEngine:
    def validate(self, data) -> ValidationResult
    def execute(self, action, **kwargs) -> EngineResult
    def get_status(self) -> EngineStatus
    def get_metrics(self) -> dict
```

### 7.2 Engine Improvements (per engine)

| Engine | Current State | Improvement |
|--------|--------------|-------------|
| Course | Functional but scattered across views/services | Consolidate into single engine with lifecycle states |
| Bundle | Works via CourseBundle model | Add smart bundling (auto-detect complementary courses) |
| Simulation | Excellent (most mature) | Add difficulty auto-calibration based on completion data |
| Learning Path | `path_service.py` has stubs | Complete implementation, add progress visualization |
| Roadmap | Works via `roadmap_service.py` | Add visual roadmap rendering, milestone tracking |
| Exam | Assessment system works | Add question bank pooling, anti-cheating (time limits, randomization) |
| Certificate | Complete | Add blockchain verification option (future), batch generation |
| Gamification | Complete | Add seasonal events, team challenges, custom badge creation |
| Achievement | Part of gamification | Separate into own engine with configurable achievement rules |
| Leaderboard | Basic implementation | Add time-scoped boards (weekly/monthly), domain-specific boards |
| Challenge | AdminChallenges page exists | Build full challenge engine (daily/weekly challenges, community) |
| Notification | Complete | Add WebSocket real-time, push notifications (PWA) |
| Analytics | Basic metrics | Add cohort analysis, funnel tracking, retention curves |
| Recommendation | In risk_mitigation + ai_service | Unify into dedicated engine with collaborative filtering |
| Search | Basic Django Filter | Full-text PostgreSQL search → future Meilisearch |
| Generation | Works but single-pass | Multi-pass pipeline (see Section 8) |
| Admin Workflow | Admin AI chat works | Add approval workflows, content scheduling, bulk operations |
| Tour | Exists but may be broken | Restore and harden (see Section 11) |

---

## 8. AI Generation Engine — Multi-Pass Pipeline

### 8.1 Current Pipeline (Single-Pass)

```
Admin Request → Parse Intent → Single LLM Call → Validate Structure → Save to DB
```

**Problems:** No planning, no quality review, no standards enforcement, no iteration.

### 8.2 Target Pipeline (Multi-Pass)

```
Request → Plan → Generate → Validate → Review → Standards Check → Approve/Reject → Publish
```

### 8.3 Implementation

#### Phase 1: Planning Pass
**Model:** Nova Lite (cheap, fast)
**Input:** Course request (title, domain, difficulty, target audience)
**Output:** Structured outline:
```json
{
  "course_outline": {
    "learning_outcomes": [{"text": "...", "bloom_level": "apply"}],
    "modules": [
      {
        "title": "...",
        "cards": [
          {"title": "...", "type": "knowledge", "diataxis": "explanation", "example_progression": "none"},
          {"title": "...", "type": "knowledge", "diataxis": "tutorial", "example_progression": "full_example"},
          {"title": "...", "type": "action", "diataxis": "tutorial", "example_progression": "partial_example"},
          {"title": "...", "type": "action", "diataxis": "howto", "example_progression": "independent"}
        ]
      }
    ],
    "assessment_strategy": "...",
    "prerequisite_knowledge": "...",
    "estimated_duration_hours": 5
  }
}
```

#### Phase 2: Card-by-Card Generation
**Model:** Nova Lite (8000 tokens per card)
**Input:** Outline + previous card context (for continuity)
**Output:** Full card content (EN + AR) with metadata

#### Phase 3: Automated Validation
**No AI — pure rule-based:**
- Flesch-Kincaid readability check (English)
- Arabic word count and sentence length check
- Bloom's taxonomy distribution validation
- Diátaxis type distribution validation
- Worked example sequence verification
- Card count and type balance
- Key terms → prerequisite terms chain validation
- EPPO: each card references/defines its terms

#### Phase 4: AI Review Pass
**Model:** Nova Lite or stronger model
**Input:** Generated course + validation results + standards document
**Output:** Revision suggestions, factual concerns, coherence issues

#### Phase 5: Standards Score
**Extend `QualityAssuranceService`:**

| Category | Points | Criteria |
|----------|--------|----------|
| Completeness | 15 | All fields filled, proper length |
| Card Balance | 10 | Type distribution matches targets |
| Bilingual Quality | 15 | Arabic present, minimum quality |
| Readability | 15 | FK score in target range |
| Pedagogical Structure | 15 | Bloom's alignment, Diátaxis distribution |
| Worked Examples | 10 | Full→partial→independent sequences |
| Assessment Alignment | 10 | Every outcome has matching assessment |
| EPPO Compliance | 10 | Terms defined/referenced properly |
| **Total** | **100** | **Minimum 75 for auto-publish** |

#### Phase 6: Publish Decision
- Score ≥ 85: Auto-publish
- Score 75-84: Auto-publish with improvement recommendations queued
- Score < 75: Hold for admin review, show specific failures

### 8.4 Model Routing Strategy

| Task | Recommended Model | Reasoning |
|------|------------------|-----------|
| Outline planning | Nova Lite | Structured output, fast, cheap |
| Card generation | Nova Lite | Good for structured JSON generation |
| Review/critique | Nova Lite or Claude Haiku via Bedrock | Needs reasoning about quality |
| Simulation narrative | DeepSeek v3.2 | Creative writing, role-play |
| Simulation evaluation | DeepSeek v3.2 | Nuanced scoring |
| Assessment questions | Nova Lite | Pattern-based generation |
| Arabic quality check | Nova Lite | Bilingual understanding |
| Admin NLU fallback | Nova Lite | Intent classification |
| Bundle recommendations | Llama4 Maverick | Good at multi-factor reasoning |

### 8.5 New Files Required

```
backend/engines/generation/
├── __init__.py
├── pipeline.py          # Multi-pass orchestrator
├── planner.py           # Phase 1: Outline generation
├── card_generator.py    # Phase 2: Per-card generation
├── validator.py         # Phase 3: Rule-based validation
├── reviewer.py          # Phase 4: AI review
├── scorer.py            # Phase 5: Standards scoring
├── publisher.py         # Phase 6: Publish decision
└── standards/
    ├── diataxis.py      # Diátaxis classification rules
    ├── bloom.py         # Bloom's taxonomy rules
    ├── readability.py   # FK scoring + Arabic readability
    ├── worked_examples.py  # Example progression rules
    └── eppo.py          # Every Page is Page One rules
```

---

## 9. Knowledge & Research Library

### 9.1 Data Model

```python
class ResourceLibrary(TimeStampedModel):
    """Organized collection of educational resources."""
    title = CharField(max_length=200)
    title_ar = CharField(max_length=200)
    slug = SlugField(unique=True)
    description = TextField()
    description_ar = TextField()
    domain = ForeignKey(Domain)
    resource_type = CharField(choices=[
        'book', 'paper', 'documentation', 'standard',
        'course', 'tool', 'framework', 'article', 'video_series'
    ])
    
class Resource(TimeStampedModel):
    """Individual educational resource."""
    library = ForeignKey(ResourceLibrary)
    title = CharField(max_length=300)
    title_ar = CharField(max_length=300, blank=True)
    url = URLField()
    author = CharField(max_length=200)
    source_organization = CharField(max_length=200)
    
    # Classification
    domain = ForeignKey(Domain)
    topics = JSONField(default=list)  # tag list
    difficulty_level = CharField(choices=DIFFICULTY_CHOICES)
    resource_type = CharField(choices=RESOURCE_TYPE_CHOICES)
    
    # Quality & Trust
    credibility_score = IntegerField(1-10)  # editorial review
    is_verified = BooleanField(default=False)
    verified_by = ForeignKey(User, null=True)
    is_free = BooleanField(default=True)
    language = CharField(choices=['en', 'ar', 'both'])
    
    # Metadata
    publication_year = IntegerField(null=True)
    last_verified_at = DateTimeField(null=True)
    citation_count = IntegerField(default=0)  # if academic
    
    # Usage
    view_count = IntegerField(default=0)
    recommendation_count = IntegerField(default=0)
    courses_referencing = ManyToManyField(Course, blank=True)
    
class ResourceReview(TimeStampedModel):
    """User review/rating of a resource."""
    resource = ForeignKey(Resource)
    user = ForeignKey(User)
    rating = IntegerField(1-5)
    review_text = TextField(blank=True)
    helpfulness_score = FloatField(default=0)
```

### 9.2 Initial Seeding Strategy

Using the references from the provided standards document:

| Domain | Sources to Seed |
|--------|----------------|
| Entrepreneurship | Y Combinator Library, Paul Graham essays, Strategyzer |
| Data Science | fastbook, Python DS Handbook, Kaggle Learn |
| Web Development | freeCodeCamp, MDN, The Odin Project |
| Customer Acquisition | Reforge, First Round Review |
| Specialization | MIT OCW, OSSU |
| Productivity | GTD framework, Cal Newport |
| UI Design | Material Design 3, Apple HIG, Refactoring UI |
| Leadership | HBR, First Round Review leadership |
| Communication | Plain Language, Google Tech Writing |
| Digital Marketing | Google Digital Garage, HubSpot Academy, Copyblogger |

### 9.3 Quality & Trust Rules

1. **Credibility tiers:**
   - Tier 1 (score 9-10): Official standards, university resources, peer-reviewed
   - Tier 2 (score 7-8): Industry leaders, well-maintained open source, professional publishers
   - Tier 3 (score 5-6): Blog posts from recognized experts, community resources
   - Below 5: Not accepted

2. **Freshness policy:**
   - Technical resources: verify annually (tech changes fast)
   - Business/soft skills: verify every 2 years
   - Academic/theoretical: verify every 5 years
   - Auto-flag resources not verified within their cycle

3. **Integration with AI generation:**
   - When generating a course, AI can reference relevant resources
   - Resources are suggested to learners as "further reading" per card
   - Quality scoring bonus if course references verified resources

### 9.4 API Endpoints

```
GET    /api/v1/resources/                    # Browse (filtered by domain, type, level)
GET    /api/v1/resources/{id}/               # Detail
GET    /api/v1/resources/libraries/           # Browse libraries
GET    /api/v1/resources/for-course/{slug}/   # Resources relevant to a course
POST   /api/v1/resources/suggest/             # User suggests a resource
POST   /api/v1/resources/{id}/review/         # User reviews a resource
GET    /api/v1/resources/search/?q=           # Search resources
```

---

## 10. Admin Dashboard Transformation

### 10.1 Current State

The AdminDashboard is a single page (`frontend/src/pages/AdminDashboard.tsx`) with the Admin AI Chat as primary interface. Additional pages: `AdminChallenges.tsx`, `AdminSimulationGenerator.tsx`.

### 10.2 Target Architecture

Transform into a multi-section control center:

```
/admin/
├── /admin/overview          # Platform health, key metrics, alerts
├── /admin/courses           # Course management (list, create, edit, quality review)
├── /admin/simulations       # Simulation management
├── /admin/bundles           # Bundle management
├── /admin/users             # User management, cohorts, permissions
├── /admin/content           # AI generation queue, quality review, publish queue
├── /admin/analytics         # Full analytics dashboard
├── /admin/resources         # Knowledge library management
├── /admin/gamification      # Badges, challenges, events configuration
├── /admin/notifications     # Notification campaigns, templates
├── /admin/settings          # Platform settings, AI config, feature flags
├── /admin/ai-chat           # The existing AI chat (preserved)
└── /admin/tour              # Tour step editor, analytics
```

### 10.3 AI-Powered Workflows

Replace manual form-heavy creation with intelligent workflows:

**Course Creation Workflow:**
1. Admin describes course goal in natural language (or selects from requests)
2. System generates outline with standards compliance preview
3. Admin reviews/adjusts outline
4. System generates full course (multi-pass pipeline)
5. Quality report shown with specific issues
6. Admin approves, requests revision, or edits manually
7. Publish (scheduled or immediate)

**Simulation Creation Workflow:**
1. Admin selects domain + difficulty + experience type
2. System generates scenario + phases + choices
3. Preview mode: admin plays through
4. Quality score shown
5. Approve or iterate

**Bundle Creation Workflow:**
1. Admin describes learning goal
2. AI suggests courses (existing) + identifies gaps
3. Admin confirms selections
4. System auto-generates bundle metadata, pricing suggestion, landing page copy

### 10.4 Real Controls Checklist

Every admin control must be verified to actually work:

- [ ] Create course → actually creates in DB with all fields
- [ ] Publish/unpublish course → changes visibility immediately
- [ ] Edit card content → saves and reflects in student view
- [ ] Create bundle → persists with correct course associations
- [ ] Create simulation → full template with phases created
- [ ] View analytics → shows real data, not mock/placeholder
- [ ] Manage users → can deactivate, change roles, view activity
- [ ] Configure gamification → badge rules actually trigger
- [ ] Send notification → actually delivered via email/in-app
- [ ] Generate content → pipeline runs, quality scored, result saved
- [ ] Feature flags → actually control frontend behavior (has_sandbox, etc.)
- [ ] Tour editor → changes reflect in live tour

---

## 11. Guided Feature Tour — Restore & Strengthen

### 11.1 Current Implementation

**Files that exist:**
- `frontend/src/lib/onboarding/steps.ts` — 20+ steps defined across pages
- `frontend/src/lib/onboarding/engine.ts` — Tour engine logic
- `frontend/src/lib/onboarding/resetTour.ts` — Reset functionality
- `frontend/src/components/TourEngine.tsx` — React component
- `frontend/src/hooks/useTour.ts` — Hook for tour state
- `frontend/src/hooks/useOnboardingTour.ts` — Alternative hook
- `frontend/src/contexts/TourContext.tsx` — Context provider
- `frontend/src/components/MasarCharacter.tsx` — Masar narrator character
- Backend: Full `OnboardingStep` model with admin CRUD, `TourConfig` singleton, `TourAnalytics`

**Library:** `driver.js` v1.8.0 (installed in package.json)

### 11.2 Intended Flow

```
User registers → Onboarding quiz (page: /onboarding) → Learning path shown →
User enters /dashboard → Guided Feature Tour auto-starts (first login only) →
Steps highlight features across pages → Tour completes → Normal platform use
```

### 11.3 Restoration Steps

1. **Check git history** for when tour stopped working:
   ```
   git log --oneline --all -- frontend/src/components/TourEngine.tsx
   git log --oneline --all -- frontend/src/contexts/TourContext.tsx
   ```

2. **Verify activation trigger:**
   - TourContext must check: `user.is_new && !hasCompletedTour && !isOnboardingPage`
   - Activation must happen AFTER initial data loads (courses, profile)
   - Must NOT activate on `/onboarding` page itself

3. **Fix z-index conflicts:**
   - Tour overlay must be highest z-index (z-[10000])
   - Masar character must be below tour overlay but above page content
   - Modal/dialog components must not override tour

4. **Cross-page navigation:**
   - When step.page differs from current route, navigate first, wait for render, then highlight
   - Use `MutationObserver` or retry with backoff to find target element after navigation

5. **State persistence:**
   - Store tour progress in localStorage: `eusam_tour_progress: { step: number, completed: boolean }`
   - Also sync to backend: `POST /api/v1/onboarding/analytics/record_start/`
   - On page refresh mid-tour: resume from last step

6. **Exit conditions:**
   - User clicks "Skip" → mark as skipped in analytics, don't show again
   - User completes all steps → mark as completed, celebration animation
   - User navigates away → pause tour, show "Resume tour?" on next dashboard visit

### 11.4 Backend Integration

The backend already has:
- `OnboardingStep` model (admin-configurable steps with bilingual content, CSS selectors, Masar expressions)
- `TourAnalytics` (completion tracking, drop-off analysis)
- `TourConfig` (singleton with enable/disable, A/B testing)
- API endpoints: `/api/v1/onboarding/steps/by_tour/`, `/api/v1/onboarding/analytics/record_start/`

**Action:** Frontend should fetch steps from backend API (not just use hardcoded `steps.ts`). Fallback to hardcoded if API unavailable. This enables admin to reorder/edit steps without code deployment.

---

## 12. Frontend Architecture Improvements

### 12.1 State Management Consolidation

**Current:** Mix of React Query (server state), Zustand (unclear usage), XState (state machines), React Context (auth, theme, language, tour, achievements)

**Improvement:**
- React Query for ALL server state (courses, user data, notifications)
- Zustand for UI-only state (sidebar open, filter selections)
- XState for complex flows only (simulation gameplay, onboarding wizard)
- Contexts for cross-cutting concerns only (auth, i18n, theme)
- Remove duplicated state (if API data is in React Query, don't duplicate in context)

### 12.2 API Client Standardization

**Current:** `frontend/src/api/client.ts` + `frontend/src/api/index.ts` + scattered axios calls

**Improvement:**
- Single API client with interceptors (auth refresh, error handling, language header)
- Generated TypeScript types from backend's drf-spectacular OpenAPI schema
- React Query hooks auto-generated or standardized pattern per resource

### 12.3 Code Splitting & Performance

**Current:** Manual chunks in vite.config.ts (react-vendor, ui-vendor, query-vendor, motion-vendor, form-vendor)

**Improvement:**
- Add route-based lazy loading for all pages: `React.lazy(() => import('./pages/...'))`
- Simulation components (heavy) should be their own chunk
- Admin pages in separate chunk (most users never load them)
- Monaco editor loaded only when sandbox is accessed
- Add `<Suspense>` boundaries with skeleton loading states

### 12.4 Component Architecture

**Current:** 94 components, flat structure with simulation/ and ui/ subdirectories

**Improvement:**
- Organize by feature:
  ```
  components/
  ├── ui/           # shadcn/ui primitives (keep as-is)
  ├── layout/       # Header, Footer, Navbar, Sidebar
  ├── course/       # CourseCard, CoursePlayer, CardRenderer
  ├── simulation/   # (already organized)
  ├── gamification/ # Badges, XP, Streak, Level
  ├── masar/        # MasarCharacter, MasarCompanion, etc.
  ├── admin/        # Admin-specific components
  ├── onboarding/   # Tour, Welcome, Onboarding steps
  └── shared/       # LoadingSpinner, OptimizedImage, SEO
  ```

### 12.5 Missing Frontend Features to Build

| Feature | Priority | Dependencies |
|---------|----------|--------------|
| Resource Library page | MEDIUM | Backend Resource model |
| Full-text search UI | HIGH | Backend search endpoint |
| Admin multi-page dashboard | HIGH | None (frontend restructure) |
| Real-time notifications (WebSocket) | LOW | Backend WebSocket support |
| Offline mode (PWA) | LOW | Service worker |
| Challenge system UI | MEDIUM | Backend challenge engine |
| Visual roadmap (node graph) | MEDIUM | @xyflow/react (already installed!) |
| Weekly/monthly leaderboard tabs | LOW | Backend leaderboard endpoint update |

---

## 13. Infrastructure & Scalability

### 13.1 Current Infrastructure

- Docker Compose: PostgreSQL 15 + Redis 7 + Backend (Gunicorn) + Frontend (Nginx)
- WhiteNoise for static files
- Health checks on all services
- Nginx reverse proxy with frontend serving

### 13.2 Immediate Improvements

| Area | Current | Target | Priority |
|------|---------|--------|----------|
| Task queue | django_crontab only | Redis Queue (django-rq, already in INSTALLED_APPS) | HIGH |
| Background jobs | Inline execution | django-rq for: email, AI generation, analytics | HIGH |
| Caching | Redis configured but underused | Cache AI responses, course lists, search results | MEDIUM |
| Logging | Basic Django logging | Structured JSON logging + request tracing | MEDIUM |
| Monitoring | None | Health endpoint + basic metrics (Prometheus-ready) | MEDIUM |
| Backups | None configured | PostgreSQL pg_dump schedule + media backup | HIGH |
| SSL | Nginx configured but cert source unclear | Let's Encrypt + auto-renewal | HIGH |
| Rate limiting | RateLimitMiddleware exists | Verify it's properly configured per endpoint | MEDIUM |
| CORS | corsheaders installed | Verify production whitelist is correct | MEDIUM |

### 13.3 Scalability Preparation (10-year horizon)

| Concern | Current Ceiling | Preparation Now |
|---------|----------------|-----------------|
| Users | ~10K concurrent (single server) | Add database connection pooling (pgBouncer) |
| Content | ~1000 courses | PostgreSQL full-text search indexes now |
| AI costs | ~$50-200/month at current usage | Add generation caching, request deduplication |
| File storage | Local filesystem (Docker volume) | Abstract to S3-compatible storage interface |
| Real-time | None | Plan WebSocket layer (Django Channels or separate service) |
| Multi-region | Single region (us-east-2) | Keep infrastructure stateless (12-factor) |
| API versioning | No versioning | Add `/api/v1/` prefix consistently (already partial) |
| Mobile | PWA only | Design API for mobile-first (pagination, field selection) |

### 13.4 New Infrastructure Files Needed

```
docker-compose.dev.yml       # Local dev with PostgreSQL + Redis
backend/tasks/               # Strengthen: add scheduled task definitions
backend/tasks/weekly_digest.py
backend/tasks/quality_audit.py
backend/tasks/resource_freshness.py
backend/tasks/analytics_aggregation.py
scripts/backup.sh            # Database + media backup script
scripts/deploy.sh            # Zero-downtime deployment script
```

---

## 14. Implementation Order & Dependencies

### Phase 0: Critical Fixes (Week 1)
**No new features — fix what's broken**

| # | Task | Priority | Depends On |
|---|------|----------|-----------|
| 0.1 | Restore Guided Feature Tour (Section 11) | HIGH | Nothing |
| 0.2 | Complete `path_service.py` stubs | HIGH | Nothing |
| 0.3 | Fix JWT cookie name (`ecomm-auth` → `eusam-auth`) | MEDIUM | Nothing |
| 0.4 | Add scheduled weekly digest task | MEDIUM | Redis (already configured) |
| 0.5 | Verify all admin controls actually work | HIGH | Nothing |

### Phase 1: Educational Standards Foundation (Weeks 2-3)
**Add the quality infrastructure that everything else depends on**

| # | Task | Priority | Depends On |
|---|------|----------|-----------|
| 1.1 | Add `diataxis_type`, `bloom_level`, `readability_score`, `example_progression` fields to Card model | HIGH | Nothing |
| 1.2 | Install `textstat` package, implement readability scoring | HIGH | 1.1 |
| 1.3 | Create `backend/engines/generation/standards/` with all rule modules | HIGH | 1.1 |
| 1.4 | Extend `QualityAssuranceService` with new 100-point rubric | HIGH | 1.2, 1.3 |
| 1.5 | Update existing AI generation prompts to include Diátaxis + Bloom's | HIGH | 1.1 |
| 1.6 | Create migration for new Card fields (nullable, backward-compatible) | HIGH | 1.1 |

### Phase 2: AI Generation Pipeline (Weeks 3-5)
**Transform single-pass into multi-pass**

| # | Task | Priority | Depends On |
|---|------|----------|-----------|
| 2.1 | Create `backend/engines/generation/pipeline.py` orchestrator | HIGH | Phase 1 |
| 2.2 | Implement `planner.py` (outline generation) | HIGH | 2.1 |
| 2.3 | Implement `card_generator.py` (per-card generation with context) | HIGH | 2.1 |
| 2.4 | Implement `validator.py` (rule-based checks) | HIGH | 1.3 |
| 2.5 | Implement `reviewer.py` (AI review pass) | MEDIUM | 2.3 |
| 2.6 | Implement `scorer.py` (new 100-point rubric) | HIGH | 1.4 |
| 2.7 | Implement `publisher.py` (auto-publish decision) | MEDIUM | 2.6 |
| 2.8 | Deprecate old `api/ai/course_generator.py` | MEDIUM | 2.1-2.7 working |
| 2.9 | Update Admin AI Chat to use new pipeline | HIGH | 2.1-2.7 |

### Phase 3: Knowledge Library & Search (Weeks 4-6)
**New capability that enhances everything**

| # | Task | Priority | Depends On |
|---|------|----------|-----------|
| 3.1 | Create Resource models (ResourceLibrary, Resource, ResourceReview) | HIGH | Nothing |
| 3.2 | Create Resource API endpoints + serializers | HIGH | 3.1 |
| 3.3 | Seed initial resources from standards document sources | MEDIUM | 3.2 |
| 3.4 | Implement PostgreSQL full-text search across courses + resources | HIGH | 3.1 |
| 3.5 | Create unified search API endpoint | HIGH | 3.4 |
| 3.6 | Build Resource Library frontend page | MEDIUM | 3.2 |
| 3.7 | Build Search page/component in frontend | HIGH | 3.5 |
| 3.8 | Integrate resources into AI generation (reference suggestions) | LOW | 3.3, Phase 2 |

### Phase 4: Engine Consolidation (Weeks 5-7)
**Refactor scattered logic into engines**

| # | Task | Priority | Depends On |
|---|------|----------|-----------|
| 4.1 | Create `backend/engines/base.py` with BaseEngine interface | HIGH | Nothing |
| 4.2 | Create `CourseEngine` consolidating course lifecycle | HIGH | 4.1 |
| 4.3 | Create `LearningPathEngine` with full path logic | HIGH | 4.1, 0.2 |
| 4.4 | Create `ChallengeEngine` (daily/weekly challenges) | MEDIUM | 4.1 |
| 4.5 | Create `RecommendationEngine` (unified recommendations) | MEDIUM | 4.1 |
| 4.6 | Create `SearchEngine` wrapping PostgreSQL FTS | HIGH | 3.4, 4.1 |
| 4.7 | Add event system (Django signals-based) | HIGH | 4.1 |
| 4.8 | Decouple gamification/notifications from views via events | MEDIUM | 4.7 |

### Phase 5: Admin Dashboard Enhancement (Weeks 6-8)
**Transform admin into true control center**

| # | Task | Priority | Depends On |
|---|------|----------|-----------|
| 5.1 | Design admin page structure (multi-page, sidebar nav) | HIGH | Nothing |
| 5.2 | Build admin overview page (health, metrics, alerts) | HIGH | 5.1 |
| 5.3 | Build course management page (list, filters, bulk actions) | HIGH | 5.1 |
| 5.4 | Build content queue page (generation in progress, review needed) | HIGH | Phase 2 |
| 5.5 | Build analytics dashboard page (charts, cohorts, funnels) | MEDIUM | 5.1 |
| 5.6 | Build resource management page | MEDIUM | 3.2, 5.1 |
| 5.7 | Build tour editor page (drag-drop step reordering) | MEDIUM | 5.1 |
| 5.8 | AI-powered bulk course improvement suggestions | LOW | Phase 2 |

### Phase 6: Frontend Hardening (Weeks 7-9)
**Performance, organization, missing features**

| # | Task | Priority | Depends On |
|---|------|----------|-----------|
| 6.1 | Add route-based code splitting (React.lazy for all pages) | HIGH | Nothing |
| 6.2 | Reorganize components by feature (course/, admin/, etc.) | MEDIUM | Nothing |
| 6.3 | Build visual roadmap page with @xyflow/react | MEDIUM | 4.3 |
| 6.4 | Build challenge system UI | MEDIUM | 4.4 |
| 6.5 | Add full-text search component (instant search with debounce) | HIGH | 3.5 |
| 6.6 | Standardize API hooks pattern (typed React Query hooks) | MEDIUM | Nothing |
| 6.7 | Admin dashboard pages (frontend) | HIGH | Phase 5 |

### Phase 7: Infrastructure & Reliability (Ongoing, parallel to all phases)

| # | Task | Priority | Depends On |
|---|------|----------|-----------|
| 7.1 | Configure django-rq for background tasks | HIGH | Nothing |
| 7.2 | Move AI generation to background tasks | HIGH | 7.1, Phase 2 |
| 7.3 | Add structured JSON logging | MEDIUM | Nothing |
| 7.4 | Create backup script (pg_dump + media) | HIGH | Nothing |
| 7.5 | Add PostgreSQL connection pooling config | MEDIUM | Nothing |
| 7.6 | Abstract file storage to S3-compatible interface | LOW | Nothing |
| 7.7 | Add docker-compose.dev.yml for local PostgreSQL | MEDIUM | Nothing |
| 7.8 | Generate OpenAPI client types for frontend | LOW | Nothing |

---

## 15. Acceptance Criteria

### Phase 0 Acceptance
- [ ] Tour activates on first login after onboarding quiz
- [ ] Tour navigates across pages correctly
- [ ] Tour does not overlap with modals or other overlays
- [ ] `LearningPath` records are created when AI recommends paths
- [ ] Weekly digest emails send on schedule
- [ ] Every admin button performs its stated action

### Phase 1 Acceptance
- [ ] New Card fields are migrated (no data loss)
- [ ] Readability scores computed for all existing EN content
- [ ] Quality rubric produces scores for existing courses
- [ ] Scores match intuition (high-quality courses score high)

### Phase 2 Acceptance
- [ ] Admin can generate a course through new pipeline
- [ ] Generated course has proper Diátaxis distribution
- [ ] Generated course has worked example sequences (for technical domains)
- [ ] Quality score of generated courses averages ≥80
- [ ] Generation takes <5 minutes for 30-card course
- [ ] Fallback to single-pass if pipeline fails

### Phase 3 Acceptance
- [ ] Resources browsable by domain, type, level
- [ ] Search returns relevant results across courses + resources
- [ ] Search handles Arabic queries
- [ ] Resources linkable to courses
- [ ] Admin can add/verify/remove resources

### Phase 4 Acceptance
- [ ] All engines follow BaseEngine interface
- [ ] Events fire for key actions (enrolled, completed, badge earned)
- [ ] Gamification works identically via events as before
- [ ] Challenge engine produces daily challenges

### Phase 5 Acceptance
- [ ] Admin can manage courses without AI chat (direct CRUD)
- [ ] Analytics show real data with time ranges
- [ ] Content queue shows pending generations with progress
- [ ] Tour editor allows reordering without code deployment

### Phase 6 Acceptance
- [ ] Initial page load <3s (with code splitting)
- [ ] Search results appear within 300ms of typing
- [ ] Visual roadmap renders interactive node graph
- [ ] No regressions in existing functionality

### Phase 7 Acceptance
- [ ] AI generation runs in background (non-blocking)
- [ ] Backups run daily, tested restore works
- [ ] Logs are structured JSON, queryable
- [ ] System handles 100 concurrent users without degradation

---

## Dependencies Summary (External Packages to Add)

### Backend (pip)
| Package | Purpose | Phase |
|---------|---------|-------|
| `textstat` | Flesch-Kincaid readability scoring | 1 |
| `pgvector` | Future: vector search for recommendations | Future |

### Frontend (npm)
| Package | Purpose | Status |
|---------|---------|--------|
| `@xyflow/react` | Visual roadmap rendering | Already installed |
| `driver.js` | Tour highlighting | Already installed |
| All Radix UI | UI primitives | Already installed |
| `@tanstack/react-query` | Server state | Already installed |

**Note:** No new major dependencies required. The platform already has excellent dependency choices. Only `textstat` is needed for Phase 1.

---

## Architecture Diagram (Target State)

```
┌─────────────────────────────────────────────────────────────────────┐
│                         FRONTEND (React + Vite)                       │
│  ┌─────────┐ ┌──────────┐ ┌──────────┐ ┌─────────┐ ┌────────────┐ │
│  │ Student │ │  Admin   │ │  Coach   │ │  Tour   │ │   Search   │ │
│  │  Pages  │ │Dashboard │ │ (Masar)  │ │ Engine  │ │  (Global)  │ │
│  └────┬────┘ └─────┬────┘ └────┬─────┘ └────┬────┘ └─────┬──────┘ │
│       └─────────────┴───────────┴────────────┴─────────────┘         │
│                              React Query                              │
└──────────────────────────────────┬───────────────────────────────────┘
                                   │ HTTPS / JWT
┌──────────────────────────────────┴───────────────────────────────────┐
│                         BACKEND (Django + DRF)                         │
│                                                                       │
│  ┌─── ENGINES ──────────────────────────────────────────────────┐    │
│  │ Course │ Simulation │ Generation │ Gamification │ Search │ ...│    │
│  └───┬──────────┬──────────┬──────────────┬───────────┬────────┘    │
│      │          │          │              │           │               │
│  ┌───┴──── SERVICES ──────┴──────────────┴───────────┴──────────┐   │
│  │ AI Service │ Quality │ Certificate │ Notification │ Analytics │   │
│  └───┬──────────────────────────────────────────────────────────┘    │
│      │                                                               │
│  ┌───┴──── EVENT BUS ──────────────────────────────────────────┐    │
│  │ course_enrolled │ card_completed │ badge_earned │ level_up   │    │
│  └──────────────────────────────────────────────────────────────┘    │
│                                                                       │
│  ┌──── BACKGROUND TASKS (django-rq + Redis) ───────────────────┐    │
│  │ AI Generation │ Email │ Analytics Aggregation │ Quality Audit │    │
│  └──────────────────────────────────────────────────────────────┘    │
└──────────────────────────────────┬───────────────────────────────────┘
                                   │
        ┌──────────────────────────┼──────────────────────────┐
        │                          │                          │
┌───────┴───────┐  ┌──────────────┴────────────┐  ┌─────────┴─────────┐
│  PostgreSQL   │  │      AWS Bedrock           │  │      Redis        │
│  (Data + FTS) │  │  Nova │ DeepSeek │ Llama4  │  │  Cache + Queue    │
└───────────────┘  └───────────────────────────┘  └───────────────────┘
```

---

## Summary of Decisions

| Decision | Rationale |
|----------|-----------|
| Keep card-flat-to-course structure | Flexibility for reordering, simplicity; add optional lesson FK |
| Consolidate to one course generator | Reduce maintenance, ensure consistent quality |
| Add multi-pass pipeline (not replace) | New pipeline is default; single-pass remains as fallback |
| PostgreSQL FTS before Meilisearch | No new dependency, good enough for current scale |
| Event system via Django signals | Lightweight, no new dependency, Django-native |
| django-rq for background tasks | Already in INSTALLED_APPS, Redis already deployed |
| Don't add Elasticsearch yet | Premature for current scale; PostgreSQL FTS handles it |
| Keep driver.js for tours | Already working, good API, no reason to switch |
| Don't add WebSocket yet | Not needed until real-time features are demanded |
| Resources as separate app | Clean separation, own lifecycle, optional integration |

---

*This document is the single source of truth for platform improvement. Implementation can begin immediately following the phase order above. Each phase produces independently valuable improvements while building toward the complete vision.*
