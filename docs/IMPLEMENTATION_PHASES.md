# Digital Simulation Engine — Final Implementation Plan

## Status: APPROVED FOR IMPLEMENTATION

---

## What Already Works (DO NOT TOUCH)
- SimulationTemplate, SimulationPhase, SimulationSession, SimulationResult models
- SimulationAIService (DeepSeek v3.2 via Bedrock)
- Frontend SimulationPlayer + XState machine + NarrativeInterface
- Gamification integration (XP on simulation completion)
- "The TaskFlow Crisis" guided simulation (LIVE on production)
- All 16 Django apps, course system, Masar, career paths, certificates

---

## Phase 1: Foundation — New Models + Integration Hooks

**Goal:** Add the database layer for dynamic simulations and connect simulations to the rest of the platform.

### 1.1 New Models (backend/api/simulations/models.py)

```python
class ProfessionProfile(models.Model):
    """What a profession covers — AI generates scenarios from this."""
    domain = models.OneToOneField('courses.Domain', on_delete=models.CASCADE, related_name='profession_profile')
    responsibilities = models.JSONField(default=list)    # ["strategy", "budget", "analytics", ...]
    kpis = models.JSONField(default=list)                # [{"id": "roas", "name": "ROAS", "unit": "x", "good": 3.0}]
    tools = models.JSONField(default=list)               # ["google_ads", "meta_ads", ...]
    market_dynamics = models.JSONField(default=list)     # ["competitor_actions", "trends", ...]
    seniority_levels = models.JSONField(default=list)    # [{"level": "junior", "focus": [...], "weeks": 4}]
    company_templates = models.JSONField(default=list)   # [{"name": "TechCorp", "size": "50", "industry": "SaaS"}]
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

class SimulationWorld(models.Model):
    """Evolving state of a dynamic simulation environment."""
    session = models.OneToOneField(SimulationSession, on_delete=models.CASCADE, related_name='world')
    company_context = models.JSONField(default=dict)     # Name, size, industry, situation
    market_state = models.JSONField(default=dict)        # Competitors, trends, season
    stakeholders = models.JSONField(default=list)        # [{name, role, mood, trust_level}]
    active_projects = models.JSONField(default=list)     # [{id, name, status, metrics}]
    kpi_values = models.JSONField(default=dict)          # {"roas": 2.1, "cac": 45, ...}
    simulation_day = models.IntegerField(default=1)
    simulation_week = models.IntegerField(default=1)
    upcoming_events = models.JSONField(default=list)     # AI-scheduled future events
    world_log = models.JSONField(default=list)           # History of events and changes
    updated_at = models.DateTimeField(auto_now=True)

class SimulationTask(models.Model):
    """A specific professional task within a dynamic simulation."""
    INPUT_TYPES = [
        ('decision', 'Make a Decision'),
        ('allocation', 'Allocate Resources/Budget'),
        ('creation', 'Create Content/Strategy/Plan'),
        ('analysis', 'Analyze Data & Report'),
        ('communication', 'Stakeholder Communication'),
        ('prioritization', 'Prioritize Competing Demands'),
    ]
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('active', 'Active'),
        ('completed', 'Completed'),
        ('expired', 'Expired'),
    ]
    
    session = models.ForeignKey(SimulationSession, on_delete=models.CASCADE, related_name='tasks')
    responsibility_area = models.CharField(max_length=50)
    title = models.CharField(max_length=255)
    title_ar = models.CharField(max_length=255, blank=True)
    description = models.TextField()
    description_ar = models.TextField(blank=True)
    context = models.JSONField(default=dict)             # Additional context for the task
    input_type = models.CharField(max_length=20, choices=INPUT_TYPES)
    options = models.JSONField(default=list, blank=True) # For decision type
    constraints = models.JSONField(default=dict)         # {deadline_day, budget_limit, ...}
    learner_response = models.JSONField(null=True, blank=True)
    ai_evaluation = models.JSONField(null=True, blank=True)
    score = models.IntegerField(default=0)
    max_score = models.IntegerField(default=20)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    order = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
```

### 1.2 Model Extensions (existing models)

