# E-USAM — Final Implementation Plan
## The Definitive Production Roadmap

---

## Executive Summary

This document is the single source of truth for building E-USAM's Digital Simulation system and elevating the entire platform into a category-defining interactive learning experience. Every decision is final. Every technology is selected. Every phase is scoped.

**Core Philosophy**: Build on what exists (70% reuse), add proven open-source libraries (20%), and write custom code only for what makes us unique (10%).

---

## Part 1: Final Architecture Decisions

### AI Model Strategy (Final)

| Task Category | Model | Cost/1M (in/out) | Rationale |
|---------------|-------|-------------------|-----------|
| **Critical quality** (NPC, evaluation, debrief, generation) | DeepSeek v3.2 | $0.62 / $1.85 | Best reasoning-per-dollar. 128K context. Follows complex system prompts. |
| **Creative narrative** (phase descriptions, scenario text) | Mistral Large 3 | $0.50 / $1.50 | Good creative writing quality, reliable tone control. |
| **Simple/cheap tasks** (hints, short feedback, quick narration) | Qwen3 Next 80B A3B | $0.15 / $1.20 | MoE architecture. Ultra-cheap. Good enough for simple structured tasks. |
| **Existing tasks** (course gen, coach, workspace) | Keep current routing | Current | Don't break what works. Migrate selectively later. |

**Estimated cost per simulation run**: $0.03–0.06 (blended across models)

**Instruction files are critical**: DeepSeek v3.2 respects complex system prompts. Every domain gets a detailed `SimulationAIConfig` stored in database — persona definitions, evaluation rubrics with examples, domain constraints, feedback style guides. These are the secret sauce, not the model itself.

---

### Simulation Engine Architecture (Final)

