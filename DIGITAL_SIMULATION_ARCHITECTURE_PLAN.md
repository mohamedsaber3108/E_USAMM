# Digital Simulation System — Final Architecture Plan

---

## 1. Platform Audit Summary

### Current Architecture Overview

E-USAM is a **card-based gamified learning platform** with the following core systems:

| System | Purpose | Key Models |
|--------|---------|------------|
| **Courses** | Card-based learning (5 card types: knowledge, quiz, action, discussion, power) | Course → Module → Lesson → Card |
| **AI Coach (Masar)** | Career coaching, course tutoring, personalized recommendations | CoachSession, TutorSession, AIInsight |
| **AI Workspace** | Per-card AI tutor with evaluation, hints, and scoring | WorkspaceSession, CourseTemplate |
| **Sandbox** | Code execution (Python, JS, TS, Java, C, C++, Go, Rust, Bash, SQL) | Endpoint only, no models |
| **Gamification** | XP, levels (1-10), badges (5 rarities), streaks, challenges, weekly goals | Badge, XPTransaction, DailyStreak, Challenge |
| **Careers** | Career goals with multi-stage roadmaps and milestone tracking | CareerGoal → Roadmap → RoadmapStage → RoadmapMilestone |
| **Bundles** | Curated course collections (official + user-specific) | CourseBundle (M2M to Course) |
| **Certificates** | Auto-generated on course completion with PDF, verification, sharing | Certificate, CertificateTemplate |
| **Onboarding** | AI-driven quiz → personalized learning path generation | OnboardingQuiz, LearningPath |
| **Analytics** | User activity tracking, course performance, platform metrics | UserActivity, CourseAnalytics, UserLearningStats |
| **Notifications** | Multi-channel (in-app, email, push) with preference management | Notification, NotificationPreference |
| **Translation** | AI-powered EN↔AR translation pipeline | TranslationJob, TranslationGlossary |
| **Marketing** | Brand assets, landing page content, testimonials | BrandAsset, LandingPageContent, Testimonial |

### Current Learning Content Structure

```
Domain
 └── CourseCategory (hierarchical: parent/child)
      └── Course
           └── CourseModule (ordered sections)
                └── Lesson (within modules)
           └── Card (flat list per course, ordered)
                ├── Knowledge (read + understand)
                ├── Quiz (multiple choice)
                ├── Action (code execution OR text submission)
                ├── Discussion (reflection)
                └── Power (special game mechanics)
```

### Key Architectural Strengths

1. **Card as atomic unit** — All content is cards. Simple, composable, trackable.
2. **AI Workspace already exists** — Per-card AI evaluation with scoring, hints, and context-awareness.
3. **CourseTemplate already has domain-aware prompts** — Categories: technical, non_technical, marketing, business, design, soft_skills.
4. **JSON-flexible card details** — Each card type stores its own structure in `details` (JSONField).
5. **Sandbox already exists** — Full code execution backend for 10+ languages.
6. **XP/Badge/Challenge system is mature** — Ready to reward simulation activities.

### Key Architectural Gaps

1. **No multi-step task orchestration** — Cards are single interactions, not multi-phase scenarios.
2. **No state machines** — No way to model branching paths, consequences, or evolving scenarios.
3. **No role-play or persona-based interaction** — AI workspace is tutoring-only, not simulation.
4. **No environment modeling** — No concept of a simulated business, system, dataset, or org.
5. **No collaborative/competitive scenarios** — All learning is solo.
6. **No time-pressure or resource constraints** — Missing for realistic business/tech simulations.

---

## 2. Architecture Options Evaluated

### Option A: Simulation as a New Card Type

**Concept**: Add a 6th card type `simulation` alongside knowledge/quiz/action/discussion/power.

**Pros**: Minimal schema changes, fits existing CoursePlayer UI, simple progression tracking.

**Cons**: Cards are atomic/short interactions. Simulations need multi-step state, branching, persistence across sessions. Forcing a rich simulation into a single card creates a broken UX. Simulation depth is fundamentally incompatible with the card paradigm (flip → do → done).

**Verdict**: ❌ REJECTED. Too constraining. A simulation is not a card — it's a *journey*.

---

### Option B: Simulation as a Course Stage (Post-Course)

**Concept**: After completing all cards, unlock a "Simulation Stage" as the capstone experience.

**Pros**: Clear progression (learn theory → practice simulation), natural integration point, encourages course completion.

