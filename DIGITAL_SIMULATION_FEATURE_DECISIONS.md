# Digital Simulation — Feature Decisions & Technology Stack

---

## Part 1: Feature Analysis & Decisions

### Features Evaluated

Based on your proposed elements, I've analyzed each feature against these criteria:
- **Impact on learning**: How much it improves knowledge retention and skill building
- **Technical feasibility**: Can it be built within your current stack (Django + React + Bedrock)?
- **Reusability across domains**: Does it work for programming AND marketing AND soft skills?
- **Development cost**: Engineering effort relative to value delivered
- **Platform fit**: How naturally it integrates with E-USAM's existing architecture

---

### TIER 1: CORE FEATURES (Must-Have for Launch)

These form the minimum viable simulation engine. Without any one of these, the system doesn't qualify as a "simulation."

---

#### 1.1 Real-World Scenario Engine ✅ INCLUDE

**Decision**: Build a scenario templating system where each simulation starts with a rich contextual setup — a company, a crisis, a project, a system — described by AI-generated narrative.

**Implementation**:
- `SimulationTemplate.scenario_context` (JSONField) stores the world setup
- AI generates scenario descriptions dynamically using domain-specific prompts
- Scenarios are parameterized: same template, different variables (company size, budget, timeline)
- Bilingual (EN/AR) scenario rendering from the start

**Why core**: Without a compelling scenario, it's just a quiz with extra steps.

---

#### 1.2 Learner Role Assignment ✅ INCLUDE

**Decision**: Every simulation assigns the learner a specific persona with defined responsibilities, constraints, and authority level.

**Implementation**:
- `SimulationTemplate.learner_role` (JSONField): `{title, responsibilities[], constraints[], authority_level, context_brief}`
- Role-specific information revealed progressively (not all at once)
- AI addresses the learner by their role throughout ("As the Lead Developer, you need to...")

**Why core**: Role immersion is what separates simulation from exercise. It creates accountability and emotional investment.

---

#### 1.3 Interactive Decision Making ✅ INCLUDE

**Decision**: Two decision input modes, selectable per phase:

1. **Structured choices** — 2-5 options with distinct trade-offs (for beginners, or when specific paths are designed)
2. **Open-ended input** — Free-form text/code where AI evaluates the quality of the response (for advanced users, or creative/strategy domains)

**Implementation**:
- `SimulationPhase.input_mode`: `"choices" | "open_ended" | "hybrid"`
- For choices: `available_actions[]` with each action having `{id, label, description, hidden_consequences}`
- For open-ended: `evaluation_prompt` that tells AI how to score the free-form response
- Hybrid: shows choices but also allows "do something else" free-text option

**Why core**: This is THE interaction model. Everything else builds on top of decisions.

---

#### 1.4 Branching Logic & State Machine ✅ INCLUDE

**Decision**: Use a directed graph (not a tree) for simulation flow. Decisions can converge, diverge, and loop.

**Technology**: **XState v5** for frontend state management + custom backend state engine.

**Implementation**:
- Backend: `SimulationPhase` model with `transitions` (JSONField): `{decision_id: next_phase_id, conditions[]}`
- State stored in `SimulationSession.current_state` (JSONField): `{phase_id, environment, resources, history[]}`
- Frontend: XState machine interprets the phase graph, manages transitions, handles guards/conditions
- Supports: linear paths, branching, convergence, conditional loops, dead ends

**Why XState**: 
- 25k+ GitHub stars, TypeScript-native, React integration (`@xstate/react`)
- Visualizer tool for debugging/designing simulation flows
- Handles guards, actions, parallel states — exactly what branching simulations need
- Serializable state (can persist to backend JSONField)

**Why core**: Without branching, it's just a linear quiz. Branching creates the "your choices matter" experience.

---

#### 1.5 Consequences & Dynamic Feedback ✅ INCLUDE

**Decision**: Every decision produces visible consequences that alter the simulation world. Feedback is both immediate AND cumulative.

**Implementation**:
- **Immediate feedback**: After each decision, AI generates a 2-3 sentence consequence description
- **Environment mutations**: Decision triggers state changes in `environment_state` (budget changes, team morale shifts, metrics move)
- **Delayed consequences**: Some decisions trigger time-delayed effects (visible 2-3 phases later)
- **Metric dashboard**: Running indicators visible throughout (domain-specific: revenue, uptime, user satisfaction, etc.)

**Feedback types per domain**:
| Domain | Feedback Indicators |
|--------|-------------------|
| Business | Revenue, costs, market share, employee satisfaction |
| Marketing | Reach, engagement, conversion rate, brand sentiment |
| Programming | System uptime, bug count, tech debt score, deploy frequency |
| Cybersecurity | Threat level, compromised assets, detection time, containment status |
| Data/AI | Model accuracy, bias score, data quality, inference latency |
| UI/UX | User satisfaction, task completion rate, error rate, accessibility score |
| Product | Feature velocity, customer churn, NPS, sprint burndown |
| Soft Skills | Team trust, conflict level, meeting effectiveness, stakeholder satisfaction |

**Why core**: Consequences are what make simulations feel real. Without them, decisions feel arbitrary.

---

#### 1.6 AI-Powered Assessment & Coaching ✅ INCLUDE

**Decision**: Three-layer AI assessment, reusing the existing AI Workspace evaluation engine architecture:

1. **Per-decision scoring** (real-time): Each choice scored 0-100 against criteria
2. **Cumulative journey analysis** (end-of-simulation): Entire decision chain analyzed for patterns
3. **Coaching on demand** (optional): Learner can ask for strategic help mid-simulation

**Implementation**:
- Reuse `AIService._call_api()` with new `TaskType.SIMULATION_EVALUATE` and `TaskType.SIMULATION_COACH`
- Evaluation uses domain-specific rubrics (extend `CourseTemplate` → `SimulationAIConfig`)
- Three separate AI system prompts per simulation (Environment, Evaluator, Coach) — prevents role contamination
- Post-simulation debrief: AI reviews all decisions, identifies strengths/weaknesses, recommends next steps
- Scoring model: weighted sum of per-decision scores + bonus for speed + bonus for no-hints

**Reuse from existing**:
- `WorkspaceSession` pattern (messages JSONField, attempts, best_score)
- `CourseTemplate` category-based behavior
- Hint system (3 graduated levels)
- `GamificationService.award_xp()` triggered on simulation events

**Why core**: AI feedback is what makes this platform unique. Without it, simulations are just interactive stories.

---

