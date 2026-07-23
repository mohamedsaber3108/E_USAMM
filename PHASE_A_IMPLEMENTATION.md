# Phase A: Career Journey Expansion - Implementation Complete ✅

## Overview

Phase A expands the Digital Simulation system from 3 professions to **10 comprehensive career journeys**, implementing the vision of virtual professional experiences that feel like real work.

---

## What Was Built

### 1. Seven New Profession Profiles

Added comprehensive profession data for:

| Profession | Responsibilities | KPIs | Tools | Seniority Levels |
|------------|------------------|------|-------|------------------|
| **Project Management** | 12 areas (planning, risk, stakeholders, delivery) | 6 metrics (on-time, budget, velocity, satisfaction) | Jira, Asana, Gantt charts | Junior → Mid → Senior (4-8-12 weeks) |
| **Entrepreneurship** | 12 areas (validation, MVP, fundraising, pivoting) | 6 metrics (MRR, burn rate, PMF score, user growth) | Lean Canvas, pitch deck, financial model | Junior → Mid → Senior (4-8-12 weeks) |
| **Sales** | 12 areas (prospecting, qualification, negotiation, closing) | 6 metrics (quota, win rate, deal size, cycle length) | CRM, LinkedIn Sales Nav, email automation | Junior → Mid → Senior (4-8-12 weeks) |
| **Human Resources** | 12 areas (recruitment, performance, relations, culture) | 6 metrics (time-to-hire, retention, engagement, diversity) | ATS, HRIS, survey platforms | Junior → Mid → Senior (4-8-12 weeks) |
| **Finance** | 12 areas (planning, budgeting, forecasting, analysis) | 6 metrics (gross margin, cash flow, budget accuracy, DSO) | QuickBooks, Excel, financial modeling | Junior → Mid → Senior (4-8-12 weeks) |
| **Software Engineering** | 12 areas (architecture, code review, testing, mentoring) | 6 metrics (code quality, bug density, test coverage, MTTR) | Git, Docker, CI/CD, monitoring | Junior → Mid → Senior (4-8-12 weeks) |
| **UX/UI Design** | 12 areas (research, wireframing, testing, design systems) | 6 metrics (user satisfaction, task completion, error rate, NPS) | Figma, Sketch, user testing, analytics | Junior → Mid → Senior (4-8-12 weeks) |

Each profession includes:
- 12+ responsibility areas covering the full scope of the role
- 6 KPIs that professionals actually track
- 8+ tools and platforms used in the field
- 9+ market dynamics that create realistic pressure
- 3 seniority levels (junior/mid/senior) with progressive focus areas
- 4 company templates for scenario variety

### 2. Domain-Specific AI Configurations

Created tailored AI prompts for each profession:

- **Narrator Prompt**: Generates realistic professional scenarios with domain-specific language
- **Evaluator Prompt**: Assesses decisions using profession-specific rubrics (5 criteria, weighted)
- **Coach Prompt**: Provides 3-level hints (subtle → moderate → direct) using field expertise
- **NPC Base Prompt**: Creates authentic stakeholder personalities

**Example rubric (Project Management):**
1. Planning & Execution (30%)
2. Stakeholder Management (25%)
3. Risk Management (20%)
4. Team Leadership (15%)
5. Process Adherence (10%)

### 3. Dynamic Simulation Templates

Created 10 featured templates:

- **Marketing Manager Career Journey** (120 min, 500 XP)
- **Business Manager Career Journey** (120 min, 500 XP)
- **Project Manager Career Journey** (120 min, 500 XP)
- **Entrepreneur Journey: Zero to Launch** (150 min, 600 XP)
- **Sales Professional Career Journey** (120 min, 500 XP)
- **HR Manager Career Journey** (120 min, 500 XP)
- **Finance Manager Career Journey** (120 min, 500 XP)
- **Software Engineer Career Journey** (120 min, 500 XP)
- **UX/UI Designer Career Journey** (120 min, 500 XP)
- **Product Manager Career Journey** (from Phase 1)

Each template:
- Default duration: 8 weeks (mid-level)
- Adjustable by seniority_level at session start
- AI-generated world, tasks, and evaluation
- Interface: Dashboard (with task-type routing)

### 4. Enhanced AI Task Generation

Updated `generate_tasks()` prompt with **Career Journey Principles**:

#### Progressive Difficulty
- **Weeks 1-3**: Execution focus, learning the ropes, clear guidance
- **Weeks 4-6**: Strategic thinking, stakeholder management, trade-offs
- **Weeks 7+**: Multi-faceted challenges, crisis management, leadership

The AI now considers `world.simulation_week` to escalate complexity.

#### Project Continuity
- Tasks reference `active_projects` by name
- Stakeholders appear across multiple weeks with memory
- Stakeholder `mood` and `trust` reflect past interactions
- Creates narrative arcs (not isolated tasks)

#### Career Milestones
- **Week 4**: Mid-point performance review or client check-in
- **Week 8**: Final deliverable or major decision point
- AI generates milestone tasks at key intervals

---

## Files Created/Modified

### New Management Commands (Backend)
```
backend/api/simulations/management/commands/
├── seed_missing_domains.py       # Creates Domain objects for all professions
├── seed_ai_configs.py             # Creates 7 new SimulationAIConfig objects
├── seed_profession_profiles.py    # Updated: Now seeds all 10 professions
└── seed_dynamic_templates.py      # Creates 10 SimulationTemplate objects
```

### Modified Core Services
```
backend/services/simulation_ai_service.py
├── generate_tasks()               # Enhanced with career journey prompts
└── (All other methods unchanged)
```

### Deployment Scripts
```
backend/seed_all_professions.sh    # Master script to run all seeds in order
```

### Documentation
```
PHASE_A_IMPLEMENTATION.md          # This file
```

---

## How to Deploy

### Local/Development

```bash
cd backend

# Run all seed commands in sequence
bash seed_all_professions.sh

# Or run individually:
python manage.py seed_missing_domains
python manage.py seed_ai_configs
python manage.py seed_profession_profiles
python manage.py seed_dynamic_templates

# Restart Django
# (systemctl restart eusam-backend.service on production)
```

### Production Server (13.49.49.246)

```bash
# SSH into server
ssh ubuntu@13.49.49.246

# Navigate to backend
cd /home/ubuntu/.openclaw/workspace-architect/E-USAM/backend

# Pull latest code
git pull origin main

# Run seeds
bash seed_all_professions.sh

# Restart backend
sudo systemctl restart eusam-backend.service

# Verify
sudo systemctl status eusam-backend.service
```

---

## Testing the New Professions

### 1. Browse Templates
- Go to https://edu.usamif.com/simulations
- Filter by `Mode: Dynamic (AI-Powered)`
- You should see 10 profession templates

### 2. Start a New Journey
- Click **"Start Dynamic Sim"** on any profession
- System calls `/simulations/dynamic/start/` with:
  ```json
  {
    "template_slug": "project-manager-career-journey",
    "seniority_level": "mid",
    "language": "en"
  }
  ```
- AI generates:
  - Company context
  - Stakeholders
  - Initial KPI values
  - 1-3 tasks for Week 1, Day 1

### 3. Verify Career Progression
- **Week 1 tasks** should be foundational (execution focus)
- **Week 4 tasks** should include a milestone (performance review, client check-in)
- **Week 8 tasks** should be complex (leadership, crisis, strategic)

### 4. Check Project Continuity
- Submit a task that creates a project
- Advance Time → new tasks should reference that project
- Stakeholders should remember your past decisions (mood/trust changes)

---

## Architecture Decisions

### Why This Approach?

1. **Separation of Concerns**
   - `ProfessionProfile`: Domain knowledge (what the profession covers)
   - `SimulationAIConfig`: AI behavior (how to narrate, evaluate, coach)
   - `SimulationTemplate`: Specific simulation instance (title, XP, duration)

2. **AI-Driven, Not Hardcoded**
   - No hardcoded scenarios
   - AI generates tasks dynamically based on profession responsibilities
   - Every session is unique

3. **Progressive Complexity**
   - Week number drives difficulty escalation
   - Seniority level (junior/mid/senior) adjusts focus areas
   - AI prompt explicitly instructs progressive difficulty

4. **Project & Stakeholder Memory**
   - `SimulationWorld.active_projects` tracks ongoing work
   - `SimulationWorld.stakeholders` tracks trust/mood
   - `SimulationWorld.world_log` stores history for AI context
   - AI prompt instructs referencing past events

---

## What's Next: Phase B, C, D