**Cons**: Limits simulation to only post-course, can't embed mid-course. What about standalone simulations not tied to a specific course? What about cross-domain simulations (a marketing+analytics scenario)?

**Verdict**: ⚠️ PARTIALLY VIABLE. Good as one integration point, but not the sole architecture.

---

### Option C: Extend the Existing Sandbox

**Concept**: Evolve the code sandbox into a general-purpose simulation environment.

**Pros**: Reuses existing infrastructure, natural for programming simulations.

**Cons**: Sandbox is code-execution only (input→output). Marketing simulations don't run code. Business simulations don't compile. The sandbox is a tool, not a framework. Forcing non-code simulations into a code-execution model creates absurd UX.

**Verdict**: ❌ REJECTED for general simulations. The Sandbox remains the execution engine *within* technical simulations only.

---

### Option D: Simulation as its Own Dedicated Zone

**Concept**: Create a completely separate `/simulations` section, independent from courses.

**Pros**: Maximum design freedom, dedicated UX, no constraints from course system.

**Cons**: Creates a disconnected island. Users must discover it separately. Doesn't benefit from course context. Can't reference what was just learned. Feels bolted-on rather than integrated. Duplicates progress tracking, AI tutoring, and gamification integration work.

**Verdict**: ❌ REJECTED. Violates the "one unified ecosystem" requirement.

---

### Option E: Simulation as a New Content Type (Hybrid Architecture)

**Concept**: Create `Simulation` as a first-class content type — parallel to Course but architecturally distinct. It can be:
- Embedded within a Course (as a module-level experience)
- Standalone (independent simulation experiences)
- Part of a Bundle or Roadmap milestone
- AI-generated from course content

**Pros**: 
- Dedicated schema designed for simulations (state machines, branching, environments)
- Integrates naturally at the Module level within courses
- Can exist independently for practice/assessment
- Shares AI infrastructure (Masar tutoring, evaluation)
- Shares gamification (XP, badges, challenges)
- Can be linked to CareerGoal roadmap milestones
- Domain-specific behavior via existing CourseTemplate system
- Future-proof for any simulation type

**Cons**: More development work than bolting onto existing models.

**Verdict**: ✅ SELECTED. This is the strongest long-term architecture.

---

### Option F: Simulation Embedded Inside AI Workspace

**Concept**: Extend WorkspaceSession to become the simulation engine (since it already has AI, scoring, conversation history).

**Pros**: Reuses AI infrastructure, already has per-user state.

**Cons**: WorkspaceSession is tied to a single Card. Simulations span multiple steps. The conversation model (messages JSON) doesn't capture branching state, resource tracking, or environment state. Would require such heavy modification that it's effectively a rewrite wearing a WorkspaceSession costume.

**Verdict**: ❌ REJECTED as the primary architecture. However, the AI Workspace's evaluation engine WILL be reused inside simulations.

---

## 3. Selected Architecture: Simulation as First-Class Content Type

### Core Design Principles

1. **Domain-adaptive**: Each learning domain gets a distinct simulation *experience type* while sharing the same engine.
2. **State-machine driven**: Simulations progress through phases with branching based on decisions.
3. **AI-powered feedback loop**: Every decision gets contextual AI evaluation, not just end-of-simulation scoring.
4. **Integrated, not isolated**: Connected to courses, roadmaps, XP, certificates, and Masar.
5. **Progressive complexity**: Simulations scale from guided (beginner) to open-ended (advanced).

### Data Model Architecture

```
SimulationTemplate (defines the blueprint)
 ├── domain_type (business, marketing, programming, cybersecurity, ai, data, uiux, product, entrepreneurship, soft_skills)
 ├── experience_type (scenario, sandbox, case_study, role_play, crisis, build, audit, debug)
 ├── difficulty (beginner, intermediate, advanced)
 ├── phases[] (ordered steps of the simulation)
 │    ├── SimulationPhase
 │    │    ├── title, description, context_prompt
 │    │    ├── environment_state (JSON — what the "world" looks like at this point)
 │    │    ├── available_actions[] or open_ended (boolean)
 │    │    ├── evaluation_criteria (JSON)
 │    │    ├── branching_rules (JSON — decision → next_phase mapping)
 │    │    ├── time_limit (optional)
 │    │    └── hints[]
 │    └── ...
 ├── environment_config (JSON — initial state of the simulated world)
 ├── personas[] (characters the user interacts with or plays as)
 ├── success_criteria (JSON — what constitutes completion)
 ├── max_score
 └── xp_reward

SimulationSession (user's instance of a simulation)
 ├── user FK
 ├── template FK
 ├── course FK (optional — if triggered from within a course)
 ├── current_phase FK
 ├── environment_state (JSON — evolving state of the simulated world)
 ├── decisions[] (JSON — history of user decisions with AI evaluations)
 ├── score (running total)
 ├── status (in_progress, completed, abandoned)
 ├── started_at, completed_at
 ├── attempts
 └── ai_feedback_summary

SimulationResult (final outcome, for certificates/analytics)
 ├── session FK
 ├── final_score
 ├── grade (A/B/C/D/F or pass/fail)
 ├── strengths[] (JSON)
 ├── improvements[] (JSON)
 ├── time_spent
 └── xp_awarded
```