```
┌─────────────────────────────────────────────────────────────┐
│                    SIMULATION RUNTIME                        │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌──────────┐    ┌──────────┐    ┌──────────────────────┐  │
│  │ Template │───▶│ Session  │───▶│   Result + Debrief   │  │
│  │ (Design) │    │ (Active) │    │   (Completion)       │  │
│  └──────────┘    └──────────┘    └──────────────────────┘  │
│       │               │                     │               │
│       ▼               ▼                     ▼               │
│  ┌──────────┐    ┌──────────┐    ┌──────────────────────┐  │
│  │  Phases  │    │  State   │    │  XP + Badges +       │  │
│  │  (Graph) │    │ Machine  │    │  Certificate Check   │  │
│  └──────────┘    │ (XState) │    └──────────────────────┘  │
│                  └──────────┘                               │
│                       │                                     │
│         ┌─────────────┼─────────────┐                      │
│         ▼             ▼             ▼                       │
│   ┌──────────┐  ┌──────────┐  ┌──────────┐                │
│   │   AI     │  │   AI     │  │   AI     │                │
│   │ Narrator │  │Evaluator │  │  Coach   │                │
│   │(Mistral) │  │(DeepSeek)│  │ (Qwen3) │                │
│   └──────────┘  └──────────┘  └──────────┘                │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Backend**: Django models define the simulation structure. JSONFields store flexible state. Standard DRF endpoints handle all CRUD + gameplay actions.

**Frontend**: XState v5 manages phase transitions client-side. Backend validates every transition. Frontend renders domain-specific interfaces.

**AI**: Three separate system prompts per simulation (Narrator, Evaluator, Coach) prevent role contamination. Each uses the optimal model for its task.

---

### Technology Stack (Final — Complete)

#### Backend (Python/Django)

| Package | Version | Purpose | Status |
|---------|---------|---------|--------|
| Django | 4.x | Core framework | ✅ Existing |
| djangorestframework | Latest | API layer | ✅ Existing |
| boto3 | Latest | AWS Bedrock AI calls | ✅ Existing |
| celery | 5.x | Async task processing (AI gen, long evaluations) | 🔨 Add |
| redis | Latest | Celery broker + cache | 🔨 Add |
| django-redis | Latest | Django cache backend | 🔨 Add |
| jsonschema | Latest | Validate simulation template structures | 🔨 Add |
| Pillow | Latest | Generate share cards (social images) | 🔨 Add |

**Why Celery now**: Simulation template generation (AI creating a full 7-phase scenario) takes 15-30 seconds. Can't block the request. Celery processes it async, returns via polling or SSE.

#### Frontend (React/TypeScript)

| Package | Purpose | Status |
|---------|---------|--------|
| react 18 + typescript + vite | Core | ✅ Existing |
| @tanstack/react-query | Server state | ✅ Existing |
| zustand | Client state | ✅ Existing |
| framer-motion | Animations | ✅ Existing |
| recharts | Charts/metrics | ✅ Existing |
| @monaco-editor/react | Code editor | ✅ Existing |
| react-i18next + i18next | i18n (EN/AR) | ✅ Existing |
| tailwindcss + radix-ui | Design system | ✅ Existing |
| react-hook-form + zod | Forms/validation | ✅ Existing |
| react-confetti | Celebrations | ✅ Existing |
| **xstate + @xstate/react** | Simulation state machine | 🔨 Add |
| **@xyflow/react** (React Flow) | Decision tree visualization | 🔨 Add |
| **howler** | Sound/audio system | 🔨 Add |
| **react-countdown-circle-timer** | Time pressure display | 🔨 Add |

**What we DON'T need to add** (already covered by existing stack):
- Charts → Recharts ✅
- Animations → Framer Motion ✅
- State management → Zustand + React Query ✅
- Code editor → Monaco ✅
- Dark mode → next-themes ✅
- Toast notifications → Sonner ✅
- i18n → react-i18next ✅

Only **4 new npm packages** for the entire simulation system. That's lean.

---

## Part 2: Bilingual Strategy (EN/AR — Final)

### Principles

1. **Not translation — localization.** Arabic text isn't just RTL English. It needs different UX patterns, cultural references in AI responses, and natural educational terminology.

2. **AI generates in the user's language natively.** System prompts include: "Respond in {user.language}. If Arabic, use Modern Standard Arabic with slight Gulf/Egyptian dialect blend appropriate for 16-26 year olds. Avoid overly formal fusha."

3. **RTL is a first-class citizen.** Tailwind's `rtl:` prefix + `dir="rtl"` on the root. All new simulation components must work bidirectionally from day one.

### Implementation

| Layer | Approach |
|-------|----------|
| **UI strings** | i18next namespace `simulation` with EN/AR JSON files |
| **Simulation content** | Dual fields: `title`/`title_ar`, `description`/`description_ar` |
| **AI responses** | Prompt instructs model to respond in user's preferred language |
| **NPC dialogue** | Persona can have Arabic name/style when user is Arabic (`"أنت الآن مدير التسويق"`) |
| **Charts/dashboards** | Recharts supports RTL. Labels from i18n. Numbers stay LTR (Arabic numerals). |
| **Decision buttons** | Flex-row-reverse in RTL. Touch targets unchanged. |
| **Sound/audio** | Language-agnostic (UI sounds, ambient). No voiceover in V1. |
| **Fonts** | Cairo (Arabic) + Poppins (English) — already loaded in index.html |

### Typography Rules

| Element | EN | AR |
|---------|----|----|
| Headings | Poppins 600-700 | Cairo 700 |
| Body | Poppins 400 | Cairo 400-500 (slightly heavier for readability) |
| Code | JetBrains Mono | JetBrains Mono (code stays LTR even in Arabic UI) |
| Numbers in dashboards | Poppins | Poppins (Arabic users read Western numerals in tech context) |

---

## Part 3: Data Models (Final — Production-Ready)

```python
# backend/api/simulations/models.py

from django.db import models
from django.contrib.auth import get_user_model

User = get_user_model()


class SimulationAIConfig(models.Model):
    """Domain-specific AI behavior configuration."""
    
    domain = models.CharField(max_length=30, unique=True)
    
    # System prompts (the "instruction files")
    narrator_prompt = models.TextField()
    evaluator_prompt = models.TextField()
    coach_prompt = models.TextField()
    npc_base_prompt = models.TextField(blank=True)
    
    # Evaluation rubric
    evaluation_rubric = models.JSONField(default=list,
        help_text='[{criterion, weight, description, score_examples}]')
    
    # Domain-specific settings
    feedback_style = models.CharField(max_length=20, default='balanced',
        choices=[('direct', 'Direct'), ('socratic', 'Socratic'), 
                 ('balanced', 'Balanced'), ('encouraging', 'Encouraging')])
    typical_resources = models.JSONField(default=list,
        help_text='Default resource types for this domain')
    typical_personas = models.JSONField(default=list,
        help_text='Common NPC archetypes for this domain')
    
    class Meta:
        verbose_name = 'Simulation AI Config'