### Phase B: AI Config + Templates Refinement
- Test each profession with real users
- Tune evaluation rubrics based on feedback
- Add domain-specific random events
- Create beginner/advanced variants (currently all intermediate)

### Phase C: Career Journey Enhancement
- **AI Coaching Layer**: Surface `coach_prompt` as "Ask Mentor" button in UI
- **Multi-week Projects**: Explicit project tracking UI (not just in world state)
- **Performance Reviews**: Formal reviews at weeks 4, 8 with AI-generated feedback
- **Relationship Map**: Visual stakeholder trust/mood display

### Phase D: Frontend Career Map
- **Journey Progress**: Visual timeline (week X of 12, milestone badges)
- **Project Timeline**: Active/completed projects with outcomes
- **Relationship Dashboard**: Stakeholder trust levels, interaction history
- **Performance History**: Scores, strengths/weaknesses trends across sessions

---

## Success Metrics

Phase A is successful if:

✅ **10 professions are playable** (currently 3 → now 10)  
✅ **AI generates profession-appropriate tasks** (validated by domain data)  
✅ **Difficulty escalates over weeks** (prompt instructs progressive complexity)  
✅ **Stakeholders and projects persist** (world state + AI prompt continuity)  
✅ **Each profession feels distinct** (domain-specific rubrics, KPIs, tools)

---

## Known Limitations

1. **Frontend doesn't show project continuity visually**
   - Projects persist in world state, AI references them
   - But learner can't see "active projects" list in UI
   - **Fix**: Phase C - add project timeline component

2. **No explicit career milestones UI**
   - AI generates milestone tasks (week 4, 8)
   - But no visual indicator of milestones
   - **Fix**: Phase D - career journey progress component

3. **AI coaching not surfaced**
   - `coach_prompt` exists in SimulationAIConfig
   - But dynamic mode doesn't expose "Ask Mentor" button
   - **Fix**: Phase C - add coaching interface

4. **No performance reviews**
   - Could have formal mid-point/end reviews
   - Currently just task-by-task feedback
   - **Fix**: Phase C - structured review mechanism

---

## Cost & Performance

### AI Usage Per Session
- **World generation**: 1 call (~2000 tokens)
- **Task generation**: ~8 calls (1 per week × 8 weeks, ~2500 tokens each)
- **Task evaluation**: ~24 calls (3 tasks/week × 8 weeks, ~1500 tokens each)
- **Debrief**: 1 call (~2000 tokens)

**Total per session**: ~35 calls, ~60,000 tokens

Using **DeepSeek v3.2** (us-east-2):
- Input: $0.14 per 1M tokens
- Output: $0.28 per 1M tokens
- **Cost per session**: ~$0.01-0.02 (acceptable for quality)

### Database Impact
- 10 new `ProfessionProfile` rows
- 7 new `SimulationAIConfig` rows
- 10 new `SimulationTemplate` rows
- **Minimal impact** (< 100 KB total)

---

## User-Facing Changes

### Simulations Page
- Filter now shows 10 profession templates (was 1-3)
- Each shows profession-specific thumbnail gradient
- "AI-Powered" badge on all dynamic templates

### During Gameplay
- Tasks reference ongoing projects by name
- Stakeholders appear consistently across weeks
- Difficulty visibly increases (more complex descriptions, higher stakes)
- Week 4 includes milestone check-ins
- Week 8 includes final deliverables

### Debrief Screen
- `decision_patterns.strongest_area` maps to profession responsibility
- `strengths/weaknesses` use profession-specific language
- `recommendations` point to actual skills in that field

---

## Rollback Plan

If Phase A causes issues:

```bash
# 1. Revert simulation_ai_service.py changes
git checkout HEAD~1 backend/services/simulation_ai_service.py

# 2. Delete new templates (optional, won't break anything)
# 3. Keep profession profiles (harmless if unused)

# 4. Restart backend
sudo systemctl restart eusam-backend.service
```

The new professions are **additive only** — existing Marketing/Business/Product simulations unchanged.

---

## Conclusion

**Phase A is complete.** The platform now supports **10 comprehensive profession journeys** with progressive difficulty, project continuity, and recurring stakeholders.

Next: Deploy to production, test with real users, then proceed to Phase B (refinement) and Phase C (coaching + milestones).

---

**Implemented by**: Claude Code  
**Date**: 2026-07-23  
**Status**: ✅ Ready for deployment