### Domain-Specific Experience Types

| Domain | Experience Types | Example |
|--------|-----------------|---------|
| **Business** | scenario, case_study, crisis | "You're CEO of a startup. Revenue dropped 40%. Diagnose and fix." |
| **Marketing** | campaign_builder, A/B_test, crisis_comms | "Launch a product campaign with $50K budget. Optimize in real-time." |
| **Programming** | debug, build, architect, refactor | "This production app is crashing. Find the bug under time pressure." |
| **Cybersecurity** | attack_defense, incident_response, audit | "Your network was breached. Contain, investigate, remediate." |
| **AI/ML** | model_selection, data_pipeline, bias_audit | "Build and deploy an ML model. Handle edge cases and bias." |
| **Data Analysis** | investigation, dashboard_build, storytelling | "Given this dataset, find the insight that saves the company $1M." |
| **UI/UX** | usability_audit, redesign, user_research | "This app has 80% drop-off. Identify issues and redesign the flow." |
| **Product Management** | prioritization, roadmap, stakeholder | "You have 50 feature requests. Build the quarter's roadmap." |
| **Entrepreneurship** | pitch, pivot, market_entry | "Your MVP failed. Pivot the business model with limited runway." |
| **Soft Skills** | negotiation, conflict, leadership | "Your two top engineers are in conflict. Resolve without losing either." |

### How Simulations Differ Per Domain

The key insight: **the same SimulationTemplate schema powers ALL domains**, but the **AI system prompt and evaluation criteria change per domain**. The existing `CourseTemplate` model already has category-aware prompts — we extend this pattern:

```
SimulationAIConfig (per domain_type)
 ├── domain_type
 ├── system_prompt (how AI behaves as the "simulation engine")
 ├── persona_prompts (JSON — how AI plays NPCs/characters)
 ├── evaluation_rubric (JSON — domain-specific scoring criteria)
 ├── feedback_style (direct/socratic/coaching)
 ├── environment_rules (what can/can't change in the simulation state)
 └── escalation_behavior (how difficulty adapts to user performance)
```

---

## 4. Integration Strategy

### Integration with Courses

**Two connection points:**

1. **Module-level simulation**: A Course Module can contain a `simulation_template` FK. When the user reaches that module, instead of cards, they enter the simulation. Upon completion, the module is marked complete and the course progresses.

2. **Post-course capstone**: A Course can have a `capstone_simulation` FK. After completing all modules, the user unlocks the capstone simulation. Passing it is required for the certificate.

```python
# Addition to CourseModule model:
simulation_template = models.ForeignKey(
    SimulationTemplate, null=True, blank=True,
    on_delete=models.SET_NULL,
    help_text="If set, this module is a simulation instead of cards"
)

# Addition to Course model:
capstone_simulation = models.ForeignKey(
    SimulationTemplate, null=True, blank=True,
    on_delete=models.SET_NULL,
    related_name="capstone_for_courses"
)
```

### Integration with Bundles

Bundles can include both courses AND standalone simulations:

```python
# Addition to CourseBundle:
simulations = models.ManyToManyField(SimulationTemplate, blank=True)
```

### Integration with Roadmaps

RoadmapMilestone already has an optional `course` FK. We add:

```python
# Addition to RoadmapMilestone:
simulation = models.ForeignKey(
    SimulationTemplate, null=True, blank=True,
    on_delete=models.SET_NULL
)
```

A milestone can now require completing either a course OR a simulation (or both).

### Integration with Masar (AI Coach)