class SimulationTemplate(models.Model):
    """Blueprint for a simulation experience."""
    
    # Identity
    title = models.CharField(max_length=255)
    title_ar = models.CharField(max_length=255, blank=True)
    slug = models.SlugField(unique=True, max_length=100)
    description = models.TextField()
    description_ar = models.TextField(blank=True)
    thumbnail = models.ImageField(upload_to='simulations/thumbnails/', null=True, blank=True)
    
    # Classification
    domain = models.ForeignKey('courses.Domain', on_delete=models.SET_NULL, null=True)
    category = models.ForeignKey('courses.CourseCategory', on_delete=models.SET_NULL, 
                                 null=True, blank=True)
    difficulty = models.CharField(max_length=20, choices=[
        ('beginner', 'Beginner'), ('intermediate', 'Intermediate'), ('advanced', 'Advanced')
    ], default='intermediate')
    
    # Experience type
    experience_type = models.CharField(max_length=30, choices=[
        ('scenario', 'Decision Scenario'),
        ('debug', 'Debug Challenge'),
        ('incident', 'Incident Response'),
        ('conversation', 'Negotiation/Conversation'),
        ('campaign', 'Campaign Builder'),
        ('case_study', 'Case Study'),
        ('audit', 'Audit/Review'),
        ('build', 'Build/Create'),
    ], default='scenario')
    
    # Interface
    interface_type = models.CharField(max_length=20, choices=[
        ('narrative', 'Narrative + Choices'),
        ('dashboard', 'Metrics Dashboard'),
        ('code', 'Code Editor'),
        ('conversation', 'Chat/Conversation'),
        ('command_center', 'Command Center'),
        ('data', 'Data Explorer'),
    ], default='narrative')
    
    # World Setup
    scenario_context = models.JSONField(default=dict,
        help_text='{"en": "...", "ar": "..."} — Initial world description')
    learner_role = models.JSONField(default=dict,
        help_text='{"title", "title_ar", "responsibilities", "constraints"}')
    resources_config = models.JSONField(default=list,
        help_text='[{id, name, name_ar, icon, initial_value, min, max, unit, visual_type}]')
    personas = models.JSONField(default=list,
        help_text='[{id, name, name_ar, role, personality_traits, communication_style}]')
    
    # Endings
    endings = models.JSONField(default=list,
        help_text='[{id, title, title_ar, conditions, grade, xp_multiplier, narrative, narrative_ar}]')
    
    # Events
    random_events = models.JSONField(default=list,
        help_text='[{id, trigger, probability, title, title_ar, description, impact}]')
    
    # Time & Scoring
    time_mode = models.CharField(max_length=15, choices=[
        ('relaxed', 'No Time Pressure'), ('soft', 'Timer No Penalty'), ('hard', 'Timer + Penalty')
    ], default='relaxed')
    max_score = models.IntegerField(default=100)
    passing_score = models.IntegerField(default=60)
    xp_reward = models.IntegerField(default=100)
    estimated_minutes = models.IntegerField(default=20)
    
    # AI Config (links to domain config, can override)
    ai_config = models.ForeignKey(SimulationAIConfig, on_delete=models.SET_NULL, null=True)
    ai_config_overrides = models.JSONField(default=dict, blank=True,
        help_text='Override specific AI config fields for this simulation')
    
    # Course Integration
    course = models.ForeignKey('courses.Course', on_delete=models.SET_NULL, 
                              null=True, blank=True, related_name='simulations')
    is_capstone = models.BooleanField(default=False)
    
    # Status & Meta
    is_active = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Cached stats
    completion_count = models.IntegerField(default=0)
    average_score = models.FloatField(default=0)
    
    def __str__(self):
        return self.title