#### 1.7 The Simulation Environment / Interface ✅ INCLUDE

**Decision**: Domain-adaptive UI that renders differently based on simulation type:

| Simulation Type | Interface |
|-----------------|-----------|
| Code/Debug | Monaco Editor (reuse CodeSandbox) + terminal + file tree |
| Business/Strategy | Dashboard with metrics + decision panel + timeline |
| Conversation/Soft Skills | Chat interface with AI-powered NPC + context panel |
| Design/UX | Visual workspace + annotation tools + user flow display |
| Data/Analysis | Data table + chart builder + query editor |
| General/Mixed | Narrative panel + choices + environment state display |

**Implementation**:
- `SimulationTemplate.interface_type`: determines which frontend component renders
- Modular component architecture: `SimulationPlayer` loads the appropriate interface plugin
- All interfaces share: top bar (timer, score, phase indicator), side panel (AI coach), bottom bar (actions)
- Code interface reuses existing `CodeSandbox.tsx` component directly

**Why core**: The interface IS the simulation. A business simulation displayed as a chat would feel wrong.

---

### TIER 2: HIGH-IMPACT FEATURES (Include in V1, After Core)

These significantly enhance the experience but the simulation is functional without them.

---

#### 2.1 Time Pressure & Deadline Mechanics ✅ INCLUDE

**Decision**: Optional per-phase time limits with configurable consequences.

**Implementation**:
- `SimulationPhase.time_limit_seconds` (nullable): countdown timer visible in UI
- `SimulationPhase.timeout_action`: `"auto_choose_worst" | "auto_advance" | "penalty_only" | "game_over"`
- Three pressure modes:
  - **Relaxed** (no timer): Beginner-friendly, think as long as you want
  - **Soft pressure** (visible timer, no penalty): Creates urgency without punishment
  - **Hard pressure** (timer + consequences): Real-world simulation of time-critical decisions
- `SimulationTemplate.time_mode` sets the default for all phases

**Why include**: Real decisions happen under time pressure. A cybersecurity incident response simulation without urgency is unrealistic. But making it optional ensures beginners aren't frustrated.

---

#### 2.2 Resource Management ✅ INCLUDE

**Decision**: Simulations can define trackable resources that decisions deplete or replenish.

**Implementation**:
- `SimulationTemplate.resources_config` (JSONField): `[{id, name, name_ar, icon, initial_value, min, max, unit}]`
- Examples: `{id: "budget", name: "Budget", initial_value: 50000, unit: "USD"}`, `{id: "team_morale", name: "Team Morale", initial_value: 80, unit: "%"}`
- Each decision's `consequences` include `resource_changes: [{resource_id, delta}]`
- Resources displayed as a persistent HUD (top bar) throughout the simulation
- When a resource hits min/max: can trigger special phases ("budget depleted" crisis event)
- Domain-specific resource presets: Marketing (budget, time, creative bandwidth), Programming (tech debt, server capacity, sprint points)

**Why include**: Resource constraints force trade-off thinking. "The right answer" changes when you're out of budget or time — that's realistic decision-making.

---

#### 2.3 AI-Driven NPCs (Non-Player Characters) ✅ INCLUDE

**Decision**: AI-powered characters that the learner interacts with conversationally. Characters react dynamically based on learner behavior.

**Implementation**:
- `SimulationPersona` model: `{name, name_ar, role, personality_traits[], communication_style, goals[], emotional_state_initial}`
- AI system prompt per persona: "You are [name], [role]. You respond with [style]. Your current mood is [state]. The learner just [action]."
- Persona emotional state evolves based on learner's approach (polite → cooperative, aggressive → defensive)
- Used for: stakeholder meetings, team management, client negotiations, user interviews, job interviews
- Maximum 3 active personas per simulation phase (AI context window management)

**Domains where NPCs shine**:
- Soft Skills: Manager, direct report, angry customer, cross-functional partner
- Product: CEO, engineer, designer, angry user
- Marketing: Client, agency partner, social media troll
- Business: Investor, board member, competitor, employee

**Why include**: NPCs transform simulations from "choose option A/B/C" into genuine human interaction practice. The AI can role-play realistically in ways static options never can.

---

#### 2.4 Random Events & Injectors ✅ INCLUDE

**Decision**: Mid-simulation surprise events that test adaptability and prevent memorization of "correct paths."

**Implementation**:
- `SimulationEvent` model: `{trigger_condition, probability, phase_target, event_description, impact_on_state}`
- Trigger types: `"after_phase_N" | "when_resource_below_X" | "random_chance" | "after_poor_decision"`
- Events are drawn from a pool — same simulation, different surprises each run
- Examples:
  - Business: "A competitor just launched a similar product at half your price"
  - Cybersecurity: "A new zero-day vulnerability was disclosed affecting your stack"
  - Marketing: "Your spokesperson just made a controversial tweet"
  - Programming: "The CI/CD pipeline is broken and the team can't deploy"
- After event injection: AI regenerates the scenario description to incorporate the new reality

**Why include**: Prevents "gaming" the simulation by memorizing paths. Real work has surprises. Makes re-runs genuinely different.

---

#### 2.5 Multiple Endings ✅ INCLUDE

**Decision**: 3-5 distinct endings per simulation, determined by the cumulative decision quality and resource states.

**Implementation**:
- `SimulationTemplate.endings` (JSONField): `[{id, title, title_ar, description, description_ar, conditions, grade, xp_multiplier}]`
- Conditions are evaluated against final `environment_state` + cumulative score + resources
- Grade mapping: A (excellent), B (good), C (acceptable), D (poor), F (critical failure)
- Each ending has a unique narrative conclusion + specific AI feedback about what led there
- "Replay suggested" flag on lower grades to encourage improvement
- Endings affect XP award: grade A = 100% XP, B = 80%, C = 60%, D = 40%, F = 20%

**Why include**: Multiple endings give simulations replay value and make the "journey matters" promise tangible. Learners are motivated to achieve better endings.

---

### TIER 3: ADVANCED FEATURES (V2 — Post-Launch Enhancement)

These are powerful but add significant complexity. Include in roadmap, build after core proves successful.

---

#### 3.1 Multiplayer / Collaborative Simulations ⏳ DEFER TO V2

**Decision**: Defer. Build the single-player engine first, then add multiplayer as an enhancement.

**Rationale**:
- Requires WebSocket infrastructure (not present in current stack)
- Needs real-time synchronization, matchmaking, role assignment
- Player availability coordination is complex (what if one player goes offline?)
- Single-player already delivers 90% of learning value
- Can be simulated for now: "NPC acts as your teammate" (AI-driven collaboration)