```python
# SimulationSession — add mode field
mode = models.CharField(max_length=10, choices=[('guided', 'Guided'), ('dynamic', 'Dynamic')], default='guided')

# SimulationTemplate — add profession_profile link + mode
simulation_mode = models.CharField(max_length=10, choices=[('guided', 'Guided'), ('dynamic', 'Dynamic')], default='guided')
profession_profile = models.ForeignKey(ProfessionProfile, null=True, blank=True, on_delete=models.SET_NULL)
duration_weeks = models.IntegerField(default=4)  # How long the dynamic simulation spans

# RoadmapMilestone — add simulation link
simulation = models.ForeignKey('simulations.SimulationTemplate', null=True, blank=True, on_delete=models.SET_NULL)
milestone_type = models.CharField(max_length=20, default='course', choices=[
    ('course', 'Complete Course'), ('simulation', 'Complete Simulation'), ('both', 'Both')
])

# Badge — extend criteria_type choices
# Add: 'simulations_completed', 'simulation_grade_a', 'simulation_domains'
```

### 1.3 Migration + Seed Data

- Create migration for all new models + field additions
- Seed ProfessionProfile for: Marketing, Business, Product Management
- Seed 10 simulation-specific badges
- Add `simulation` FK values to relevant career milestones

---

## Phase 2: Dynamic Simulation AI Engine

**Goal:** The AI can generate worlds, create tasks, evaluate responses, and evolve environments.

### 2.1 AI Service Extensions (backend/services/simulation_ai_service.py)

New methods on SimulationAIService:

```python
def generate_world(self, template, profession_profile, user_level, language):
    """Create initial world state for a dynamic simulation."""
    # Returns: company_context, market_state, stakeholders, initial KPIs, first week events

def generate_tasks(self, world, profession_profile, session_state, language):
    """Generate 1-3 professional tasks based on current world state."""
    # Returns: list of task dicts with title, description, input_type, options, constraints

def evaluate_task_response(self, task, response, world, language):
    """Evaluate a learner's task response."""
    # Returns: score, feedback, consequence_narrative, world_changes, kpi_impacts

def advance_world(self, world, completed_tasks, language):
    """Evolve world state: time passes, events trigger, KPIs change."""
    # Returns: updated world state, new events, market changes

def generate_comprehensive_debrief(self, session, world, all_tasks, language):
    """Full post-simulation analysis."""
    # Returns: strengths, weaknesses, what senior would do, alternative strategies, growth areas
```

### 2.2 Dynamic Session Views (backend/api/simulations/views.py)

New actions on SimulationSessionViewSet:

```python
@action(detail=False, methods=['post'])
def start_dynamic(self, request):
    """Start a dynamic simulation session."""

@action(detail=True, methods=['get'])
def current_tasks(self, request, pk=None):
    """Get active tasks for current simulation turn."""

@action(detail=True, methods=['post'])
def submit_task(self, request, pk=None):
    """Submit response to a specific task."""

@action(detail=True, methods=['post'])
def advance_time(self, request, pk=None):
    """Advance to next week/period — triggers new events + tasks."""

@action(detail=True, methods=['post'])
def complete_dynamic(self, request, pk=None):
    """End dynamic simulation and get comprehensive debrief."""
```

### 2.3 New API Endpoints

```
POST   /api/v1/simulations/sessions/start_dynamic/
GET    /api/v1/simulations/sessions/{id}/current_tasks/
POST   /api/v1/simulations/sessions/{id}/submit_task/
POST   /api/v1/simulations/sessions/{id}/advance_time/
POST   /api/v1/simulations/sessions/{id}/complete_dynamic/
GET    /api/v1/simulations/professions/               # List ProfessionProfiles
GET    /api/v1/simulations/professions/{domain_slug}/ # Detail
```

---

## Phase 3: Rich Frontend Interfaces

**Goal:** Beyond narrative+choices — dashboard, communication, workspace, analysis, prioritization.

### 3.1 New Dependencies (frontend/package.json)

```json
{
  "recharts": "^2.12.0",
  "@dnd-kit/core": "^6.1.0",
  "@dnd-kit/sortable": "^8.0.0",
  "@dnd-kit/utilities": "^3.2.2"
}
```

### 3.2 New Components (frontend/src/components/simulation/)