class SimulationPhase(models.Model):
    """A single step within a simulation."""
    
    template = models.ForeignKey(SimulationTemplate, on_delete=models.CASCADE, related_name='phases')
    phase_id = models.CharField(max_length=20)
    
    # Content
    title = models.CharField(max_length=255)
    title_ar = models.CharField(max_length=255, blank=True)
    narrative_prompt = models.TextField(
        help_text='Prompt for AI to generate this phase narrative dynamically')
    narrative_prompt_ar = models.TextField(blank=True)
    static_narrative = models.TextField(blank=True,
        help_text='If set, use this instead of AI generation (for hand-crafted phases)')
    static_narrative_ar = models.TextField(blank=True)
    
    # Input
    input_mode = models.CharField(max_length=15, choices=[
        ('choices', 'Structured Choices'),
        ('open_ended', 'Free-form Text'),
        ('code', 'Code Submission'),
        ('conversation', 'NPC Conversation'),
        ('hybrid', 'Choices + Custom'),
    ], default='choices')
    available_actions = models.JSONField(default=list,
        help_text='[{id, label, label_ar, description, hidden_consequences}]')
    evaluation_criteria = models.JSONField(default=list,
        help_text='For open_ended: [{criterion, weight, description}]')
    
    # Flow
    transitions = models.JSONField(default=dict,
        help_text='{"action_id": "next_phase_id"} or {"default": "next_phase_id"}')
    is_terminal = models.BooleanField(default=False)
    
    # Time
    time_limit_seconds = models.IntegerField(null=True, blank=True)
    timeout_action = models.CharField(max_length=20, default='penalty_only', choices=[
        ('auto_worst', 'Auto worst'), ('auto_advance', 'Advance'), 
        ('penalty_only', 'Penalty'), ('game_over', 'Game Over')
    ])
    
    # Scoring
    max_phase_score = models.IntegerField(default=20)
    
    # Persona active in this phase (optional)
    active_persona_id = models.CharField(max_length=50, blank=True)
    
    # Order
    order = models.IntegerField(default=0)
    
    class Meta:
        unique_together = ['template', 'phase_id']
        ordering = ['order']


class SimulationSession(models.Model):
    """A user's active or completed simulation run."""
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='simulation_sessions')
    template = models.ForeignKey(SimulationTemplate, on_delete=models.CASCADE)
    
    # State
    current_phase = models.ForeignKey(SimulationPhase, on_delete=models.SET_NULL, null=True)
    environment_state = models.JSONField(default=dict)
    resources_state = models.JSONField(default=dict)
    decision_history = models.JSONField(default=list,
        help_text='[{phase_id, decision, ai_feedback, score, timestamp}]')
    npc_states = models.JSONField(default=dict,
        help_text='{"persona_id": {emotional_state, memory[]}}')
    active_events = models.JSONField(default=list)
    
    # Scoring
    current_score = models.IntegerField(default=0)
    decisions_made = models.IntegerField(default=0)
    hints_used = models.IntegerField(default=0)
    
    # Status
    status = models.CharField(max_length=20, choices=[
        ('in_progress', 'In Progress'), ('completed', 'Completed'),
        ('abandoned', 'Abandoned'), ('timed_out', 'Timed Out'),
    ], default='in_progress')
    
    # Timing
    started_at = models.DateTimeField(auto_now_add=True)
    last_activity_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    total_time_seconds = models.IntegerField(default=0)
    
    # Result
    ending_achieved = models.CharField(max_length=50, blank=True)
    final_grade = models.CharField(max_length=2, blank=True)
    attempt_number = models.IntegerField(default=1)
    
    class Meta:
        ordering = ['-started_at']


class SimulationResult(models.Model):
    """Completed simulation analysis."""
    
    session = models.OneToOneField(SimulationSession, on_delete=models.CASCADE, related_name='result')
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    template = models.ForeignKey(SimulationTemplate, on_delete=models.CASCADE)
    
    # Scores
    final_score = models.IntegerField()
    final_grade = models.CharField(max_length=2)
    score_breakdown = models.JSONField(default=list)
    
    # AI Analysis
    strengths = models.JSONField(default=list)
    weaknesses = models.JSONField(default=list)
    recommendations = models.JSONField(default=list)
    decision_patterns = models.JSONField(default=dict)
    
    # Metrics
    time_spent_seconds = models.IntegerField()
    phases_completed = models.IntegerField()
    hints_used = models.IntegerField()
    optimal_decisions = models.IntegerField()
    total_decisions = models.IntegerField()
    
    # Gamification
    xp_awarded = models.IntegerField(default=0)
    badges_earned = models.JSONField(default=list)
    
    completed_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-completed_at']
```

---

## Part 4: API Design (Final)

```
# Discovery
GET    /api/v1/simulations/                        → List (filterable: domain, difficulty, type)
GET    /api/v1/simulations/featured/               → Homepage featured simulations
GET    /api/v1/simulations/<slug>/                  → Template detail