**V2 Plan**:
- Add Django Channels for WebSocket support
- `SimulationRoom` model: shared state, player slots, turn management
- Role-based access: Player A sees different info than Player B
- Async collaboration: don't require simultaneous presence (turns with deadlines)

---

#### 3.2 Adaptive Difficulty ⏳ DEFER TO V2

**Decision**: Defer full adaptive difficulty. Include basic difficulty presets in V1.

**V1 (Simple)**:
- `SimulationTemplate.difficulty`: beginner / intermediate / advanced
- Beginner: more hints available, longer time limits, forgiving scoring, AI coach more proactive
- Advanced: fewer hints, tight deadlines, strict scoring, minimal AI guidance

**V2 (Adaptive)**:
- Real-time difficulty adjustment based on performance within the simulation
- If learner is crushing it: inject harder events, reduce time limits, add constraints
- If learner is struggling: offer more context, simplify next decision, provide AI nudges
- Uses performance history across simulations to set initial difficulty

---

#### 3.3 Simulation Leaderboards ⏳ DEFER TO V2

**Decision**: Defer. The gamification leaderboard already exists — extend it for simulations in V2.

**V2 Plan**:
- Per-simulation leaderboard (fastest time, highest score, fewest hints)
- Domain leaderboard (best simulation scores across all marketing simulations)
- Weekly simulation challenges (compete for best ending)

---

#### 3.4 Undo/Replay System ⏳ DEFER TO V2

**Decision**: Defer full replay. V1 stores decision history for post-simulation review, but no mid-simulation undo.

**Rationale**: Allowing undo undermines the "consequences matter" principle. However, post-completion replay (viewing the decision tree and exploring alternative paths) is valuable.

**V2 Plan**:
- After completion: "Explore what would have happened if..." mode
- Click any past decision → see the alternative branch
- No score/XP impact — purely educational

---

### TIER 4: FEATURES REJECTED OR REDESIGNED

---

#### 4.1 Full Multiplayer Requirement ❌ REFRAMED

**Original idea**: Multiple learners must log in simultaneously and cooperate.

**Problem**: Requires real-time matchmaking, timezone coordination, abandonment handling. Massively complex for a learning platform where users study asynchronously.

**Reframed as**: AI-powered collaborative simulation where AI plays the other roles convincingly. The learner practices collaboration skills against AI personas that react dynamically. Functionally identical learning outcome, zero coordination overhead.

---

#### 4.2 Real-Time Market Simulation Engine ❌ OUT OF SCOPE

**Original idea**: Full market simulation with supply/demand curves, competitor AI agents, real economic modeling.

**Problem**: Building a real economic simulation engine is a separate product. Academic tools like this take years to develop properly.

**Alternative**: Use AI to NARRATE market consequences ("After your price increase, market data shows 12% customer churn") rather than actually simulating economic models. The AI makes it feel real without needing actual simulation math. For data-heavy domains, connect to mock datasets.

---

## Part 2: Technology Stack & Open-Source Foundation

### Core Simulation Engine

| Component | Technology | Rationale |
|-----------|-----------|-----------|
| **State Machine (Frontend)** | **XState v5** | TypeScript-native, React hooks (`@xstate/react`), serializable state, visual debugger, guards/actions/parallel states. Perfect for simulation flow control. |
| **State Machine (Backend)** | **Custom Django engine** | Simple phase-transition logic in Python. Backend validates transitions, frontend visualizes. No need for a heavy backend state machine library — Django models + JSONFields suffice. |
| **AI Orchestration** | **Amazon Bedrock (existing)** | Already integrated. Add new TaskTypes for simulation. Use Nova Lite for quick decisions, upgrade to Nova Pro for complex scenario generation. |
| **Scenario Narratives** | **Amazon Bedrock + structured prompts** | AI generates branching scenarios. Use JSON Schema validation to ensure generated content matches expected structure. |
| **Code Execution** | **Existing Sandbox** | Already supports 10+ languages. Reuse for programming simulations directly. |
| **Real-time Updates** | **Server-Sent Events (SSE)** for V1 | Lighter than WebSockets. Django supports SSE natively. Sufficient for "AI is thinking..." and NPC responses. Upgrade to Django Channels/WebSocket in V2 for multiplayer. |

---

### Frontend Libraries

| Library | Purpose | Why This One |
|---------|---------|--------------|
| **XState v5** (`@xstate/react`) | Simulation state management | Industry standard for complex UI state machines. Serializable, inspectable, TypeScript-native. |
| **Recharts** or **Visx** | Simulation dashboards/metrics | Already likely in the stack for analytics. Renders the "environment metrics" HUD. |
| **Framer Motion** (existing) | Transitions, animations | Already used in CoursePlayer. Animate phase transitions, decision reveals, consequence displays. |
| **Monaco Editor** (existing) | Code simulations | Already integrated via CodeSandbox. Reuse for programming/debug simulations. |
| **React Flow** | Decision tree visualization | For post-simulation review: shows the branching paths the learner took. MIT license, React-native, TypeScript. |
| **Zustand** or **React Query** (existing) | Server state | Continue using React Query for API data, add Zustand for complex local simulation state if XState alone isn't sufficient. |
| **react-countdown-circle-timer** | Time pressure display | Lightweight, animated countdown. Visual urgency without building custom timer UI. |

---

### Backend Libraries

| Library | Purpose | Why This One |
|---------|---------|--------------|
| **Django REST Framework** (existing) | API layer | Continue using for all simulation endpoints. |
| **Celery** (add if not present) | Async AI generation | Simulation scenario generation can be slow. Offload to background tasks. Return progress via polling or SSE. |
| **django-lifecycle** or signals | Event-driven triggers | Fire gamification events, notifications, Masar alerts on simulation state changes. |
| **jsonschema** | Validate simulation templates | Ensure AI-generated simulation structures match expected schema before database insertion. |
| **boto3** (existing) | Bedrock AI calls | Continue using for all AI interactions. |

---

### Domain-Specific Open-Source Tools to Leverage

#### Programming Simulations

| Tool | Use Case | Integration Approach |
|------|----------|---------------------|
| **Existing CodeSandbox** | Code execution within simulations | Direct reuse — embed as simulation interface component |
| **Tree-sitter** (WASM) | Code analysis for debugging simulations | Parse learner's code to check for specific patterns/bugs without executing |
| **Monaco Editor** (existing) | Multi-file editing | Already integrated. Extend for "find the bug" scenarios with multiple files |