```
simulation/
├── NarrativeInterface.tsx      ← ALREADY EXISTS
├── DashboardInterface.tsx      ← NEW: KPI cards, charts, resource sliders
├── CommunicationInterface.tsx  ← NEW: Email/chat with AI stakeholders
├── WorkspaceInterface.tsx      ← NEW: Forms for strategy/plan/content creation
├── DataAnalysisInterface.tsx   ← NEW: Tables, charts, interpretation prompts
├── PrioritizationInterface.tsx ← NEW: Drag-and-drop task ranking
├── TaskCard.tsx                ← NEW: Individual task display
├── WorldStatus.tsx             ← NEW: Current week, KPIs, active projects
├── TimelineBar.tsx             ← NEW: Visual timeline of simulation progress
└── DynamicHUD.tsx              ← NEW: HUD for dynamic mode (replaces SimulationHUD)
```

### 3.3 DashboardInterface Design

```
┌──────────────────────────────────────────────────────────────┐
│  Week 3 of 8   │  Budget: $45,000 remaining   │  Score: 72  │
├──────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐          │
│  │ ROAS    │ │ CAC     │ │ Engage  │ │ Convert │          │
│  │  2.4x   │ │  $38    │ │  4.2%   │ │  2.8%   │          │
│  │  ↑ 0.3  │ │  ↓ $5   │ │  ↑ 0.5  │ │  → 0.0  │          │
│  └─────────┘ └─────────┘ └─────────┘ └─────────┘          │
│                                                              │
│  [Chart: KPI trends over weeks]                             │
│                                                              │
│  ┌─ Task: Allocate Q4 Budget ───────────────────────────┐   │
│  │ Distribute $50,000 across channels:                   │   │
│  │ Google Ads:  [====|=========] $25,000                 │   │
│  │ Meta Ads:    [===|==========] $15,000                 │   │
│  │ Content:     [=|============] $7,000                  │   │
│  │ Email:       [|=============] $3,000                  │   │
│  │                                                       │   │
│  │ [Submit Allocation]                                   │   │
│  └───────────────────────────────────────────────────────┘   │
└──────────────────────────────────────────────────────────────┘
```

### 3.4 XState Machine Extension (frontend/src/machines/simulationMachine.ts)

Add dynamic mode states:
```
idle → loading → world_ready → tasks_active → submitting_task → 
  → task_evaluated → (back to tasks_active OR advance_time) →
  → time_advancing → tasks_active → ... → completing → debrief → done
```

### 3.5 New Pages/Routes

```
/simulations                        ← EXISTS (add filter for guided/dynamic)
/simulations/play/:slug             ← EXISTS (handles both modes)
```

No new routes needed — the player adapts based on template.simulation_mode.

---

## Phase 4: Deep Platform Integration

**Goal:** Simulation connects to every feature seamlessly.

### 4.1 Masar AI Integration

Update Masar system prompt to include:
- Awareness of available simulations per domain
- Recommends simulation after course completion: "Ready to practice? Try the Marketing Manager simulation."
- Uses simulation results to identify gaps: "Your budget allocation skills need work — here's a focused course module."

### 4.2 Career Path Integration

- RoadmapMilestone can now require simulation completion
- Progress calculation updated to include simulation milestones
- Frontend RoadmapDetail shows simulation milestones with play button

### 4.3 Certificate Integration

- CourseEnrollment completion check includes capstone simulation
- If template.is_capstone and grade < 'B': certificate not issued
- UI shows "Complete the capstone simulation to earn your certificate"

### 4.4 Gamification Integration

New badges to seed:
| Badge | Criteria | Rarity |
|-------|----------|--------|
| First Simulation | Complete any simulation | Common |
| The Strategist | Grade A in business sim | Rare |
| Marketing Pro | Grade A in marketing sim | Rare |
| Code Commander | Grade A in programming sim | Rare |
| Crisis Manager | Grade A in 3 different domains | Epic |
| Virtual Professional | 50+ simulation sessions | Epic |
| Simulation Master | Grade A in 5 different domains | Legendary |

New challenge action_types:
- `simulation_complete` — Complete any simulation
- `simulation_task_complete` — Complete X simulation tasks
- `simulation_score_80` — Score 80%+ in a simulation

### 4.5 Leaderboard Extension

Per-domain simulation leaderboard:
- `/api/v1/simulations/leaderboard/?domain=marketing&period=weekly`
- Ranks by average simulation score within domain

### 4.6 Analytics Extension

New UserActivity action_types:
- `simulation_start`, `simulation_complete`, `simulation_task_complete`
- `simulation_abandon`, `simulation_hint_used`

New admin metrics:
- Total simulation sessions, completion rate, avg score by domain
- Most popular simulations, avg session duration

### 4.7 Notifications