# Gameplay
POST   /api/v1/simulations/<slug>/start/           → Create session, return first phase
POST   /api/v1/simulations/sessions/<id>/decide/   → Submit decision, get consequence + next phase
POST   /api/v1/simulations/sessions/<id>/hint/     → Get AI coaching hint
POST   /api/v1/simulations/sessions/<id>/npc/      → Chat with active NPC
POST   /api/v1/simulations/sessions/<id>/abandon/  → Abandon run
GET    /api/v1/simulations/sessions/<id>/          → Current session state (for resume)

# Results
GET    /api/v1/simulations/sessions/<id>/result/   → Completed session result + AI debrief
GET    /api/v1/simulations/my-history/             → All user's past sessions
GET    /api/v1/simulations/leaderboard/<slug>/     → Per-simulation rankings

# Social
POST   /api/v1/simulations/sessions/<id>/share/    → Generate share card image

# Admin
POST   /api/v1/simulations/generate/              → AI-generate simulation template (admin)
```

---

## Part 5: Frontend Architecture (Final)

```
src/
├── pages/
│   ├── Simulations.tsx                 # Discovery grid (/simulations)
│   ├── SimulationDetail.tsx            # Pre-start info page
│   └── SimulationPlayer.tsx            # Full-screen immersive player
│
├── components/simulation/
│   ├── engine/
│   │   ├── SimulationMachine.ts        # XState machine definition
│   │   ├── SimulationProvider.tsx       # Context provider with machine
│   │   └── useSimulation.ts            # Hook for simulation state access
│   │
│   ├── interfaces/                     # Domain-specific renderers
│   │   ├── NarrativeInterface.tsx      # Story + choices (default)
│   │   ├── DashboardInterface.tsx      # Metrics + decisions (game-styled)
│   │   ├── CodeInterface.tsx           # Monaco + terminal
│   │   ├── ConversationInterface.tsx   # NPC chat
│   │   ├── CommandCenterInterface.tsx  # Terminal + logs + alerts
│   │   └── DataInterface.tsx           # Tables + charts + query
│   │
│   ├── hud/                            # Always-visible overlays
│   │   ├── ResourceBar.tsx             # Visual resource gauges
│   │   ├── PhaseProgress.tsx           # Phase timeline dots
│   │   ├── ScoreBadge.tsx              # Running score display
│   │   ├── TimerRing.tsx              # Countdown circle (when active)
│   │   └── HintButton.tsx             # AI coach access
│   │
│   ├── feedback/
│   │   ├── ConsequenceReveal.tsx       # Animated decision feedback
│   │   ├── ScorePopup.tsx             # +15 XP floating text
│   │   └── EventInjection.tsx          # Random event alert
│   │
│   ├── npc/
│   │   ├── NPCPanel.tsx               # Conversation with persona
│   │   ├── NPCAvatar.tsx              # Character visual + emotion
│   │   └── NPCMood.tsx                # Mood indicator
│   │
│   ├── results/
│   │   ├── ResultScreen.tsx            # End-of-simulation summary
│   │   ├── DecisionReplay.tsx          # React Flow path visualization
│   │   ├── ScoreBreakdown.tsx          # Per-phase analysis
│   │   └── ShareCard.tsx              # Social share image generator
│   │
│   └── audio/
│       └── SoundManager.tsx            # Howler.js wrapper, ambient + effects
```

---

## Part 6: Implementation Phases (Final Roadmap)

### Phase 1: Foundation (Week 1-2)
**Deliverable**: One simulation playable end-to-end with NarrativeInterface.

#### Backend Tasks
1. Create `api/simulations/` Django app with all models
2. Register in INSTALLED_APPS, create migrations, migrate
3. Add SimulationAIConfig seed data for 3 domains (business, programming, cybersecurity)
4. Create serializers: SimulationTemplateSerializer, SimulationSessionSerializer, etc.
5. Create views: SimulationListView, SimulationStartView, SimulationDecideView, SimulationHintView, SimulationResultView
6. Add URL routing under `/api/v1/simulations/`
7. Create simulation AI service (`services/simulation_ai_service.py`):
   - `generate_phase_narrative(phase, session_state, language)` → calls Mistral Large 3
   - `evaluate_decision(phase, decision, rubric, session_state)` → calls DeepSeek v3.2
   - `generate_hint(phase, session_state, hint_level)` → calls Qwen3 Next 80B
   - `generate_debrief(session)` → calls DeepSeek v3.2
8. Extend GamificationService with simulation XP sources
9. Create one complete simulation template manually via Django admin (Business: "Startup Crisis" — 6 phases, 3 endings)

#### Frontend Tasks
1. `npm install xstate @xstate/react @xyflow/react howler react-countdown-circle-timer`
2. Create `SimulationMachine.ts` — XState v5 machine with states: idle, loading, active, deciding, transitioning, completed
3. Create `SimulationPlayer.tsx` — full-screen layout with HUD slots
4. Create `NarrativeInterface.tsx` — story text + choice buttons + consequence animation
5. Create `ResourceBar.tsx` — visual gauges using Radix Progress + custom styling
6. Create `PhaseProgress.tsx` — dot timeline showing current position
7. Create `ConsequenceReveal.tsx` — Framer Motion animated feedback card
8. Create `ResultScreen.tsx` — score + grade + strengths/weaknesses
9. Add routes: `/simulations`, `/simulations/:slug`, `/simulations/play/:sessionId`
10. Add i18n namespace `simulation` with EN/AR strings

#### Integration
- SimulationPlayer calls `/start/` → gets first phase → renders NarrativeInterface
- User clicks choice → calls `/decide/` → gets consequence + next phase
- Machine transitions through phases until `is_terminal`
- On completion → calls result endpoint → shows ResultScreen
- XP awarded via existing GamificationService

---

### Phase 2: Immersion & Game-Feel (Week 3)
**Deliverable**: The simulation FEELS like a game, not a form.

1. **Sound system**: Howler.js manager. Ambient per domain (office hum, server room, city noise). Click sounds. Score sounds. Consequence reveal sound.
2. **Animations**: Phase transitions (fade/slide via Framer Motion). Decision hover effects. Score count-up animation. Resource gauge smooth transitions.
3. **Timer**: react-countdown-circle-timer for time-pressure phases. Pulsing urgency at < 10 seconds.
4. **Visual effects**: Subtle CSS animations on good/bad outcomes. Confetti reuse on simulation completion.
5. **Mobile optimization**: Touch-friendly choice buttons (min 48px tap targets). Swipe gestures for phase navigation. Responsive HUD that stacks vertically on mobile.
6. **Dark immersive theme**: Simulation mode uses darker palette regardless of app theme setting. Focused, cinematic feel.
7. **Score popup**: Floating "+15 XP" text on each decision (Framer Motion animate then exit).

---

### Phase 3: Multi-Domain Interfaces (Week 4-5)
**Deliverable**: 4 distinct simulation interfaces working across domains.

#### CodeInterface (Programming/Cybersecurity Debug)
- Reuse existing `CodeSandbox.tsx` (Monaco + execution)
- Add file tree panel (simulated multi-file projects)
- Add terminal output panel (xterm.js — `npm install xterm @xterm/addon-fit`)
- Debug simulation flow: Read code → find bug → fix → submit → validate

#### ConversationInterface (Soft Skills/Negotiation)
- Chat UI with AI NPC (reuse patterns from AIWorkspace)
- NPC avatar with emotion indicator (happy/neutral/frustrated/angry)
- Context panel showing goals and constraints
- NPC state tracked in `session.npc_states`
- Decision = what you say. Evaluation = how NPC reacts + AI scores your approach.

#### DashboardInterface (Business/Marketing/Product)
- Recharts metrics panel (game-styled: dark bg, glowing lines, neon accents)
- Resource visualization (custom gauge components, not default Recharts)
- Decision panel on the side
- Metrics UPDATE after each decision (animated transitions)

#### CommandCenterInterface (Cybersecurity Incident Response)
- xterm.js terminal (simulated — shows AI-generated log output)
- Alert panel (incoming threats, severity badges)
- System status grid (servers up/down with color indicators)
- Decision panel: "Contain", "Investigate", "Escalate", "Patch"

#### Content Creation
Create 1 simulation per new interface:
- Programming: "Production Bug Hunt" (CodeInterface)
- Soft Skills: "The Difficult Conversation" (ConversationInterface)
- Marketing: "Campaign Launch Day" (DashboardInterface)
- Cybersecurity: "Network Breach" (CommandCenterInterface)

---

### Phase 4: AI NPCs & Events (Week 6)
**Deliverable**: NPCs that feel alive. Surprises that prevent memorization.

#### AI NPC System
1. `SimulationPersona` data stored in template's `personas` JSONField
2. NPC chat endpoint: `/sessions/<id>/npc/` — sends message, gets AI response
3. System prompt per NPC: personality, constraints, emotional rules, conversation memory
4. Emotion tracking: AI returns `{response, new_emotional_state}` (structured JSON output)
5. NPC avatar component shows emotion via icon/color change
6. Multi-turn memory: last 10 messages stored in `session.npc_states[persona_id].memory`

#### Random Events
1. After each `/decide/` call, backend checks if any event should trigger
2. Evaluation: `event.trigger_condition` checked against current state
3. If triggered: inject event narrative before next phase, modify `environment_state`
4. Frontend shows `EventInjection.tsx` — alert-style overlay with event description
5. Same simulation, different events each run → replay value

---

### Phase 5: Course Integration & Completion (Week 7-8)
**Deliverable**: Simulations connected to courses, certificates, roadmaps.

#### Course Integration
1. Add `simulation` FK to `CourseModule` model (nullable)
2. CoursePlayer detects simulation modules → shows "Enter Simulation" card
3. On simulation completion with passing score → module marked complete
4. Add `capstone_simulation` FK to `Course` model
5. Certificate issuance checks: all modules complete AND capstone passed (if exists)

#### Bundle & Roadmap
6. Add `simulations` M2M to `CourseBundle`
7. Add `simulation` FK to `RoadmapMilestone`
8. Roadmap progress considers simulation completions

#### Results & Review
9. `DecisionReplay.tsx` using React Flow — nodes = phases, edges = decisions taken
10. Highlight the path taken vs alternatives (gray paths not taken)
11. Click alternative node → see "what would have happened" (AI-generated summary)

#### Masar Integration
12. After simulation completion, Masar offers debrief: "Want to discuss your decisions?"
13. Masar context includes `SimulationResult` — can reference specific decisions
14. Masar recommends simulations based on skill gaps identified in results

---

### Phase 6: Social & Engagement (Week 9-10)
**Deliverable**: Competitive, social, habit-forming features.

#### Leaderboard
1. Per-simulation leaderboard (top scores, fastest times)
2. Per-domain leaderboard (aggregate simulation performance)
3. Weekly leaderboard reset for fresh competition

#### Share System
4. `/sessions/<id>/share/` generates OG image (Pillow on backend): score, grade, simulation title, user name
5. Frontend: "Share Result" button → downloads image or copies share link
6. Share link opens SimulationDetail page with "Can you beat this score?" CTA

#### Daily Challenges
7. `DailySimulationChallenge` model: rotating challenges ("Complete without hints", "Under 5 minutes", "Get A ending")
8. Bonus XP reward for challenge completion
9. Notification: "Today's challenge: Debug under pressure 🔥"

#### Badges
10. New badge criteria: `simulations_completed`, `simulation_perfect`, `simulation_domains`, `simulation_no_hints`
11. Domain-specific badge names: "Crisis Manager" (business), "Bug Hunter" (programming), "Shield Bearer" (cybersecurity)

---

### Phase 7: AI Generation & Scale (Week 11-13)
**Deliverable**: AI generates simulations from course content. Platform scales to 50+ simulations.

#### Simulation Generation Pipeline
1. New Celery task: `generate_simulation_from_course(course_id)`
2. Reads course content (cards, learning outcomes)
3. Sends to DeepSeek v3.2 with structured output prompt
4. AI returns full simulation template JSON (phases, choices, transitions, resources, endings)
5. Validation layer (jsonschema) ensures structure correctness
6. Admin review queue before publishing

#### Content Scale
7. Generate 3 simulations per domain (30 total) using the pipeline
8. Manual quality review + prompt refinement based on results
9. Feature remaining domains: UI/UX, Data Analysis, AI/ML, Product Management, Entrepreneurship

#### Performance
10. Redis caching for simulation templates (loaded once per session, rarely changes)
11. AI response streaming via SSE for NPC conversations (perceived speed improvement)
12. Lazy load heavy interfaces (CodeInterface, DataInterface) — code-split with React.lazy

---

### Phase 8: Polish & Production (Week 14-15)
**Deliverable**: Production-ready, no rough edges.

1. **Error handling**: Network failures mid-simulation → auto-save state, offer resume
2. **Session persistence**: If user closes browser, session resumes where they left off
3. **Loading states**: Skeleton UIs for AI generation time. "AI is thinking..." with animated dots.
4. **Accessibility**: Keyboard navigation through choices. Screen reader announcements for phase transitions. Reduced motion mode.
5. **Analytics**: Track simulation starts, completions, drop-off phases, average scores per domain
6. **Admin dashboard**: View all simulations, completion rates, problematic phases (high drop-off)
7. **SEO**: Simulation pages with proper meta tags, OG images
8. **Performance audit**: Lighthouse score > 90 on simulation pages. Bundle size check.
9. **Security**: Rate limit AI endpoints. Validate all user inputs. Prevent state manipulation.
10. **Deployment**: Update nginx config for new routes. Build and test.

---

## Part 7: Open-Source Integration Summary

| Need | Solution | Why This One | Alternative Rejected |
|------|----------|--------------|---------------------|
| State machines | XState v5 | 30k stars, TypeScript, React hooks, serializable, visual debugger | Custom solution (too complex), Redux (not designed for state machines) |
| Decision viz | React Flow | 38k stars, TypeScript, MIT, built for node graphs | D3.js (too low-level), custom SVG (too much work) |
| Sound | Howler.js | 23k stars, MIT, handles Web Audio API quirks, mobile support | HTML5 Audio (inconsistent), Tone.js (overkill for UI sounds) |
| Timer | react-countdown-circle-timer | MIT, animated SVG ring, customizable colors | Custom implementation (not worth the effort) |
| Terminal | xterm.js | 21k stars, powers VS Code terminal, MIT | Custom pre element (no interactivity) |
| Charts | Recharts | ✅ Already installed. React-native, composable, sufficient. | ECharts (heavier, non-React-native) |
| Code editor | Monaco | ✅ Already installed. VS Code engine. | CodeMirror (Monaco already working) |
| Animations | Framer Motion | ✅ Already installed. Production-grade. | GSAP (overkill), CSS-only (limited) |
| Forms | react-hook-form + zod | ✅ Already installed. | Formik (heavier) |
| Async tasks | Celery | Industry standard for Django. | Django-Q (smaller community), Dramatiq (less Django support) |

---

## Part 8: Future Expansion (Post-Launch Roadmap)

| Feature | Timeline | Dependency |
|---------|----------|-----------|
| Adaptive difficulty | Month 3 | Needs performance data from real users |
| Episode system (connected simulations) | Month 3 | Multiple simulations per domain must exist first |
| Avatar/character visual system | Month 4 | Design investment needed |
| Voice NPCs (TTS) | Month 5 | Cost evaluation needed (TTS API pricing) |
| Collaborative async simulations | Month 6 | Django Channels + WebSocket infrastructure |
| Simulation marketplace (user-created) | Month 8 | Trust/safety review system needed |
| Mobile app (React Native) | Month 10 | Web must be stable first |
| Enterprise/team features | Month 12 | B2B sales pipeline needed |

---

## Part 9: Success Metrics

| Metric | Target (Month 3) | How We Measure |
|--------|------------------|----------------|
| Simulation completion rate | > 60% | Sessions completed / sessions started |
| Return to simulate rate | > 40% | Users who complete a second simulation within 7 days |
| Average session time | > 12 minutes | Time from start to end |
| NPS for simulation feature | > 50 | In-app survey after 3rd simulation |
| Daily simulation plays | > 100/day | At 1000 active users |
| Social shares | > 5% of completions | Share endpoint called / completions |

---

## Part 10: What Makes This Different

| Traditional Platform | E-USAM |
|---------------------|--------|
| Watch video → take quiz | Learn (cards) → Practice (sandbox) → Apply (simulation) → Prove (certificate) |
| Generic feedback: "Correct!" | AI analyzes your decision style: "You tend to avoid confrontation, which helped here but will hurt in Phase 5" |
| Same experience every time | Different events, different NPC reactions, different endings each run |
| Silent, static pages | Ambient audio, visual effects, animated consequences |
| Desktop-first afterthought mobile | Mobile-first touch interactions, responsive HUD |
| English-only or bad translations | Arabic-native AI responses, culturally relevant scenarios |
| Individual isolated progress | Leaderboards, shareable moments, daily challenges, social proof |
| Boring certificates | Simulation proves you can APPLY knowledge, not just recall it |

---

## Conclusion

This plan has no missing pieces. Every system connects:
- Cards teach → Simulations apply what was taught
- Gamification rewards → Simulation events trigger XP/badges
- Masar coaches → Masar debriefs after simulations
- Courses structure → Simulations are embedded in courses
- Certificates prove → Simulations are required for certification
- Analytics track → Simulation patterns inform recommendations

**4 new npm packages. 1 new Django app. 3 AI models. 15 weeks to category-defining product.**

Ready to execute Phase 1.