#### Cybersecurity Simulations

| Tool | Use Case | Integration Approach |
|------|----------|---------------------|
| **Custom scenario engine** | Incident response, threat analysis | AI narrates the scenario + learner makes containment decisions. No need for actual network simulation — AI simulates system state. |
| **OWASP WebGoat concepts** | Web vulnerability identification | Adapt the teaching approach (show vulnerable code, ask learner to identify/fix) as Action cards within simulation |

#### Data/AI Simulations

| Tool | Use Case | Integration Approach |
|------|----------|---------------------|
| **Observable Plot** or **Recharts** | Data visualization exercises | Learner builds visualizations from provided datasets |
| **SQL.js** (SQLite in browser) | SQL query simulations | Run SQL queries client-side against in-memory databases |
| **Danfo.js** | DataFrame operations in browser | Pandas-like data manipulation for data analysis simulations |

#### Business/Marketing Simulations

| Tool | Use Case | Integration Approach |
|------|----------|---------------------|
| **AI-narrated scenarios** | Strategy decisions | No existing open-source business simulator is good enough. AI-generated scenarios with metric dashboards (Recharts) provide better, more flexible simulations than any existing tool. |

#### Soft Skills / Communication Simulations

| Tool | Use Case | Integration Approach |
|------|----------|---------------------|
| **AI NPC system** (custom) | Conversation practice | Build on existing Masar AI infrastructure. AI plays personas (manager, client, team member). No good open-source alternative matches what Bedrock + custom prompts can do. |

---

### Key Architectural Decision: AI-First vs. Engine-First

**Decision**: **AI-First Architecture**

Most educational simulation platforms fail because they try to build complex simulation engines (economic models, network simulators, physics engines). This approach is:
- Expensive to build
- Brittle (only works for one domain)
- Impossible to maintain across 10+ domains
- Produces scripted, predictable experiences

**Our approach**: The AI IS the simulation engine.

Instead of coding complex business logic for each domain, we:
1. Define the scenario structure (template + phases + resources)
2. Let AI generate dynamic narrative responses to learner decisions
3. Let AI evaluate decision quality against rubrics
4. Let AI play NPCs with consistent personalities
5. Let AI adapt difficulty and inject events

The backend stores STATE, not LOGIC. Logic lives in AI prompts.

**This means**:
- Adding a new domain = writing new AI prompts + defining domain resources (no code changes)
- Updating simulation quality = improving prompts (no deploys needed if prompts are in DB)
- Each simulation run is unique (AI generates different narrative responses)
- 10x faster to create new simulations than hardcoded approaches

**The only domain where code execution matters**: Programming/Cybersecurity (where the sandbox validates actual code). Everything else is AI-evaluated.

---

## Part 3: Refined Data Model (Updated from Architecture Plan)

Based on codebase analysis, here's the refined model that integrates cleanly with existing infrastructure:

```python
# New Django app: api/simulations/

class SimulationTemplate(models.Model):
    """Blueprint for a simulation experience."""
    
    # Identity
    title = models.CharField(max_length=255)
    title_ar = models.CharField(max_length=255, blank=True)
    slug = models.SlugField(unique=True)
    description = models.TextField()
    description_ar = models.TextField(blank=True)
    thumbnail = models.ImageField(upload_to='simulations/thumbnails/', null=True)
    
    # Classification
    domain = models.ForeignKey('courses.Domain', on_delete=models.SET_NULL, null=True)
    category = models.ForeignKey('courses.CourseCategory', on_delete=models.SET_NULL, null=True)
    difficulty = models.CharField(max_length=20, choices=[
        ('beginner', 'Beginner'), ('intermediate', 'Intermediate'), ('advanced', 'Advanced')
    ])
    experience_type = models.CharField(max_length=30, choices=[
        ('scenario', 'Decision Scenario'),
        ('debug', 'Debug Challenge'),
        ('incident', 'Incident Response'),
        ('negotiation', 'Negotiation/Conversation'),
        ('campaign', 'Campaign Builder'),
        ('case_study', 'Case Study'),
        ('audit', 'Audit/Review'),
        ('build', 'Build/Create'),
    ])
    
    # Simulation Configuration
    interface_type = models.CharField(max_length=20, choices=[
        ('narrative', 'Narrative + Choices'),
        ('dashboard', 'Metrics Dashboard'),
        ('code', 'Code Editor'),
        ('conversation', 'Chat/Conversation'),
        ('data', 'Data Explorer'),
        ('mixed', 'Multi-Panel'),
    ])
    
    # World Setup
    scenario_context = models.JSONField(help_text="Initial world state description")
    learner_role = models.JSONField(help_text="{title, responsibilities, constraints, authority}")
    resources_config = models.JSONField(default=list, help_text="Trackable resources [{id, name, initial, min, max, unit}]")
    personas = models.JSONField(default=list, help_text="NPC personas [{name, role, personality, style}]")
    
    # Endings
    endings = models.JSONField(default=list, help_text="Possible endings [{id, title, conditions, grade, narrative}]")
    
    # Events/Injectors
    random_events = models.JSONField(default=list, help_text="[{trigger, probability, description, impact}]")
    
    # Time & Scoring
    time_mode = models.CharField(max_length=15, choices=[
        ('relaxed', 'No Time Pressure'),
        ('soft', 'Visible Timer, No Penalty'),
        ('hard', 'Timer + Consequences'),
    ], default='relaxed')
    max_score = models.IntegerField(default=100)
    passing_score = models.IntegerField(default=60)
    
    # XP & Gamification
    xp_reward = models.IntegerField(default=100)
    
    # Course Integration
    course = models.ForeignKey('courses.Course', on_delete=models.SET_NULL, null=True, blank=True,
                              related_name='simulations')
    module = models.ForeignKey('courses.CourseModule', on_delete=models.SET_NULL, null=True, blank=True)
    is_capstone = models.BooleanField(default=False)
    
    # AI Configuration
    ai_config = models.JSONField(default=dict, help_text="""
        {environment_prompt, evaluator_prompt, coach_prompt, 
         evaluation_rubric: [{criterion, weight, description}],
         feedback_style, difficulty_modifiers}
    """)
    
    # Metadata
    estimated_minutes = models.IntegerField(default=30)
    total_phases = models.IntegerField(default=5)
    is_active = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Stats (cached)
    completion_count = models.IntegerField(default=0)
    average_score = models.FloatField(default=0)
    average_time_minutes = models.FloatField(default=0)


class SimulationPhase(models.Model):
    """A single step/stage within a simulation."""
    
    template = models.ForeignKey(SimulationTemplate, on_delete=models.CASCADE, related_name='phases')
    
    # Identity
    phase_id = models.CharField(max_length=20, help_text="Short ID like 'p1', 'p2a', 'p2b'")
    title = models.CharField(max_length=255)
    title_ar = models.CharField(max_length=255, blank=True)
    
    # Content
    context_prompt = models.TextField(help_text="AI prompt to generate this phase's narrative")
    context_prompt_ar = models.TextField(blank=True)
    environment_description = models.TextField(help_text="What the world looks like at this point")
    environment_description_ar = models.TextField(blank=True)
    
    # Input Mode
    input_mode = models.CharField(max_length=15, choices=[
        ('choices', 'Structured Choices'),
        ('open_ended', 'Free-form Input'),
        ('code', 'Code Submission'),
        ('hybrid', 'Choices + Custom Option'),
    ])
    available_actions = models.JSONField(default=list, help_text="For choices mode: [{id, label, label_ar, description, hidden_consequences}]")
    evaluation_criteria = models.JSONField(default=list, help_text="For open_ended: [{criterion, weight, description}]")
    
    # Flow Control
    transitions = models.JSONField(default=dict, help_text="{action_id: next_phase_id} or {default: next_phase_id}")
    is_terminal = models.BooleanField(default=False, help_text="True if this phase ends the simulation")
    
    # Time
    time_limit_seconds = models.IntegerField(null=True, blank=True)
    timeout_action = models.CharField(max_length=20, default='penalty_only', choices=[
        ('auto_worst', 'Auto-select worst option'),
        ('auto_advance', 'Advance with no score'),
        ('penalty_only', 'Score penalty only'),
        ('game_over', 'End simulation'),
    ])
    
    # Scoring
    max_phase_score = models.IntegerField(default=20)
    
    # Ordering
    order = models.IntegerField(default=0)
    
    class Meta:
        unique_together = ['template', 'phase_id']
        ordering = ['order']


class SimulationSession(models.Model):
    """A user's active or completed simulation run."""
    
    user = models.ForeignKey('auth.User', on_delete=models.CASCADE, related_name='simulation_sessions')
    template = models.ForeignKey(SimulationTemplate, on_delete=models.CASCADE)
    
    # State
    current_phase = models.ForeignKey(SimulationPhase, on_delete=models.SET_NULL, null=True)
    environment_state = models.JSONField(default=dict, help_text="Current world state (mutated by decisions)")
    resources_state = models.JSONField(default=dict, help_text="Current resource values")
    decision_history = models.JSONField(default=list, help_text="[{phase_id, decision, score, feedback, timestamp}]")
    
    # AI Context
    ai_messages = models.JSONField(default=list, help_text="Coach conversation history")
    active_events = models.JSONField(default=list, help_text="Random events that have been triggered")
    
    # Scoring
    current_score = models.IntegerField(default=0)
    decisions_made = models.IntegerField(default=0)
    hints_used = models.IntegerField(default=0)
    
    # Status
    status = models.CharField(max_length=20, choices=[
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('abandoned', 'Abandoned'),
        ('timed_out', 'Timed Out'),
    ], default='in_progress')
    
    # Timing
    started_at = models.DateTimeField(auto_now_add=True)
    last_activity_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True)
    total_time_seconds = models.IntegerField(default=0)
    
    # Result
    ending_achieved = models.CharField(max_length=50, blank=True)
    final_grade = models.CharField(max_length=2, blank=True)
    
    # Attempt tracking
    attempt_number = models.IntegerField(default=1)
    
    class Meta:
        ordering = ['-started_at']


class SimulationResult(models.Model):
    """Final analysis of a completed simulation run."""
    
    session = models.OneToOneField(SimulationSession, on_delete=models.CASCADE, related_name='result')
    user = models.ForeignKey('auth.User', on_delete=models.CASCADE)
    template = models.ForeignKey(SimulationTemplate, on_delete=models.CASCADE)
    
    # Scores
    final_score = models.IntegerField()
    final_grade = models.CharField(max_length=2)  # A, B, C, D, F
    score_breakdown = models.JSONField(help_text="Per-phase scores and reasoning")
    
    # AI Analysis
    strengths = models.JSONField(default=list)
    weaknesses = models.JSONField(default=list)
    recommendations = models.JSONField(default=list)
    decision_patterns = models.JSONField(default=dict, help_text="AI analysis of decision-making style")
    
    # Performance Metrics
    time_spent_seconds = models.IntegerField()
    phases_completed = models.IntegerField()
    hints_used = models.IntegerField()
    optimal_decisions = models.IntegerField()
    total_decisions = models.IntegerField()
    
    # Gamification
    xp_awarded = models.IntegerField(default=0)
    badges_earned = models.JSONField(default=list)
    
    # Timestamps
    completed_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-completed_at']
```

---

## Part 4: Integration with Existing Systems (Detailed)

### 4.1 Gamification Integration

```python
# Add to GamificationService.XP_REWARDS:
XP_REWARDS = {
    # ... existing ...
    "simulation_decision_good": 15,
    "simulation_decision_excellent": 25,
    "simulation_phase_complete": 20,
    "simulation_complete": 100,
    "simulation_perfect_score": 200,  # 90%+
    "simulation_speed_bonus": 50,     # under target time
    "simulation_no_hints": 30,        # completed without hints
}

# New badge criteria_types:
# 'simulations_completed' - complete N simulations
# 'simulation_perfect' - score 90%+ on N simulations
# 'simulation_domains' - complete simulations in N different domains
# 'simulation_streak' - complete simulations on N consecutive days
```

### 4.2 AI Service Integration

```python
# Add to TaskType enum in ai_service.py:
class TaskType(Enum):
    # ... existing ...
    SIMULATION_NARRATE = "simulation_narrate"      # Generate phase narrative
    SIMULATION_EVALUATE = "simulation_evaluate"    # Score a decision
    SIMULATION_COACH = "simulation_coach"          # Help learner when stuck
    SIMULATION_NPC = "simulation_npc"              # NPC conversation response
    SIMULATION_DEBRIEF = "simulation_debrief"      # End-of-simulation analysis
    SIMULATION_GENERATE = "simulation_generate"    # Generate simulation templates

# Model routing:
# SIMULATION_NARRATE -> Nova Lite (fast, cheap, good enough for narrative)
# SIMULATION_EVALUATE -> Nova Lite (structured scoring)
# SIMULATION_NPC -> Nova Lite (conversational)
# SIMULATION_COACH -> Nova Lite (guided hints)
# SIMULATION_DEBRIEF -> Nova Pro or Llama (needs deeper analysis)
# SIMULATION_GENERATE -> Nova Pro (complex structure generation)
```