- "New simulation available in Marketing!" (admin publishes)
- "Your simulation analysis is ready" (AI debrief done)
- "You haven't finished your simulation — 2 tasks pending" (re-engagement)
- "You earned 'The Strategist' badge!" (badge notification)

---

## Phase 5: Scale, Content & Polish

### 5.1 More ProfessionProfiles

Create profiles for:
- Sales (pipeline, negotiation, forecasting, CRM)
- Data Analysis (cleaning, visualization, insights, reporting)
- Product Management (roadmap, prioritization, stakeholders, metrics)
- Programming (architecture, debugging, code review, deployment)
- UI/UX (research, wireframing, testing, iteration)
- Finance (budgeting, forecasting, analysis, reporting)
- HR (hiring, culture, conflict, compliance)
- Project Management (planning, risk, resources, delivery)

### 5.2 Adaptive Difficulty

AI adjusts based on:
- User's simulation history (past scores)
- Current streak (higher streak = harder tasks)
- Time spent (fast decisions = ready for more complexity)
- UserProfile.preferred_difficulty setting

### 5.3 Sound Design

```json
// frontend/public/sounds/
{
  "ambient_office": "office-ambiance.mp3",
  "task_arrive": "notification-ding.mp3",
  "task_complete": "success-chime.mp3",
  "kpi_up": "positive-tick.mp3",
  "kpi_down": "warning-tone.mp3",
  "week_advance": "clock-tick.mp3",
  "simulation_complete": "achievement-fanfare.mp3"
}
```

Library: Howler.js (`howler` npm package)

### 5.4 Social Features

- Share simulation result card (OG image generated server-side with Pillow)
- "Challenge a friend" — send simulation link with your score to beat
- Ghost mode — see aggregate decisions other learners made (anonymous)

### 5.5 Performance at Scale

- Redis cache for active SimulationWorld state (avoid DB reads every turn)
- django-rq for async AI calls (don't block request thread)
- Archive completed sessions to separate table after 90 days
- Limit world_log to last 50 entries (summarize older history)

---

## Execution Order

| # | Phase | Duration | Depends On |
|---|-------|----------|------------|
| 1 | Foundation Models + Migrations | 3-4 days | Nothing |
| 2 | Dynamic AI Engine (backend) | 5-7 days | Phase 1 |
| 3 | Rich Frontend Interfaces | 5-7 days | Phase 2 |
| 4 | Platform Integration | 3-4 days | Phase 2 + 3 |
| 5 | Scale + Polish | Ongoing | Phase 4 |

**Total for fully working dynamic simulation: ~3-4 weeks**
**MVP (Marketing + Business dynamic sim playable): ~2 weeks**

---

## Files to Create/Modify

### New Files:
```
backend/api/simulations/models_dynamic.py     (or extend models.py)
backend/api/simulations/views_dynamic.py
backend/api/simulations/serializers_dynamic.py
backend/api/simulations/urls.py               (extend)
backend/services/simulation_ai_service.py     (extend)
backend/api/simulations/management/commands/seed_professions.py
backend/api/simulations/management/commands/seed_simulation_badges.py
frontend/src/components/simulation/DashboardInterface.tsx
frontend/src/components/simulation/CommunicationInterface.tsx
frontend/src/components/simulation/WorkspaceInterface.tsx
frontend/src/components/simulation/DataAnalysisInterface.tsx
frontend/src/components/simulation/PrioritizationInterface.tsx
frontend/src/components/simulation/TaskCard.tsx
frontend/src/components/simulation/WorldStatus.tsx
frontend/src/components/simulation/DynamicHUD.tsx
frontend/src/components/simulation/TimelineBar.tsx
frontend/src/services/dynamicSimulationService.ts
```

### Modified Files:
```
backend/api/simulations/models.py             (add mode fields)
backend/api/simulations/views.py              (add dynamic actions)
backend/api/simulations/serializers.py        (new serializers)
backend/api/careers/models.py                 (add simulation FK)
backend/api/gamification/models.py            (extend criteria)
backend/services/gamification_service.py      (simulation XP logic)
frontend/src/pages/Simulations.tsx            (guided/dynamic tabs)
frontend/src/pages/SimulationPlayer.tsx       (dynamic mode routing)
frontend/src/machines/simulationMachine.ts    (dynamic states)
frontend/package.json                         (recharts, dnd-kit)
```

---

## Start: Phase 1 Implementation NOW