Masar gains new capabilities:
- **Recommend simulations** based on user's skill gaps (from AIInsight)
- **Debrief after simulation** — analyze user's decisions, identify patterns, suggest what to learn next
- **Coach during simulation** — if user is stuck, Masar can offer strategic hints (not answers)
- **Generate simulation context** — for AI-generated courses, Masar auto-generates relevant simulation scenarios

```python
# Extension to CoachSession:
# session_type choices add: 'simulation_debrief'
# New field:
simulation_session = models.ForeignKey(
    SimulationSession, null=True, blank=True
)
```

### Integration with Templates (AI Course Generation)

When the AI generates a course, it can also generate a matching simulation:

```python
# In the AI course generation pipeline:
# After generating cards, optionally generate:
# 1. A capstone simulation template
# 2. Mid-course practice simulations
# Using the course's learning_outcomes as simulation success_criteria
```

### Integration with XP System

```
Simulation XP Sources:
- Phase completion: 10-30 XP per phase
- Decision quality: 0-50 XP based on AI evaluation
- Overall score: 50-200 XP based on final grade
- Speed bonus: Extra XP for completing under time targets
- Perfect run: Bonus XP for no hints used + high score
```

### Integration with Badges

New badge criteria types:
- `simulation_complete` — Complete N simulations
- `simulation_perfect` — Score 90%+ on N simulations
- `simulation_domain_X` — Complete simulations across X different domains
- `simulation_streak` — Complete simulations on N consecutive days

### Integration with Certificates

Simulations can either:
1. Be required for course certificate (capstone requirement)
2. Issue their own simulation-specific certificates (for standalone simulations)
3. Contribute to a "Practitioner Certificate" (theory course + simulation = certified)

### Integration with Analytics

```python
# New analytics dimensions:
# - Simulation completion rates per domain
# - Average scores per experience type
# - Time-to-completion distributions
# - Most common failure points (which phases cause drops)
# - Decision pattern analysis (risk-averse vs risk-taking learners)
```

### Integration with Notifications

- "New simulation available in [Course Name]"
- "Your simulation score: 87%. View detailed feedback."
- "Challenge: Complete 3 simulations this week for 500 bonus XP"
- "Masar: Based on your last simulation, I recommend reviewing [Topic]"

---

## 5. The Simulation Engine (Runtime Architecture)

### How a Simulation Runs

```
1. User enters simulation (from course module, standalone, or roadmap)
2. Engine loads SimulationTemplate + SimulationAIConfig
3. Engine creates SimulationSession with initial environment_state
4. For each phase:
   a. Present context (situation, data, constraints)
   b. User makes decision (structured choice OR free-form)
   c. AI evaluates decision against rubric
   d. Engine updates environment_state based on decision + branching_rules
   e. AI provides feedback (immediate or deferred based on config)
   f. Score updated
   g. Advance to next phase (may branch based on decision)
5. On final phase completion:
   a. AI generates comprehensive debrief
   b. SimulationResult created
   c. XP awarded
   d. Badges checked
   e. Course progress updated (if embedded)
   f. Certificate check triggered (if capstone)
   g. Masar celebration event fired
```

### AI's Role in Simulation

The AI serves THREE distinct roles:

1. **Environment Engine** — Describes the evolving scenario, plays NPCs, generates realistic data/feedback within the simulation world.

2. **Evaluator** — Scores decisions against the rubric. This runs separately from the environment AI to prevent bias.

3. **Coach** (optional, on-demand) — If user requests help, provides strategic guidance without solving the problem.

These three roles use DIFFERENT system prompts to prevent context contamination.

### Technical Implementation

- **Backend**: New Django app `api/simulations/` with models, views, serializers
- **Frontend**: New page `SimulationPlayer.tsx` (distinct from CoursePlayer — simulations have their own UX)
- **AI**: Amazon Bedrock calls with role-specific prompts, structured JSON responses
- **State**: SimulationSession stores full state in JSONField, enabling resume-ability
- **Real-time feel**: WebSocket consideration for dynamic NPC responses (future enhancement)

---

## 6. Existing Features — Recommended Redesigns

### 6.1 Action Cards Should Reference Simulations

Currently, Action cards are either code submissions (sandbox) or text submissions. Proposal:

Add a third Action card subtype: `simulation_link` — clicking it launches a mini-simulation (1-3 phases) inline. This bridges the gap between "single card interaction" and "full simulation experience."