### 4.3 Masar Coach Integration

```python
# In ai_coach views, detect simulation-related requests:
# If user asks "I'm stuck in the cybersecurity simulation":
#   1. Load their SimulationSession
#   2. Inject current simulation state into coach context
#   3. Coach provides domain-appropriate guidance without solving

# Post-simulation debrief:
# Masar automatically offers debrief after simulation completion
# Uses SimulationResult to discuss strengths/weaknesses
# Recommends next simulation or course based on gaps identified
```

### 4.4 Course Integration

```python
# In CourseModule model (existing), add:
simulation = models.ForeignKey(
    'simulations.SimulationTemplate', 
    null=True, blank=True, on_delete=models.SET_NULL
)

# In Course model (existing), add:
capstone_simulation = models.ForeignKey(
    'simulations.SimulationTemplate',
    null=True, blank=True, on_delete=models.SET_NULL,
    related_name='capstone_for_courses'
)

# Frontend CoursePlayer detects simulation modules:
# If module.simulation exists → render "Enter Simulation" button instead of cards
# On simulation completion → mark module complete, advance course progress
```

### 4.5 Certificate Integration

```python
# Certificate issuance condition updated:
# If course.capstone_simulation exists:
#   Certificate requires BOTH card completion AND simulation passing_score
# Simulation score included in certificate metadata
```

### 4.6 Bundle & Roadmap Integration

```python
# CourseBundle.simulations = M2M(SimulationTemplate)
# RoadmapMilestone.simulation = FK(SimulationTemplate, null=True)
```

---

## Part 5: API Endpoint Design

```
# Simulation Discovery
GET  /api/v1/simulations/                     # List available simulations (filtered by domain, difficulty)
GET  /api/v1/simulations/<slug>/              # Simulation detail (template info)
GET  /api/v1/simulations/featured/            # Featured simulations for homepage

# Simulation Gameplay
POST /api/v1/simulations/<slug>/start/        # Start new session (returns initial phase)
GET  /api/v1/simulations/sessions/<id>/       # Get current session state
POST /api/v1/simulations/sessions/<id>/decide/  # Submit decision for current phase
POST /api/v1/simulations/sessions/<id>/coach/   # Ask AI coach for help
POST /api/v1/simulations/sessions/<id>/abandon/ # Abandon current run

# NPC Interaction
POST /api/v1/simulations/sessions/<id>/npc/<persona_id>/chat/  # Talk to NPC

# Results
GET  /api/v1/simulations/sessions/<id>/result/   # Get completed session result
GET  /api/v1/simulations/my-results/             # User's simulation history

# Admin / Generation
POST /api/v1/simulations/generate/               # AI-generate a simulation template (admin)
POST /api/v1/simulations/<slug>/publish/         # Publish simulation (admin)
```

---

## Part 6: Frontend Component Architecture

```
src/
├── pages/
│   ├── Simulations.tsx              # Discovery/listing page (/simulations)
│   ├── SimulationDetail.tsx         # Pre-start info page
│   └── SimulationPlayer.tsx         # The main simulation experience
│
├── components/simulation/
│   ├── SimulationEngine.tsx         # XState machine controller
│   ├── PhaseRenderer.tsx            # Routes to correct interface type
│   │
│   ├── interfaces/                  # Domain-specific UIs
│   │   ├── NarrativeInterface.tsx   # Story + choices (default)
│   │   ├── DashboardInterface.tsx   # Metrics + decisions (business)
│   │   ├── CodeInterface.tsx        # Monaco + terminal (programming)
│   │   ├── ConversationInterface.tsx # Chat with NPC (soft skills)
│   │   ├── DataInterface.tsx        # Tables + charts (data/AI)
│   │   └── MixedInterface.tsx       # Multi-panel (complex scenarios)
│   │
│   ├── shared/                      # Shared across all interfaces
│   │   ├── ResourceHUD.tsx          # Top bar with resource meters
│   │   ├── PhaseTimeline.tsx        # Progress indicator
│   │   ├── DecisionPanel.tsx        # Choice buttons / text input
│   │   ├── ConsequenceDisplay.tsx   # Animated feedback after decision
│   │   ├── CountdownTimer.tsx       # Time pressure display
│   │   ├── ScoreIndicator.tsx       # Running score badge
│   │   └── CoachPanel.tsx           # Side panel AI coach (reuses AIWorkspace pattern)
│   │
│   ├── npc/
│   │   ├── NPCAvatar.tsx            # Character display
│   │   ├── NPCChat.tsx              # Conversation with AI persona
│   │   └── NPCEmotionIndicator.tsx  # Mood/reaction display
│   │
│   └── results/
│       ├── SimulationDebrief.tsx     # End screen with scores
│       ├── DecisionReview.tsx        # Review past decisions
│       └── PathVisualization.tsx     # React Flow graph of decisions taken
```

---

## Part 7: Bilingual (EN/AR) Strategy

All simulation content is bilingual from day one:

- `SimulationTemplate`: title/title_ar, description/description_ar, scenario_context stores `{en: "...", ar: "..."}`
- `SimulationPhase`: title/title_ar, context_prompt/context_prompt_ar, available_actions have label/label_ar
- AI responses: System prompts instruct AI to respond in the user's preferred language (from UserProfile.language)
- UI: All interface components use `react-i18next` (existing) with new simulation namespace
- RTL: Dashboard/interface layouts flip correctly (already supported by existing Tailwind RTL setup)

---

## Part 8: Summary of Decisions

| Feature | Decision | Tier | Rationale |
|---------|----------|------|-----------|
| Real-world scenarios | ✅ Include | Core | Foundation of simulation identity |
| Role assignment | ✅ Include | Core | Creates immersion and accountability |
| Decision making (structured + open) | ✅ Include | Core | The interaction model |
| Branching state machine (XState) | ✅ Include | Core | Enables meaningful choices |
| Consequences & feedback | ✅ Include | Core | Makes decisions feel impactful |
| AI assessment & coaching | ✅ Include | Core | Platform differentiator |
| Domain-adaptive interface | ✅ Include | Core | Different domains need different UIs |
| Time pressure | ✅ Include | High-impact | Realism without frustration (optional) |
| Resource management | ✅ Include | High-impact | Forces trade-off thinking |
| AI NPCs | ✅ Include | High-impact | Transforms interaction quality |
| Random events | ✅ Include | High-impact | Prevents memorization, adds realism |
| Multiple endings | ✅ Include | High-impact | Replay value, motivation |
| Multiplayer | ⏳ Defer V2 | Advanced | Needs WebSocket infrastructure |
| Adaptive difficulty | ⏳ Defer V2 | Advanced | Complex; basic presets suffice for V1 |
| Leaderboards | ⏳ Defer V2 | Advanced | Existing leaderboard extendable later |
| Undo/Replay | ⏳ Defer V2 | Advanced | Post-completion review in V2 |
| Full market simulation | ❌ Rejected | N/A | AI narration achieves same effect, 100x cheaper |
| Real-time multiplayer | ❌ Reframed | N/A | AI NPCs simulate collaboration effectively |

---

## Part 9: Implementation Priority

**Phase 1 — Engine + One Domain** (4-6 weeks)
1. Backend: SimulationTemplate, SimulationPhase, SimulationSession, SimulationResult models
2. Backend: Core API endpoints (start, decide, coach, result)
3. Backend: AI integration (narrate, evaluate, coach TaskTypes)
4. Frontend: SimulationPlayer + NarrativeInterface (default)
5. Frontend: XState engine, ResourceHUD, PhaseTimeline, DecisionPanel
6. First simulation: Business scenario (most universally understandable)
7. Gamification: XP awarding on simulation events

**Phase 2 — Multi-Domain + Advanced Features** (4-6 weeks)
1. Additional interfaces: CodeInterface, ConversationInterface, DashboardInterface
2. AI NPC system
3. Random events engine
4. Multiple endings
5. Time pressure mechanics
6. Course/Module integration
7. Simulations for: Programming, Cybersecurity, Marketing, Soft Skills

**Phase 3 — Polish + Remaining Domains** (3-4 weeks)
1. DataInterface, MixedInterface
2. Remaining domains: AI/ML, UI/UX, Product, Entrepreneurship
3. AI simulation generation pipeline
4. Certificate integration
5. Bundle/Roadmap integration
6. Post-simulation debrief with Masar
7. Performance optimization

**Phase 4 — V2 Enhancements** (future)
1. Adaptive difficulty
2. Multiplayer (Django Channels)
3. Simulation leaderboards
4. Undo/Replay mode
5. User-created simulations

---

## Awaiting Your Review

This document covers:
1. ✅ Every proposed feature analyzed with clear include/defer/reject decisions
2. ✅ Technology stack with specific libraries and rationale
3. ✅ Refined data model that integrates with existing codebase
4. ✅ Integration strategy with all existing systems (detailed code-level)
5. ✅ API endpoint design
6. ✅ Frontend component architecture
7. ✅ Bilingual strategy
8. ✅ Implementation phases with timeline

**No implementation will begin until you approve this plan.**

Questions for you:
1. Do you agree with the AI-First architecture (AI generates narratives/evaluations rather than hardcoded simulation logic)?
2. Are you comfortable with the Tier 2 features (time pressure, NPCs, events, multiple endings) being in V1 after core?
3. Do you agree with deferring multiplayer to V2?
4. Is the implementation timeline (Phase 1: 4-6 weeks) aligned with your expectations?
5. Any features you want moved between tiers?

---

## Part 10: Open-Source Tools Research (Comprehensive)

Based on deep research across all domains, here are the specific tools recommended for integration, organized by function.

### 10.1 State Machine & Branching Logic

| Tool | Stars | License | Role in Our Platform |
|------|-------|---------|---------------------|
| **XState v5** | 25k+ | MIT | Frontend simulation state management. TypeScript-native, React hooks, serializable state, visual debugger. THE core engine for simulation flow. |
| **React Flow** | 20k+ | MIT | Post-simulation decision tree visualization. Shows learners the paths they took vs alternatives. |

**Decision**: XState for runtime, React Flow for review/visualization. No backend state machine library needed — Django models + JSONFields handle state persistence.

---

### 10.2 AI Evaluation & Feedback

| Tool | Stars | License | Role |
|------|-------|---------|------|
| **Paper Instruments Rubric** | 71 | MIT | Lightweight rubric-based LLM evaluation. Multi-dimensional weighted scoring. Perfect for grading simulation decisions. |
| **Instructor** | 13.6k | MIT | Structured output validation from LLMs via Pydantic. Ensures AI evaluation results conform to expected schema. |
| **DeepEval** | 17k | MIT | 50+ pre-built evaluation metrics. Backup for complex evaluations. |
| **Langfuse** | 31.6k | MIT | LLM observability + evaluation tracking. Monitor AI quality over time. |

**Decision**: 
- **Phase 1**: Use existing Bedrock integration + custom evaluation prompts (simplest, already working)
- **Phase 2**: Add `paper-instruments/rubric` for structured multi-criteria scoring
- **Phase 3**: Add Langfuse for monitoring evaluation quality at scale

**Rationale**: Your platform already has a working AI evaluation engine (WorkspaceSession + CourseTemplate). Building on that foundation with rubric-based prompts is faster than integrating a new evaluation framework. The existing `evaluation_criteria` JSONField pattern extends naturally to simulations.

---

### 10.3 Code Execution (Programming Simulations)

| Tool | Role |
|------|------|
| **Existing CodeSandbox** | Already supports Python, JS, TS, Java, C, C++, Go, Rust, Bash, SQL. Direct reuse. |
| **Pyodide** (14.7k stars, MPL 2.0) | CPython in WebAssembly — run Python in browser without backend calls. For data science simulations where learners manipulate DataFrames client-side. |
| **SQL.js** | SQLite compiled to WebAssembly. Run SQL queries client-side for data analysis simulations. |
| **Danfo.js** | Pandas-like DataFrame library for JavaScript. Client-side data manipulation. |

**Decision**:
- **Programming/Debug simulations**: Reuse existing sandbox (backend execution)
- **Data Analysis simulations**: Add Pyodide + SQL.js for client-side execution (faster feedback loop, no server round-trip)
- **Both can coexist**: Backend sandbox for graded submissions, client-side for exploration

---

### 10.4 Cybersecurity Simulations