### 6.2 AI Workspace Evaluation Should Share Rubric Engine

The simulation evaluator and the AI Workspace evaluator do the same job (score a submission against criteria). They should share the same evaluation engine to avoid drift and duplication.

### 6.3 CourseTemplate Should Be Renamed and Expanded

`CourseTemplate` currently defines AI behavior per domain. Rename to `DomainAIConfig` and expand to cover simulations too. One model, one place to configure how AI behaves for each domain across all features.

### 6.4 Card Type "Power" Is Underutilized

Power cards currently have vague mechanics ("usageRule", "learningEffect"). Proposal: Power cards could unlock bonus simulation scenarios — giving them concrete game value. "Complete this Power card to unlock the advanced cybersecurity incident response simulation."

---

## 7. Why This Architecture Wins

| Criterion | Score | Rationale |
|-----------|-------|-----------|
| **Scalability** | 9/10 | New domains only require new SimulationAIConfig + templates, not code changes |
| **Maintainability** | 9/10 | Single engine, domain configs externalized in DB, no domain-specific code paths |
| **User Experience** | 10/10 | Simulations feel like a natural "next step" after card-based learning |
| **Learning Experience** | 10/10 | Theory (cards) → Practice (sandbox/action) → Application (simulation) creates a complete learning arc |
| **Performance** | 8/10 | JSONField state is efficient; AI calls are the bottleneck (already managed via Bedrock) |
| **Development Complexity** | 7/10 | New app + new player component, but clean separation from existing code |
| **Reusability** | 10/10 | Same template can be used across courses, bundles, roadmaps, and standalone |
| **Future Extensibility** | 10/10 | Multiplayer, AI-generated simulations, branching narratives — all possible without schema changes |
| **Integration** | 10/10 | Touches every system naturally (XP, badges, certificates, Masar, courses, roadmaps) |

---

## 8. Implementation Phases (Preview)

**Phase 1 — Foundation** (Backend models + basic engine)
- SimulationTemplate, SimulationPhase, SimulationSession, SimulationResult models
- SimulationAIConfig per domain
- Basic API endpoints (CRUD + run simulation)
- Admin interface for creating simulation templates

**Phase 2 — Player UI** (Frontend simulation experience)
- SimulationPlayer.tsx — dedicated simulation interface
- Phase navigation, decision inputs, environment display
- AI feedback rendering
- Score/progress tracking UI

**Phase 3 — Course Integration**
- Module-level simulation embedding
- Capstone simulation support
- CoursePlayer detection of simulation modules
- Post-simulation debrief with Masar

**Phase 4 — Ecosystem Integration**
- Bundle inclusion
- Roadmap milestone support
- XP/Badge/Challenge integration
- Certificate support
- Analytics dashboard additions

**Phase 5 — AI Generation**
- Auto-generate simulation templates from course content
- Domain-specific prompt engineering
- Quality scoring and human review pipeline

**Phase 6 — Advanced Features**
- Adaptive difficulty (AI adjusts based on performance)
- Branching narratives with consequence trees
- Time-pressure mode
- Simulation leaderboards
- Collaborative simulations (future)

---

## 9. Summary

The Digital Simulation system should be a **first-class content type** — equal in architectural standing to Course, but purpose-built for experiential learning. It shares infrastructure (AI, gamification, analytics, certificates) but has its own dedicated schema, engine, and player UI.

The architecture is:
- **Domain-adaptive** through externalized AI configs (not code branching)
- **Deeply integrated** with every existing system (not an island)
- **Progressive** in complexity (from guided 3-phase scenarios to open-ended case studies)
- **AI-native** (evaluation, environment, and coaching are all AI-driven)
- **Future-proof** (new domains, multiplayer, AI generation — all possible without schema rewrites)

This creates the complete learning arc: **Learn (Cards) → Practice (Sandbox) → Apply (Simulation) → Prove (Certificate)**

---

## 10. Decision Required

Before implementation begins, confirm:

1. ✅ Do you approve the "First-Class Content Type" architecture over the alternatives?
2. ✅ Do you want simulations embeddable within courses AND available standalone?
3. ✅ Do you want AI-generated simulations as part of the course generation pipeline?
4. ✅ Do you agree with the phased implementation order?
5. ✅ Any domains or experience types missing from the proposed list?
6. ✅ Any existing features you want redesigned differently than proposed?

Awaiting your review and approval before any implementation begins.