| Tool | Stars | License | Potential Use |
|------|-------|---------|--------------|
| **CTFd** | 6.8k | Apache 2.0 | CTF platform with challenge management, scoring, hints |
| **OWASP Juice Shop** | 13.5k | MIT | Vulnerable web app for web security training |
| **Vulhub** | 21k | MIT | 200+ pre-built vulnerable Docker environments |

**Decision**: **AI-narrated approach, NOT infrastructure-heavy approach.**

**Rationale**: Deploying vulnerable Docker containers per-student is expensive, complex, and creates security risks on your shared hosting. Instead:
- For **incident response**: AI narrates the scenario ("Your SIEM shows unusual outbound traffic on port 4444..."), learner makes containment decisions. No actual infrastructure needed.
- For **code security**: Show vulnerable code snippets in Monaco Editor (existing), learner identifies/fixes the vulnerability. Sandbox validates the fix.
- For **network defense**: Simulated log data + dashboard metrics (Recharts). Learner analyzes patterns and decides response.

**Future (V3)**: If demand justifies it, integrate CTFd for competitive cybersecurity challenges as a separate feature.

---

### 10.5 Business & Marketing Simulations

| Tool | Stars | License | Potential Use |
|------|-------|---------|--------------|
| **Mesa** | 3.7k | Apache 2.0 | Agent-based modeling (market dynamics, competitor behavior) |
| **Google OR-Tools** | 13.8k | Apache 2.0 | Resource optimization (scheduling, allocation) |
| **PyMC-Marketing** | 9.7k | Apache 2.0 | Bayesian marketing mix modeling |

**Decision**: **AI-narrated approach for V1, consider Mesa for V2.**

**Rationale**: 
- Business simulations don't need mathematical simulation engines. A learner making a pricing decision doesn't need a supply/demand curve calculator — they need AI to tell them "After your 20% price increase, customer support tickets increased 300% and your NPS dropped from 45 to 12."
- AI narration is MORE realistic than mathematical models because real business outcomes are contextual and unpredictable.
- Mesa (agent-based modeling) could enhance V2 simulations by generating more nuanced market behavior behind the scenes, with AI narrating the results.

---

### 10.6 Data Science & AI Simulations

| Tool | Stars | License | Role |
|------|-------|---------|------|
| **Pyodide** | 14.7k | MPL 2.0 | Run pandas, numpy, scikit-learn IN THE BROWSER. No backend needed for exploration. |
| **Apache Superset** | 73.9k | Apache 2.0 | Embeddable dashboards for data visualization exercises. Could serve as the "environment" for data simulations. |
| **SHAP** | 25.6k | MIT | Model explainability. Generate SHAP plots for learners to interpret. |
| **MLflow** | 27.1k | Apache 2.0 | Experiment tracking for ML simulation exercises. |

**Decision**:
- **Data Analysis simulations**: Pyodide (browser Python) + mock datasets. Learner writes pandas/SQL to analyze data, AI evaluates their approach.
- **ML/AI simulations**: Pre-trained models + SHAP visualizations. Learner interprets model behavior, makes decisions about bias/fairness/deployment.
- **Dashboard simulations**: Recharts (already in stack potential) for custom metrics. Simpler than Superset, more integrated.

---

### 10.7 Soft Skills & Conversation Simulations

| Tool | Stars | License | Potential Use |
|------|-------|---------|--------------|
| **Botpress** | 14.8k | MIT | Chatbot platform with structured conversation flows |
| **Rasa** | 21.3k | Apache 2.0 | Conversational AI framework (maintenance mode) |
| **Lobbyee** | Early | — | AI voice conversation simulator for hospitality training |

**Decision**: **Custom AI NPC system using existing Bedrock integration.**

**Rationale**:
- Botpress/Rasa are chatbot frameworks designed for customer service bots, not educational role-play.
- Your existing Masar AI infrastructure already handles conversational AI perfectly.
- The NPC system is just: different system prompt + persona configuration + emotion state tracking.
- No external dependency needed. The existing `AIService._call_api()` + a `SimulationPersona` model gives you everything.

**Implementation**: 
```
System prompt: "You are {persona.name}, {persona.role}. 
Your personality: {persona.traits}. 
Your current emotional state: {dynamic_state}.
The learner just: {last_action}.
Respond in character. Do NOT break character."
```

---

### 10.8 Visualization & Dashboard Simulation

| Tool | Stars | License | Role |
|------|-------|---------|------|
| **Recharts** | 23k+ | MIT | React charts for simulation metric dashboards |
| **Visx** (Airbnb) | 18k+ | MIT | Low-level D3 + React for custom visualizations |
| **React Flow** | 20k+ | MIT | Decision tree visualization (post-simulation review) |
| **react-countdown-circle-timer** | 1k+ | MIT | Animated countdown for time pressure |

**Decision**: Recharts for metric HUDs (simple, well-documented), React Flow for decision path review, react-countdown-circle-timer for time pressure UI.

---

### 10.9 Real-Time Communication

| Tool | Stars | License | Role |
|------|-------|---------|------|
| **Server-Sent Events (native)** | — | — | V1: one-way server→client for "AI is thinking" and NPC responses |
| **Django Channels** | 6k+ | BSD | V2: WebSocket for multiplayer simulations |
| **Yjs** | 14k+ | MIT | V2: CRDT-based real-time collaboration |

**Decision**: SSE for V1 (sufficient for AI streaming responses), Django Channels + Yjs for V2 multiplayer.

---

### 10.10 Summary: What We Build vs. What We Reuse

| Component | Approach |
|-----------|----------|
| **State machine engine** | XState (reuse) + custom Django validation |
| **AI evaluation** | Existing Bedrock integration (reuse) + rubric prompts (build) |
| **Code execution** | Existing Sandbox (reuse) |
| **Data exploration** | Pyodide + SQL.js (integrate) |
| **NPC conversations** | Existing AI service (reuse) + persona config (build) |
| **Metric dashboards** | Recharts (integrate) |
| **Decision visualization** | React Flow (integrate) |
| **Time pressure UI** | react-countdown-circle-timer (integrate) |
| **Gamification** | Existing GamificationService (reuse) + new XP sources (build) |
| **Certificates** | Existing CertificateService (reuse) + simulation criteria (build) |
| **Notifications** | Existing notification system (reuse) |

**The philosophy**: Reuse 70% of existing infrastructure. The simulation system is primarily a NEW CONTENT TYPE + NEW UI, not a new technology stack. The AI, gamification, certificates, and notifications systems are already excellent — they just need new event sources.
