# Digital Simulation System v2.0 - Phased Execution Plan

**Purpose**: Strategic enhancement phases to evolve the Digital Simulation system from v1.0 (100% complete) to v2.0 (integrated ecosystem)

**Created**: 2026-07-24  
**Current Version**: v1.0 (Complete)  
**Target Version**: v2.0 (Integrated Platform)

---

## 📋 **PHASE OVERVIEW**

| Phase | Name | Duration | Priority | Dependencies |
|-------|------|----------|----------|--------------|
| Phase 1 | Foundation Validation | 2 weeks | CRITICAL | None |
| Phase 2 | Quality Uplift | 3 weeks | HIGH | Phase 1 |
| Phase 3 | Strategic Expansion | 4 weeks | MEDIUM | Phase 2, User Data |
| Phase 4 | Ecosystem Integration | 6 weeks | HIGH | Phase 2, Cross-team |

**Total Timeline**: 15 weeks (can run Phase 3 in parallel with Phase 4)

---

## 🎯 **PHASE 1: FOUNDATION VALIDATION** (2 weeks)

**Goal**: Confirm v1.0 delivers on original vision before building more

**Why This Phase**:
- Validate that 152 simulations work as intended
- Identify quality issues in existing content
- Discover real user pain points (not theoretical ones)
- Prevent building on shaky foundation

**Success Criteria**:
- [ ] All 7 career journeys tested end-to-end
- [ ] Quality audit completed for 30 random simulations
- [ ] Empty state analysis shows <5% critical gaps
- [ ] Dynamic mode verified functional
- [ ] Priority list created based on data

---

### **PROMPT 1.1: Career Journey End-to-End Testing**

**Copy this prompt to Claude:**

```
I need you to conduct a comprehensive end-to-end test of all 7 career journeys in the E-USAM Digital Simulation system.

CONTEXT:
- Database has 7 career journeys (IDs 1-7)
- Each journey has 6-12 weeks with linked simulations
- Journeys have recurring clients, projects, and team members

YOUR TASK:
1. For EACH of the 7 journeys:
   a. Query the database to get full journey details
   b. List all linked simulations with their week assignments
   c. Analyze if the progression makes pedagogical sense
   d. Check if recurring elements (clients/projects/teams) create coherence
   e. Identify any logical gaps or ordering issues

2. Create a report with:
   - Journey name and structure summary
   - Simulation sequence quality (1-10 score)
   - Issues found (if any)
   - Recommendations for improvement

3. Output format:
   - Create CAREER_JOURNEY_VALIDATION_REPORT.md
   - Include specific issues with journey ID, week number, and problem description
   - Prioritize issues (Critical/High/Medium/Low)

COMMANDS TO USE:
```bash
# Get all journey details
python manage.py shell << 'EOF'
from api.simulations.models import CareerJourney, JourneySimulation
for journey in CareerJourney.objects.all():
    print(f"\n{'='*70}")
    print(f"Journey {journey.id}: {journey.title}")
    print(f"{'='*70}")
    print(f"Domain: {journey.domain.name}")
    print(f"Specialization: {journey.specialization.name if journey.specialization else 'N/A'}")
    print(f"Duration: {journey.duration_weeks} weeks")
    print(f"Difficulty Progression: {journey.difficulty_progression}")
    print(f"\nRecurring Clients: {len(journey.recurring_clients)}")
    for client in journey.recurring_clients:
        print(f"  - {client['name']}")
    print(f"\nRecurring Projects: {len(journey.recurring_projects)}")
    for project in journey.recurring_projects:
        print(f"  - {project['name']}")
    print(f"\nSimulations ({journey.journey_simulations.count()}):")
    for js in journey.journey_simulations.all():
        print(f"  Week {js.week_number}: {js.simulation.title}")
        print(f"    Phase: {js.phase_in_journey}")
        print(f"    Difficulty: {js.simulation.difficulty}")
EOF
```

EXPECTED DELIVERABLE:
- CAREER_JOURNEY_VALIDATION_REPORT.md file created
- Issues list with actionable recommendations
- Overall quality score for each journey

START NOW.
```

---

### **PROMPT 1.2: Simulation Quality Audit**

**Copy this prompt to Claude:**

```
Conduct a quality audit of 30 randomly selected simulations from the E-USAM platform to ensure world-class standards.

CONTEXT:
- Platform has 152 simulations across 10 domains
- Each simulation has: title, description, difficulty, domain, phases (for guided mode)
- Quality criteria: depth, realism, learning value, AI feedback quality

YOUR TASK:
1. Select 30 random simulations (3 from each domain) using:
```bash
python manage.py shell << 'EOF'
from api.simulations.models import SimulationTemplate
from api.courses.models import Domain
import random

print("\n🎯 RANDOM SIMULATION SAMPLE FOR QUALITY AUDIT\n")

for domain in Domain.objects.all()[:10]:
    sims = list(SimulationTemplate.objects.filter(domain=domain, is_active=True))
    sample = random.sample(sims, min(3, len(sims)))
    
    print(f"\n{'='*70}")
    print(f"{domain.name.upper()}")
    print(f"{'='*70}")
    
    for sim in sample:
        print(f"\nSimulation ID: {sim.id}")
        print(f"Title: {sim.title}")
        print(f"Slug: {sim.slug}")
        print(f"Difficulty: {sim.difficulty}")
        print(f"Type: {sim.experience_type}")
        print(f"Estimated Minutes: {sim.estimated_minutes}")
        print(f"Description: {sim.description[:200]}...")
EOF
```

2. For each simulation, evaluate:
   - **Depth Score (1-10)**: How rich is the scenario?
   - **Realism Score (1-10)**: Does it feel like real work?
   - **Learning Value (1-10)**: Clear objectives and takeaways?
   - **Professional Relevance (1-10)**: Matches real job tasks?
   - **Issues**: Any problems (shallow, unrealistic, unclear)?

3. Check if AI feedback is configured:
```bash
python manage.py shell << 'EOF'
from api.simulations.models import SimulationTemplate, SimulationAIConfig

sims_with_ai = SimulationTemplate.objects.filter(ai_config__isnull=False).count()
total_sims = SimulationTemplate.objects.filter(is_active=True).count()

print(f"\nSimulations with AI Config: {sims_with_ai}/{total_sims}")
print(f"Coverage: {(sims_with_ai/total_sims)*100:.1f}%")
EOF
```

4. Create report:
   - SIMULATION_QUALITY_AUDIT.md
   - Table with all 30 simulations and scores
   - Average scores per domain
   - Top 5 issues found
   - Recommendations for quality uplift

QUALITY STANDARDS (benchmark):
- Depth: ≥7 (multi-layered scenarios)
- Realism: ≥8 (feels like real work)
- Learning: ≥7 (clear objectives)
- Relevance: ≥8 (actual job tasks)

FLAG any simulation scoring <6 on any criterion as "Needs Improvement"

DELIVERABLE:
- SIMULATION_QUALITY_AUDIT.md with detailed findings
- List of simulations needing enhancement
- Quality improvement priorities

START NOW.
```

---

### **PROMPT 1.3: Empty State & Combination Analysis**

**Copy this prompt to Claude:**

```
Analyze which domain/specialization/difficulty/type combinations return empty results and prioritize which gaps matter most.

CONTEXT:
- 10 domains × 50 specializations × 3 difficulties × 5 types = 7,500 theoretical combinations
- Currently 152 simulations = ~2% coverage
- Need to identify which empty states are real problems vs acceptable gaps

YOUR TASK:
1. Calculate actual coverage:
```bash
python manage.py shell << 'EOF'
from api.simulations.models import SimulationTemplate, DomainSpecialization
from api.courses.models import Domain
from collections import defaultdict

print("\n📊 DOMAIN COVERAGE ANALYSIS\n")
print("="*70)

# By Domain
for domain in Domain.objects.all():
    count = SimulationTemplate.objects.filter(domain=domain, is_active=True).count()
    print(f"{domain.name:30} {count:3} simulations")

print("\n📊 SPECIALIZATION COVERAGE ANALYSIS\n")
print("="*70)

# By Specialization
for spec in DomainSpecialization.objects.all()[:20]:  # First 20
    # Check if any sims exist for this specialization
    # Note: Simulations don't have specialization FK, so this is domain-based
    count = SimulationTemplate.objects.filter(domain=spec.domain, is_active=True).count()
    print(f"{spec.name:40} {count:3} sims (domain-level)")

print("\n📊 DIFFICULTY DISTRIBUTION\n")
print("="*70)

difficulties = defaultdict(int)
for sim in SimulationTemplate.objects.filter(is_active=True):
    difficulties[sim.difficulty] += 1

for diff, count in difficulties.items():
    print(f"{diff:15} {count:3} simulations")

print("\n📊 SIMULATION TYPE DISTRIBUTION\n")
print("="*70)

types = defaultdict(int)
for sim in SimulationTemplate.objects.filter(is_active=True):
    types[sim.experience_type] += 1

for typ, count in types.items():
    print(f"{typ:15} {count:3} simulations")

print("\n📊 COMBINATION EXAMPLES\n")
print("="*70)

# Sample combinations
combos = [
    ('marketing', 'intermediate', 'scenario'),
    ('programming', 'advanced', 'debug'),
    ('cybersecurity', 'beginner', 'mission'),
    ('entrepreneurship', 'intermediate', 'scenario'),
    ('design', 'advanced', 'scenario'),
]

for domain_slug, difficulty, exp_type in combos:
    try:
        domain = Domain.objects.get(slug=domain_slug)
        count = SimulationTemplate.objects.filter(
            domain=domain,
            difficulty=difficulty,
            experience_type=exp_type,
            is_active=True
        ).count()
        status = "✅" if count > 0 else "❌"
        print(f"{status} {domain_slug:20} + {difficulty:15} + {exp_type:10} = {count} sims")
    except:
        print(f"❌ {domain_slug:20} + {difficulty:15} + {exp_type:10} = ERROR")
EOF
```

2. Identify critical gaps:
   - Domains with <10 simulations (underdeveloped)
   - Popular specializations with 0 simulations
   - Difficulty imbalances (e.g., 90% beginner, 5% intermediate, 5% advanced)
   - Type imbalances (e.g., 95% scenario, 5% other types)

3. Prioritize gaps using this framework:
   - **P0 (Critical)**: Popular domain + missing difficulty level
   - **P1 (High)**: Specialized path with 0 content
   - **P2 (Medium)**: Type diversity (need more missions/debug)
   - **P3 (Low)**: Rare combinations users don't need

4. Create EMPTY_STATE_ANALYSIS.md with:
   - Coverage heatmap (visual table)
   - Critical gaps list (P0/P1 only)
   - Recommended additions (top 10)
   - Combinations we can ignore (P3)

PRIORITIZATION CRITERIA:
- User demand (if analytics available)
- Pedagogical importance (fundamentals > edge cases)
- Balance (avoid 100% beginner content)
- Specialization completeness (each should have ≥5 sims)

DELIVERABLE:
- EMPTY_STATE_ANALYSIS.md
- Top 10 priority combinations to fill
- List of acceptable empty states

START NOW.
```

---

### **PROMPT 1.4: Dynamic Mode Verification**

**Copy this prompt to Claude:**

```
Verify that the Dynamic Mode simulation system is functional and test the AI generation quality.

CONTEXT:
- E-USAM has two simulation modes: Guided (static) and Dynamic (AI-generated)
- Dynamic mode uses DynamicSimulationSession, DynamicTask, DynamicEvent models
- AI generation service should create unique scenarios per user

YOUR TASK:
1. Check if Dynamic Mode is operational:
```bash
# Check dynamic mode models and sessions
python manage.py shell << 'EOF'
from api.simulations.models import (
    DynamicSimulationSession,
    DynamicTask,
    DynamicEvent,
    ProfessionProfile
)

print("\n🔍 DYNAMIC MODE STATUS\n")
print("="*70)

# Check if models exist and have data
sessions = DynamicSimulationSession.objects.count()
tasks = DynamicTask.objects.count()
events = DynamicEvent.objects.count()
profiles = ProfessionProfile.objects.count()

print(f"Dynamic Sessions: {sessions}")
print(f"Dynamic Tasks: {tasks}")
print(f"Dynamic Events: {events}")
print(f"Profession Profiles: {profiles}")

if profiles > 0:
    print("\n📋 Profession Profiles:")
    for profile in ProfessionProfile.objects.all()[:10]:
        print(f"  - {profile.title} ({profile.domain.name})")
        print(f"    Typical Tasks: {len(profile.typical_tasks)}")
        print(f"    KPIs: {len(profile.kpis)}")

print("\n🎲 Dynamic Simulation Templates:")
dynamic_templates = SimulationTemplate.objects.filter(
    experience_type='scenario',
    is_active=True
).exclude(profession_profile__isnull=True).count()

print(f"Templates with Profession Profile: {dynamic_templates}")
EOF
```

2. Test AI generation service:
```bash
# Check AI service configuration
python manage.py shell << 'EOF'
from api.simulations.models import SimulationAIConfig
from services.simulation_ai_service import SimulationAIService

print("\n🤖 AI GENERATION SERVICE CHECK\n")
print("="*70)

# List AI configs per domain
configs = SimulationAIConfig.objects.all()
print(f"\nAI Configs: {configs.count()} domains")

for config in configs:
    print(f"\n{config.domain}:")
    print(f"  Narrator prompt: {config.narrator_prompt[:100]}...")
    print(f"  Evaluator prompt: {config.evaluator_prompt[:100]}...")
    print(f"  Feedback style: {config.feedback_style}")
    print(f"  Rubric criteria: {len(config.evaluation_rubric)}")

# Check if service is importable and has required methods
try:
    service = SimulationAIService()
    methods = [m for m in dir(service) if not m.startswith('_')]
    print(f"\n✅ AI Service loaded successfully")
    print(f"Available methods: {len(methods)}")
    print(f"Key methods: {[m for m in methods if 'generate' in m.lower()]}")
except Exception as e:
    print(f"\n❌ AI Service error: {str(e)}")
EOF
```

3. Verify scenario variation capability:
```bash
# Check if variations are configured
python manage.py shell << 'EOF'
from services.simulation_ai_service import SimulationAIService

# Check if variation methods exist
service_file = 'backend/services/simulation_ai_service.py'

import os
if os.path.exists(service_file):
    with open(service_file, 'r', encoding='utf-8') as f:
        content = f.read()
        
    variations = 'generate_scenario_variations' in content
    random_events = 'generate_random_events' in content
    adaptive = 'generate_adaptive_difficulty' in content
    
    print("\n🎲 VARIATION CAPABILITIES\n")
    print("="*70)
    print(f"Scenario Variations: {'✅ Implemented' if variations else '❌ Missing'}")
    print(f"Random Events: {'✅ Implemented' if random_events else '❌ Missing'}")
    print(f"Adaptive Difficulty: {'✅ Implemented' if adaptive else '❌ Missing'}")
EOF
```

4. Create DYNAMIC_MODE_VERIFICATION.md with:
   - Status: Operational / Needs Work / Not Functional
   - Test results for each component
   - AI generation quality assessment
   - Recommendations if issues found

VERIFICATION CHECKLIST:
- [ ] Dynamic mode models exist and have structure
- [ ] Profession profiles are defined (≥5 profiles)
- [ ] AI service is functional
- [ ] Variation methods implemented
- [ ] At least 1 test dynamic session works

DELIVERABLE:
- DYNAMIC_MODE_VERIFICATION.md
- Status report (Green/Yellow/Red)
- Issues list if any

START NOW.
```

---

### **PHASE 1 COMPLETION CHECKLIST**

After running all 4 prompts, you should have:

- [ ] CAREER_JOURNEY_VALIDATION_REPORT.md
- [ ] SIMULATION_QUALITY_AUDIT.md
- [ ] EMPTY_STATE_ANALYSIS.md
- [ ] DYNAMIC_MODE_VERIFICATION.md

**Decision Point**: Review all 4 reports. If critical issues found, fix them before Phase 2. If all green, proceed to Phase 2.

---

## 🎨 **PHASE 2: QUALITY UPLIFT** (3 weeks)

**Goal**: Deepen existing content quality before adding more features

**Why This Phase**:
- Quality > Quantity for learning platforms
- Fix issues found in Phase 1
- Ensure 152 simulations are world-class
- Prepare foundation for Phase 3-4 additions

**Success Criteria**:
- [ ] All P0/P1 issues from Phase 1 resolved
- [ ] Average quality scores improve by ≥15%
- [ ] Arabic translations reviewed and improved
- [ ] Specialization coherence achieved

---

### **PROMPT 2.1: Simulation Enrichment**

**Copy this prompt to Claude:**

```
Enrich shallow simulations identified in Phase 1 quality audit to meet world-class standards.

CONTEXT:
- Phase 1 identified simulations scoring <7 on depth/realism/learning
- Current simulations may lack: multiple phases, meaningful choices, depth, realistic complexity
- Target: Bring all simulations to ≥7 score on all criteria

YOUR TASK:
1. Load the quality audit results:
```bash
# Read the audit file
cat SIMULATION_QUALITY_AUDIT.md
```

2. For each simulation flagged as "Needs Improvement":
   a. Read the full simulation details from database
   b. Identify specific weaknesses (shallow, unrealistic, unclear objectives)
   c. Design enhancements (add phases, improve choices, deepen context)
   d. Update the simulation in the database

3. Enhancement framework:

**For Shallow Simulations** (Depth < 7):
- Add 2-3 more decision points
- Include multi-layered consequences
- Add resource constraints (time/budget)
- Introduce competing objectives

**For Unrealistic Simulations** (Realism < 7):
- Add authentic workplace details
- Include realistic stakeholders
- Add time pressure or constraints
- Use industry-specific terminology

**For Unclear Learning** (Learning < 7):
- Explicit learning objectives in description
- Clear skill development focus
- Feedback that connects to learning goals
- Real-world application examples

4. Example enrichment code:
```python
# Get simulation by slug
python manage.py shell << 'EOF'
from api.simulations.models import SimulationTemplate

sim = SimulationTemplate.objects.get(slug='example-simulation-slug')

# Current state
print(f"Current Description: {sim.description}")
print(f"Current Phases: {sim.phases.count()}")

# Update with enrichment
sim.description = "Enhanced description with clear learning objectives and realistic context..."
sim.save()

print("✅ Simulation enriched")
EOF
```

5. Track improvements:
   - Create ENRICHMENT_LOG.md
   - List each simulation improved
   - Before/After comparison
   - New quality scores (estimated)

ENRICHMENT PRIORITIES:
1. **P0**: Simulations in career journeys (users see these most)
2. **P1**: Popular domains (Marketing, Programming, Business)
3. **P2**: Specialized paths
4. **P3**: Advanced-level content

DELIVERABLE:
- ≥10 simulations enriched
- ENRICHMENT_LOG.md with improvements documented
- Updated quality scores

DO NOT create new simulations. Only enhance existing ones.

START NOW.
```

---

### **PROMPT 2.2: AI Feedback Enhancement**

**Copy this prompt to Claude:**

```
Improve the quality and consistency of AI feedback across all simulations.

CONTEXT:
- AI feedback is powered by SimulationAIConfig per domain
- Feedback includes: narrator, evaluator, coach prompts
- Quality criteria: specific, actionable, encouraging, professional-level

YOUR TASK:
1. Review current AI configs:
```bash
python manage.py shell << 'EOF'
from api.simulations.models import SimulationAIConfig

print("\n🤖 CURRENT AI FEEDBACK CONFIGURATION\n")
print("="*70)

for config in SimulationAIConfig.objects.all():
    print(f"\n{config.domain.upper()}")
    print("-"*70)
    print(f"Feedback Style: {config.feedback_style}")
    print(f"Narrator Prompt Length: {len(config.narrator_prompt)} chars")
    print(f"Evaluator Prompt Length: {len(config.evaluator_prompt)} chars")
    print(f"Coach Prompt Length: {len(config.coach_prompt)} chars")
    print(f"Rubric Criteria: {len(config.evaluation_rubric)}")
    
    print("\nEvaluation Rubric:")
    for criterion in config.evaluation_rubric:
        print(f"  - {criterion['criterion']} ({criterion['weight']}%): {criterion['description']}")
EOF
```

2. Enhance AI prompts for top 5 domains:

**Quality Framework for AI Feedback**:

**Narrator Prompt** (Sets scenario context):
- ❌ Weak: "You are a narrator."
- ✅ Strong: "You are an expert [domain] narrator. Create realistic scenarios with authentic workplace challenges, industry-specific constraints, and professional stakeholders. Use industry terminology naturally. Present dilemmas that mirror real [profession] work."

**Evaluator Prompt** (Scores decisions):
- ❌ Weak: "Rate the user's decision."
- ✅ Strong: "You are a senior [profession] evaluating decisions. Score based on: [criterion 1] (weight%), [criterion 2] (weight%). Provide specific feedback citing what was done well and what could improve. Reference industry best practices. Be constructive, not harsh."

**Coach Prompt** (Provides guidance):
- ❌ Weak: "Help the user."
- ✅ Strong: "You are a mentor with 10+ years in [profession]. When the user is stuck, ask probing questions rather than giving answers. Connect their situation to broader principles. Share relevant experiences. Help them think like a [professional]."

3. Update configs with enhanced prompts:
```python
python manage.py shell << 'EOF'
from api.simulations.models import SimulationAIConfig

# Example: Enhance Marketing AI config
config = SimulationAIConfig.objects.get(domain='marketing')

config.narrator_prompt = """You are an expert marketing strategist narrator. Create realistic campaign scenarios with authentic challenges: budget constraints, stakeholder disagreements, data ambiguity, competitive threats, and resource limitations. Use marketing terminology naturally (CAC, LTV, ROAS, CTR). Present dilemmas that mirror real marketing leadership decisions."""

config.evaluator_prompt = """You are a CMO evaluating marketing decisions. Score based on:
- Strategic Thinking (30%): Long-term vision, brand consistency, market positioning
- Data-Driven Approach (25%): Use of analytics, testing methodology, measurement
- ROI Potential (20%): Budget efficiency, expected returns, scalability
- Execution Quality (15%): Creative excellence, targeting precision, channel selection
- Risk Management (10%): Contingency planning, assumption validation

Provide specific feedback citing what was done well and areas for improvement. Reference marketing best practices. Be constructive and professional."""

config.coach_prompt = """You are a marketing mentor with 15+ years of experience across B2B and B2C. When learners are stuck:
1. Ask probing questions: "What data informed this decision?" "How does this align with brand goals?"
2. Connect to frameworks: "This is where the AARRR funnel helps..."
3. Share relevant examples: "In a similar situation at [company]..."
4. Help them think strategically, not just tactically.
Never give direct answers - guide them to discover insights."""

config.save()
print("✅ Marketing AI config enhanced")
EOF
```

4. Test enhanced feedback (if possible):
   - Run a test simulation with new prompts
   - Verify feedback is more specific and actionable
   - Check if it feels professional-level

5. Create AI_FEEDBACK_ENHANCEMENT.md:
   - List of configs updated
   - Before/After examples
   - Quality improvements summary

DOMAINS TO PRIORITIZE:
1. Marketing (most used)
2. Programming
3. Business
4. AI/ML
5. Data Science

DELIVERABLE:
- ≥5 AI configs enhanced
- AI_FEEDBACK_ENHANCEMENT.md
- Test results (if tested)

START NOW.
```

---

### **PROMPT 2.3: Arabic Content Quality Pass**

**Copy this prompt to Claude:**

```
Review and improve Arabic translations to ensure they feel native, not machine-translated.

CONTEXT:
- Platform supports Arabic as first-class language
- Many simulations have title_ar, description_ar fields
- Goal: Arabic should feel natural and professional, not translated

YOUR TASK:
1. Audit Arabic coverage:
```bash
python manage.py shell << 'EOF'
from api.simulations.models import SimulationTemplate, DomainSpecialization, CareerJourney

print("\n🌍 ARABIC CONTENT COVERAGE\n")
print("="*70)

# Simulations
total_sims = SimulationTemplate.objects.filter(is_active=True).count()
sims_with_arabic = SimulationTemplate.objects.filter(
    is_active=True,
    title_ar__isnull=False
).exclude(title_ar='').count()

print(f"Simulations with Arabic: {sims_with_arabic}/{total_sims} ({sims_with_arabic/total_sims*100:.1f}%)")

# Specializations
total_specs = DomainSpecialization.objects.count()
specs_with_arabic = DomainSpecialization.objects.exclude(name_ar='').count()

print(f"Specializations with Arabic: {specs_with_arabic}/{total_specs} ({specs_with_arabic/total_specs*100:.1f}%)")

# Career Journeys
total_journeys = CareerJourney.objects.count()
journeys_with_arabic = CareerJourney.objects.exclude(title_ar='').count()

print(f"Career Journeys with Arabic: {journeys_with_arabic}/{total_journeys} ({journeys_with_arabic/total_journeys*100:.1f}%)")

# Sample Arabic content
print("\n📋 SAMPLE ARABIC CONTENT:\n")
for sim in SimulationTemplate.objects.filter(is_active=True, title_ar__isnull=False)[:5]:
    print(f"\nEnglish: {sim.title}")
    print(f"Arabic: {sim.title_ar}")
    print(f"Description (AR): {sim.description_ar[:100]}...")
EOF
```

2. Arabic Quality Criteria:

**❌ Machine Translation Signs**:
- Word-for-word translation
- Unnatural phrasing
- English terminology transliterated poorly
- Passive voice overuse
- No cultural adaptation

**✅ Native Arabic**:
- Natural sentence flow
- Appropriate formality level
- Technical terms handled correctly (keep English or use standard Arabic tech terms)
- Cultural context considered
- Active, engaging language

3. Review sample simulations:
```bash
# Get simulations that might need Arabic improvement
python manage.py shell << 'EOF'
from api.simulations.models import SimulationTemplate

# Top 10 most popular domains
priority_domains = ['marketing', 'programming', 'business', 'ai-ml', 'data']

print("\n🔍 SIMULATIONS NEEDING ARABIC REVIEW:\n")

for domain_slug in priority_domains:
    sims = SimulationTemplate.objects.filter(
        domain__slug=domain_slug,
        is_active=True
    )[:3]
    
    for sim in sims:
        print(f"\n{'='*70}")
        print(f"ID: {sim.id} | Slug: {sim.slug}")
        print(f"English: {sim.title}")
        print(f"Arabic: {sim.title_ar}")
        print(f"\nEnglish Description:")
        print(sim.description[:200])
        print(f"\nArabic Description:")
        print(sim.description_ar[:200] if sim.description_ar else "[MISSING]")
EOF
```

4. For each simulation reviewed:
   - Flag if Arabic is missing
   - Flag if Arabic feels machine-translated
   - Flag if Arabic lacks professional tone
   - Suggest improvements (don't implement - just document)

5. Create ARABIC_QUALITY_REPORT.md:
   - Coverage statistics
   - Quality assessment (Native/Acceptable/Machine-translated/Missing)
   - Top 20 simulations needing Arabic improvement
   - Recommendations for Arabic content strategy

**NOTE**: This prompt is for AUDIT only, not translation. Translation should be done by native Arabic speakers or professional services.

DELIVERABLE:
- ARABIC_QUALITY_REPORT.md
- Priority list for Arabic content work
- Coverage improvement plan

START NOW.
```

---

### **PROMPT 2.4: Specialization Coherence Check**

**Copy this prompt to Claude:**

```
Ensure that simulations within each specialization feel related and form a coherent learning path.

CONTEXT:
- 50 specializations across 10 domains
- Each specialization should have thematically related simulations
- Goal: When user filters by specialization, content should feel intentionally curated

YOUR TASK:
1. Map simulations to specializations:
```bash
python manage.py shell << 'EOF'
from api.simulations.models import SimulationTemplate, DomainSpecialization
from collections import defaultdict

print("\n🎯 SPECIALIZATION → SIMULATION MAPPING\n")
print("="*70)

# Since simulations don't have direct FK to specialization,
# we need to check domain-level groupings

for spec in DomainSpecialization.objects.all()[:20]:  # First 20 specs
    # Get simulations from same domain
    domain_sims = SimulationTemplate.objects.filter(
        domain=spec.domain,
        is_active=True
    )
    
    print(f"\n{spec.name} ({spec.domain.name})")
    print(f"  Domain has {domain_sims.count()} total simulations")
    
    # Check if any simulation titles/descriptions mention specialization keywords
    keywords = spec.name.lower().split()
    related = []
    
    for sim in domain_sims:
        sim_text = f"{sim.title} {sim.description}".lower()
        if any(keyword in sim_text for keyword in keywords if len(keyword) > 4):
            related.append(sim.title)
    
    if related:
        print(f"  Potentially related ({len(related)}):")
        for title in related[:3]:
            print(f"    - {title}")
    else:
        print(f"  ⚠️ No obviously related simulations found")
EOF
```

2. For each major specialization, check coherence:

**Coherence Criteria**:
- **Thematic Unity**: Do simulations share topic/skill focus?
- **Progression**: Do simulations build on each other (beginner → advanced)?
- **Coverage**: Do simulations cover the core skills of this specialization?
- **Authenticity**: Do simulations reflect real work in this specialization?

**Example Analysis**:

```
Specialization: Performance Marketing
Domain: Marketing

Expected simulation themes:
- Paid advertising (Google, Facebook, LinkedIn)
- Landing page optimization
- Conversion rate optimization
- Attribution and analytics
- A/B testing
- Budget allocation
- ROAS optimization

Current simulations:
✅ Facebook Ads Campaign Setup
✅ Google Ads Optimization
✅ Landing Page Conversion Optimization
✅ Multi-Touch Attribution
✅ Retargeting Campaign Strategy
✅ Channel Mix Optimization
❌ Missing: A/B Testing, CRO methodology

Coherence Score: 8/10 (Good thematic unity, minor gaps)
```

3. Analyze top 15 specializations:
   - Performance Marketing
   - Content Marketing
   - SEO & SEM
   - Prompt Engineering
   - Data Analysis
   - Frontend Development
   - User Research
   - Product Discovery
   - Incident Response
   - Leadership
   - Entrepreneurship
   - Rate Setting (Freelancing)
   - Strategy Consulting
   - Email Marketing
   - Backend Development

4. Create SPECIALIZATION_COHERENCE_REPORT.md:
   - Coherence score for each analyzed specialization
   - Gaps identified (missing core topics)
   - Recommendations for better thematic grouping
   - Suggestions for new simulations to improve coherence

ASSESSMENT FRAMEWORK:
- **9-10**: Excellent coherence, comprehensive coverage
- **7-8**: Good coherence, minor gaps
- **5-6**: Acceptable but needs more focused content
- **<5**: Poor coherence, needs restructuring

DELIVERABLE:
- SPECIALIZATION_COHERENCE_REPORT.md
- Top 5 specializations with poor coherence
- Content gap analysis

START NOW.
```

---

### **PHASE 2 COMPLETION CHECKLIST**

After running all 4 prompts, you should have:

- [ ] ENRICHMENT_LOG.md (≥10 simulations improved)
- [ ] AI_FEEDBACK_ENHANCEMENT.md (≥5 configs updated)
- [ ] ARABIC_QUALITY_REPORT.md (audit complete)
- [ ] SPECIALIZATION_COHERENCE_REPORT.md (analysis complete)

**Decision Point**: Quality should now be significantly improved. Proceed to Phase 3 for strategic additions OR Phase 4 for integration.

---

## 📈 **PHASE 3: STRATEGIC EXPANSION** (4 weeks, optional)

**Goal**: Fill real content gaps based on user demand data, not theoretical coverage

**Why This Phase**:
- Data-driven content creation
- Focus on high-impact additions
- Avoid building content nobody needs
- Use admin generation tool for efficiency

**Prerequisites**:
- Phase 1 & 2 complete
- User analytics available (or skip to Phase 4)
- Admin generation tool tested and working

**Success Criteria**:
- [ ] User demand data analyzed
- [ ] Top 10 content gaps filled
- [ ] Simulation type diversity improved
- [ ] Zero critical empty states remain

---

### **PROMPT 3.1: User Demand Analysis**

**Copy this prompt to Claude:**

```
Analyze user behavior data to identify which simulation combinations users actually need.

CONTEXT:
- Phase 1 identified technical coverage gaps
- This phase identifies REAL user demand gaps
- Goal: Build what users want, not what seems theoretically complete

YOUR TASK:
1. Check if analytics are available:
```bash
# Check for user interaction data
python manage.py shell << 'EOF'
from api.simulations.models import SimulationSession, SimulationResult

print("\n📊 USER INTERACTION DATA\n")
print("="*70)

total_sessions = SimulationSession.objects.count()
completed = SimulationSession.objects.filter(status='completed').count()

print(f"Total Simulation Sessions: {total_sessions}")
print(f"Completed Sessions: {completed}")

if total_sessions > 0:
    print(f"Completion Rate: {completed/total_sessions*100:.1f}%")
    
    # Most played simulations
    from django.db.models import Count
    popular = SimulationSession.objects.values(
        'simulation_template__title',
        'simulation_template__domain__name'
    ).annotate(
        play_count=Count('id')
    ).order_by('-play_count')[:10]
    
    print("\n🔥 MOST PLAYED SIMULATIONS:")
    for i, sim in enumerate(popular, 1):
        print(f"{i}. {sim['simulation_template__title']} ({sim['simulation_template__domain__name']})")
        print(f"   Plays: {sim['play_count']}")

# Check for search/filter usage (if logged)
print("\n🔍 SEARCH PATTERNS:")
print("(Analytics data needed - check application logs or analytics platform)")

EOF
```

2. If analytics are available, analyze:
   - Most searched domains
   - Most filtered specializations
   - Difficulty preferences
   - Drop-off points (where users quit)
   - "No results" events (empty states encountered)

3. If analytics are NOT available, use proxy metrics:
```bash
# Infer demand from domain activity and industry trends
python manage.py shell << 'EOF'
print("\n🎯 PROXY DEMAND INDICATORS\n")
print("="*70)

# Assumption: Popular real-world skills = high demand
priority_combos = {
    'High Demand (Assumed)': [
        ('Marketing', 'Performance Marketing', 'intermediate'),
        ('Programming', 'Frontend Development', 'intermediate'),
        ('AI/ML', 'Prompt Engineering', 'beginner'),
        ('Business', 'Entrepreneurship', 'beginner'),
        ('Data', 'Data Analysis', 'intermediate'),
        ('Design', 'User Research', 'intermediate'),
        ('Cybersecurity', 'Incident Response', 'intermediate'),
        ('Soft Skills', 'Leadership', 'beginner'),
        ('Product', 'Product Discovery', 'intermediate'),
        ('Freelancing', 'Rate Setting', 'beginner'),
    ],
    'Medium Demand (Assumed)': [
        ('Marketing', 'SEO & SEM', 'intermediate'),
        ('Programming', 'Backend Development', 'advanced'),
        ('Business', 'Strategy Consulting', 'advanced'),
        ('Data', 'Business Intelligence', 'intermediate'),
        ('Design', 'Visual Design', 'beginner'),
    ],
}

from api.simulations.models import SimulationTemplate
from api.courses.models import Domain

print("\n📊 DEMAND vs SUPPLY ANALYSIS:\n")

for demand_level, combos in priority_combos.items():
    print(f"\n{demand_level}:")
    for domain_name, spec, difficulty in combos:
        try:
            domain = Domain.objects.get(name__icontains=domain_name.split()[0])
            count = SimulationTemplate.objects.filter(
                domain=domain,
                difficulty=difficulty,
                is_active=True
            ).count()
            
            status = "✅" if count >= 5 else "⚠️" if count >= 2 else "❌"
            print(f"  {status} {domain_name} + {difficulty}: {count} simulations")
        except:
            print(f"  ❌ {domain_name} + {difficulty}: Domain not found")
EOF
```

4. Create USER_DEMAND_REPORT.md:
   - Top 10 high-demand combinations
   - Current supply vs estimated demand
   - Priority list for new content
   - Justification for each priority (data or reasoning)

PRIORITIZATION FRAMEWORK:
- **P0**: High demand + Low supply (<3 sims)
- **P1**: High demand + Medium supply (3-5 sims)
- **P2**: Medium demand + Low supply
- **P3**: Low demand (can skip)

DELIVERABLE:
- USER_DEMAND_REPORT.md
- Top 10 content creation priorities
- Estimated ROI for each addition

START NOW.
```

---

### **PROMPT 3.2: Targeted Content Creation**

**Copy this prompt to Claude:**

```
Create high-quality simulations for the top 10 priority combinations identified in user demand analysis.

CONTEXT:
- USER_DEMAND_REPORT.md identified top priorities
- Goal: Fill critical gaps with world-class content
- Use existing seed patterns as templates

YOUR TASK:
1. Load priority list:
```bash
cat USER_DEMAND_REPORT.md | grep -A 20 "Top 10"
```

2. For EACH priority combination:
   a. Create 2-3 new simulations
   b. Follow quality standards from Phase 2
   c. Use domain-appropriate AI config
   d. Ensure Arabic translations included

3. Creation template:
```python
# Example: Create new simulation for high-demand gap
python manage.py shell << 'EOF'
from api.simulations.models import SimulationTemplate, SimulationAIConfig
from api.courses.models import Domain

# Get domain and AI config
domain = Domain.objects.get(slug='marketing')
ai_config = SimulationAIConfig.objects.get(domain='marketing')

# Create simulation
SimulationTemplate.objects.create(
    slug='seo-keyword-research-strategy',
    title='SEO Keyword Research Strategy',
    title_ar='استراتيجية بحث الكلمات المفتاحية لتحسين محركات البحث',
    description='Conduct comprehensive keyword research for a new content marketing campaign. Analyze search volume, competition, and user intent to build a targeted keyword strategy.',
    description_ar='إجراء بحث شامل عن الكلمات المفتاحية لحملة تسويق محتوى جديدة. تحليل حجم البحث والمنافسة ونية المستخدم لبناء استراتيجية كلمات مفتاحية مستهدفة.',
    domain=domain,
    difficulty='intermediate',
    experience_type='scenario',
    interface_type='conversation',
    time_mode='relaxed',
    estimated_minutes=25,
    max_score=100,
    passing_score=70,
    xp_reward=200,
    ai_config=ai_config,
    is_active=True
)

print("✅ New simulation created: SEO Keyword Research Strategy")
EOF
```

4. Use seed file pattern for efficiency:
   - Read existing seed file for the domain
   - Copy structure for consistency
   - Adapt content for new simulation
   - Maintain quality standards

5. Quality checklist for each new simulation:
   - [ ] Clear learning objectives
   - [ ] Realistic scenario (depth ≥7)
   - [ ] Appropriate difficulty level
   - [ ] Professional terminology
   - [ ] Arabic translation included
   - [ ] Linked to correct domain
   - [ ] AI config assigned
   - [ ] XP rewards calibrated

6. Create CONTENT_CREATION_LOG.md:
   - List of new simulations created
   - Which gap each fills
   - Quality self-assessment
   - Time spent per simulation

TARGET: Create 20-30 new simulations across top 10 priorities

DELIVERABLE:
- 20-30 new simulations in database
- CONTENT_CREATION_LOG.md
- Updated coverage analysis

START NOW.
```

---

### **PROMPT 3.3: Simulation Type Diversification**

**Copy this prompt to Claude:**

```
Increase diversity of simulation types beyond "scenario" to include Debug, Mission, Case Study, Interactive Project types.

CONTEXT:
- Currently ~90% of simulations are type="scenario"
- Other types (debug, mission, case_study) are underutilized
- Goal: Create variety for different learning styles

YOUR TASK:
1. Audit current type distribution:
```bash
python manage.py shell << 'EOF'
from api.simulations.models import SimulationTemplate
from collections import Counter

types = [sim.experience_type for sim in SimulationTemplate.objects.filter(is_active=True)]
distribution = Counter(types)

print("\n🎭 SIMULATION TYPE DISTRIBUTION\n")
print("="*70)

total = sum(distribution.values())
for sim_type, count in distribution.most_common():
    pct = (count/total)*100
    print(f"{sim_type:20} {count:3} simulations ({pct:.1f}%)")

print(f"\nTotal: {total}")
EOF
```

2. Define each type and create examples:

**Type Definitions**:

**Scenario** (Current majority):
- Narrative-driven decisions
- Multiple phases with choices
- Consequence-based learning
- Use for: Strategy, management, soft skills

**Debug Challenge**:
- Code or system has errors
- User must identify and fix
- Technical problem-solving
- Use for: Programming, data, cybersecurity

**Mission**:
- Goal-oriented task with constraints
- Time/resource limited
- Clear success criteria
- Use for: Project-based work, campaigns

**Case Study**:
- Real-world situation analysis
- No single right answer
- Research and recommendation
- Use for: Business, consulting, analysis

**Interactive Project**:
- Build something from scratch
- Step-by-step creation
- Deliverable at end
- Use for: Design, development, content

3. Create 2-3 simulations for each underused type:

```python
# Example: Create Debug Challenge
python manage.py shell << 'EOF'
from api.simulations.models import SimulationTemplate, SimulationAIConfig
from api.courses.models import Domain

domain = Domain.objects.get(slug='programming')
ai_config = SimulationAIConfig.objects.get(domain='programming')

SimulationTemplate.objects.create(
    slug='debug-api-authentication-flow',
    title='Debug: API Authentication Flow',
    title_ar='تصحيح: تدفق مصادقة API',
    description='An API authentication system is failing for certain users. Debug the issue by analyzing logs, testing endpoints, and identifying the root cause.',
    description_ar='نظام مصادقة API يفشل لبعض المستخدمين. قم بتصحيح المشكلة عن طريق تحليل السجلات واختبار نقاط النهاية وتحديد السبب الجذري.',
    domain=domain,
    difficulty='intermediate',
    experience_type='debug',
    interface_type='dashboard',
    time_mode='time_pressure',
    estimated_minutes=30,
    max_score=100,
    passing_score=75,
    xp_reward=250,
    ai_config=ai_config,
    is_active=True
)
print("✅ Created: Debug Challenge")
EOF
```

4. Target distribution (goal):
- Scenario: 60% (down from 90%)
- Debug: 15% (up from 5%)
- Mission: 15% (up from 3%)
- Case Study: 5% (new)
- Interactive Project: 5% (new)

5. Create TYPE_DIVERSIFICATION_LOG.md:
   - New simulations by type
   - Updated distribution
   - Type-specific quality notes

TARGET: Create 15-20 non-scenario simulations

DELIVERABLE:
- 15-20 new diverse-type simulations
- TYPE_DIVERSIFICATION_LOG.md
- Updated type distribution (closer to target)

START NOW.
```

---

### **PHASE 3 COMPLETION CHECKLIST**

After running all 3 prompts, you should have:

- [ ] USER_DEMAND_REPORT.md (priorities identified)
- [ ] CONTENT_CREATION_LOG.md (20-30 new simulations)
- [ ] TYPE_DIVERSIFICATION_LOG.md (15-20 diverse types)
- [ ] Total simulation count: 152 → 185-200

**Decision Point**: Content library is now comprehensive. Proceed to Phase 4 for ecosystem integration.

---

## 🔗 **PHASE 4: ECOSYSTEM INTEGRATION** (6 weeks)

**Goal**: Connect simulations with courses, Masar, roadmaps, and bundles to create unified learning experience

**Why This Phase**:
- Simulations currently isolated from rest of platform
- Integration creates seamless learning journeys
- Increases simulation discovery and usage
- Fulfills "unified ecosystem" requirement

**Prerequisites**:
- Phase 1 & 2 complete (quality foundation)
- Cross-team coordination (courses team, Masar team)
- Product requirements for integration UX

**Success Criteria**:
- [ ] Simulations linked to relevant courses in UI
- [ ] Masar recommends simulations based on user goals
- [ ] Roadmaps include simulation milestones
- [ ] Bundle UI shows included simulations
- [ ] Integration tested end-to-end

---

### **PROMPT 4.1: Course-Simulation Linking**

**Copy this prompt to Claude:**

```
Create bidirectional links between courses and simulations, then build UI to display them.

CONTEXT:
- SimulationTemplate has `course` FK (relationship exists in models)
- Need to identify which simulations are capstone/practice for which courses
- Need UI to show "Complete this simulation" in course syllabus

YOUR TASK:
1. Audit current course-simulation relationships:
```bash
python manage.py shell << 'EOF'
from api.simulations.models import SimulationTemplate
from api.courses.models import Course

# Check existing links
sims_with_course = SimulationTemplate.objects.filter(
    course__isnull=False,
    is_active=True
).count()

total_sims = SimulationTemplate.objects.filter(is_active=True).count()
total_courses = Course.objects.filter(status='published').count()

print("\n🔗 COURSE-SIMULATION LINKS\n")
print("="*70)
print(f"Simulations linked to courses: {sims_with_course}/{total_sims}")
print(f"Total published courses: {total_courses}")

if sims_with_course > 0:
    print("\n📚 EXISTING LINKS:")
    for sim in SimulationTemplate.objects.filter(course__isnull=False, is_active=True)[:10]:
        print(f"  - {sim.title}")
        print(f"    → Course: {sim.course.title}")
        print(f"    → Capstone: {sim.is_capstone}")
EOF
```

2. Create linking strategy:

**Link Types**:
- **Capstone Simulation**: Final project for course completion
- **Practice Simulation**: Reinforces specific lesson/module
- **Optional Simulation**: Extra practice, not required

**Linking Criteria**:
- Domain match (course.category.domain == simulation.domain)
- Difficulty match (course.difficulty ~= simulation.difficulty)
- Topic relevance (keywords in titles/descriptions)

3. Propose links for top 20 courses:
```bash
python manage.py shell << 'EOF'
from api.simulations.models import SimulationTemplate
from api.courses.models import Course

print("\n🎯 PROPOSED COURSE-SIMULATION LINKS\n")
print("="*70)

# Get top courses (by enrollment or recent)
top_courses = Course.objects.filter(status='published').order_by('-created_at')[:20]

for course in top_courses:
    print(f"\n📚 {course.title}")
    print(f"   Domain: {course.category.domain.name if course.category.domain else 'N/A'}")
    print(f"   Difficulty: {course.difficulty}")
    
    # Find matching simulations
    if course.category.domain:
        matches = SimulationTemplate.objects.filter(
            domain=course.category.domain,
            difficulty=course.difficulty,
            is_active=True,
            course__isnull=True  # Not already linked
        )[:3]
        
        if matches:
            print(f"   Suggested simulations:")
            for sim in matches:
                print(f"     - {sim.title} ({sim.difficulty})")
        else:
            print(f"   ⚠️ No matching simulations found")
EOF
```

4. Create COURSE_SIMULATION_LINKS.md:
   - Proposed links for each major course
   - Link type (capstone/practice/optional)
   - Justification for each link
   - SQL/Python script to apply links

5. Design UI integration points:

**Frontend Changes Needed**:

a. **Course Detail Page** (`frontend/src/pages/CourseDetail.tsx`):
```tsx
// Add section showing linked simulations
<section className="course-simulations">
  <h3>Practice Simulations</h3>
  {course.simulations.map(sim => (
    <SimulationCard 
      key={sim.id}
      simulation={sim}
      type={sim.link_type} // capstone/practice
    />
  ))}
</section>
```

b. **Course Player Page** (`frontend/src/pages/CoursePlayer.tsx`):
```tsx
// Show simulation prompt after lesson completion
{lessonCompleted && lesson.simulation && (
  <SimulationPrompt 
    simulation={lesson.simulation}
    ctaText="Practice what you learned"
  />
)}
```

c. **Simulation Detail Page** (add "Part of X course" badge):
```tsx
{simulation.course && (
  <Badge>
    Part of: <Link to={`/courses/${simulation.course.id}`}>
      {simulation.course.title}
    </Link>
  </Badge>
)}
```

6. Create COURSE_INTEGRATION_PLAN.md:
   - Backend changes needed (if any)
   - Frontend components to modify
   - API endpoints to add/update
   - UI mockups or descriptions

DELIVERABLE:
- COURSE_SIMULATION_LINKS.md (proposed links)
- COURSE_INTEGRATION_PLAN.md (implementation plan)
- Estimated effort: X days

DO NOT IMPLEMENT CODE. This prompt is for PLANNING only.

START NOW.
```

---

### **PROMPT 4.2: Masar Simulation Recommendations**

**Copy this prompt to Claude:**

```
Design integration between Masar AI and simulations so Masar can recommend simulations based on user goals.

CONTEXT:
- Masar is the AI career guidance chatbot
- Users express learning goals to Masar
- Masar should recommend relevant simulations as practice
- Integration point: Masar's recommendation engine

YOUR TASK:
1. Understand Masar architecture:
```bash
# Find Masar-related files
find . -name "*masar*" -o -name "*ai_workspace*" -type f | head -20

# Check Masar service/views
ls -la backend/api/ai_workspace/
ls -la frontend/src/pages/*Masar* frontend/src/pages/*AI* 2>/dev/null
```

2. Read Masar implementation:
```bash
# Read key files (adjust paths as needed)
cat backend/api/ai_workspace/views.py | head -100
cat backend/api/ai_workspace/serializers.py | head -50
```

3. Design recommendation system:

**Recommendation Triggers**:
- User says: "I want to learn X"
- User completes a course
- User asks: "How can I practice X?"
- User is stuck on concept

**Recommendation Logic**:
```python
# Pseudo-code for Masar recommendation
def recommend_simulations(user_goal, user_level):
    # Parse goal to extract domain/skill
    domain = extract_domain(user_goal)  # "marketing"
    skill = extract_skill(user_goal)     # "performance marketing"
    
    # Get user's current level
    difficulty = map_level_to_difficulty(user_level)  # beginner/intermediate/advanced
    
    # Query simulations
    simulations = SimulationTemplate.objects.filter(
        domain__slug=domain,
        difficulty=difficulty,
        is_active=True
    )
    
    # If specialization detected, filter further
    if skill:
        specialization = DomainSpecialization.objects.filter(
            domain__slug=domain,
            name__icontains=skill
        ).first()
        
        # Rank by relevance (keyword matching, past user completions, etc.)
        simulations = rank_by_relevance(simulations, skill)
    
    return simulations[:3]  # Top 3 recommendations
```

4. Design conversation flow:

**Example 1**:
```
User: "I want to learn performance marketing"
Masar: "Great! I can help you with that. I recommend starting with these courses:
       - [Course 1]
       - [Course 2]
       
       You can also practice immediately with these simulations:
       🎮 Facebook Ads Campaign Setup (Beginner, 20min)
       🎮 Landing Page Conversion Optimization (Intermediate, 25min)
       
       Would you like to try a simulation now or start with a course?"
```

**Example 2**:
```
User: "How do I get better at debugging?"
Masar: "Let me recommend some practice:
       
       🔧 Debug Challenges:
       - API Authentication Flow (Intermediate)
       - Memory Leak Investigation (Advanced)
       
       These simulations will give you hands-on debugging experience.
       Try one and I'll be here to help if you get stuck!"
```

5. Integration points to modify:

**Backend** (Masar AI service):
- Add `get_simulation_recommendations()` function
- Update Masar prompt to include simulation awareness
- Add simulation data to Masar's context

**Frontend** (Masar UI):
- Render simulation recommendations as cards
- Add "Start Simulation" CTA
- Track recommendation → start conversion

6. Create MASAR_INTEGRATION_DESIGN.md:
   - Recommendation algorithm
   - Conversation flow examples
   - Backend changes needed
   - Frontend UI changes
   - API contracts
   - Testing plan

DELIVERABLE:
- MASAR_INTEGRATION_DESIGN.md
- Pseudo-code for recommendation logic
- UI flow descriptions

DO NOT IMPLEMENT. This is DESIGN phase.

START NOW.
```

---

### **PROMPT 4.3: Roadmap Integration**

**Copy this prompt to Claude:**

```
Design how simulations fit into learning roadmaps as milestones or checkpoints.

CONTEXT:
- Platform has career roadmaps (learning paths)
- Roadmaps have phases/milestones
- Simulations should appear as "checkpoints" in roadmap
- Completing simulation = milestone progress

YOUR TASK:
1. Understand roadmap architecture:
```bash
# Find roadmap-related files
find . -name "*roadmap*" -o -name "*career*" -type f | grep -v node_modules | head -20

# Check models
grep -r "class.*Roadmap" backend/api/*/models.py
grep -r "class.*CareerPath" backend/api/*/models.py
```

2. Read roadmap implementation:
```bash
# Check if roadmaps exist
python manage.py shell << 'EOF'
from api.careers.models import *

# List models
print("Career models:")
from django.apps import apps
for model in apps.get_app_config('careers').get_models():
    print(f"  - {model.__name__}")
EOF
```

3. Design integration approach:

**Option A: Simulations as Roadmap Nodes**
```
Roadmap: "Full-Stack Developer"
├─ Phase 1: Frontend Basics
│  ├─ Course: HTML/CSS Fundamentals
│  ├─ Course: JavaScript Basics
│  └─ 🎮 Simulation: Build a Landing Page (Checkpoint)
├─ Phase 2: React Development
│  ├─ Course: React Fundamentals
│  ├─ Course: State Management
│  └─ 🎮 Simulation: Debug React Performance Issue (Checkpoint)
└─ Phase 3: Backend & APIs
   ├─ Course: Node.js
   ├─ Course: Database Design
   └─ 🎮 Simulation: Build REST API (Capstone)
```

**Option B: Simulations as Optional Practice**
```
Roadmap phase shows:
- Required: Courses
- Optional: Simulations for practice
- User can skip simulations but encouraged to try
```

**Option C: Simulation-Based Gating**
```
- Must complete simulation to unlock next phase
- Ensures hands-on practice before advancing
- Higher engagement but more friction
```

4. Recommend approach based on:
   - User progression philosophy (gated vs open)
   - Current roadmap structure
   - Simulation completion rates (if data available)

5. Design UI integration:

**Roadmap Page Changes**:
```tsx
// Show simulation checkpoints
<RoadmapPhase phase={phase}>
  {phase.courses.map(course => <CourseNode {...course} />)}
  
  {phase.simulation && (
    <SimulationCheckpoint 
      simulation={phase.simulation}
      status={userProgress.simulationStatus}
      required={phase.simulationRequired}
    />
  )}
</RoadmapPhase>
```

**Progress Tracking**:
```tsx
// Update progress when simulation completed
{
  coursesCompleted: 3/3,
  simulationsCompleted: 1/1,
  phaseProgress: 100%,
  readyForNextPhase: true
}
```

6. Create ROADMAP_INTEGRATION_DESIGN.md:
   - Chosen integration approach
   - UI mockups or descriptions
   - Backend schema changes (if needed)
   - Progress tracking logic
   - Migration plan for existing roadmaps

DELIVERABLE:
- ROADMAP_INTEGRATION_DESIGN.md
- Approach recommendation with rationale
- Implementation estimate

DO NOT IMPLEMENT. Design phase only.

START NOW.
```

---

### **PROMPT 4.4: Bundle UI Implementation**

**Copy this prompt to Claude:**

```
Design and implement UI for showing simulations within course bundles.

CONTEXT:
- Bundle models exist: Bundle, UserBundle, BundleFeature
- Bundles can include courses AND simulations
- Need UI to show: "This bundle includes X simulations"
- Need UI to track: simulation completion within bundle

YOUR TASK:
1. Check bundle implementation status:
```bash
# Check bundle models
cat backend/api/bundles/models.py | grep -A 20 "class Bundle"

# Check bundle serializers
cat backend/api/bundles/serializers.py | head -50

# Check if simulations FK exists in Bundle
python manage.py shell << 'EOF'
from api.bundles.models import Bundle

# Check Bundle fields
print("Bundle model fields:")
for field in Bundle._meta.get_fields():
    print(f"  - {field.name}: {field.__class__.__name__}")

# Check if any bundles exist
bundles = Bundle.objects.all()
print(f"\nTotal bundles: {bundles.count()}")

if bundles.exists():
    for bundle in bundles[:3]:
        print(f"\nBundle: {bundle.title}")
        print(f"  Courses: {bundle.courses.count()}")
        print(f"  Simulations: {bundle.simulations.count()}")
EOF
```

2. Design bundle page UI:

**Bundle Detail Page Structure**:
```tsx
<BundleDetailPage>
  {/* Hero Section */}
  <BundleHero 
    title={bundle.title}
    description={bundle.description}
    price={bundle.price}
    totalContent={bundle.courses.length + bundle.simulations.length}
  />
  
  {/* What's Included Tabs */}
  <Tabs>
    <Tab label={`Courses (${bundle.courses.length})`}>
      {bundle.courses.map(course => (
        <CourseCard course={course} />
      ))}
    </Tab>
    
    <Tab label={`Simulations (${bundle.simulations.length})`}>
      {bundle.simulations.map(sim => (
        <SimulationCard 
          simulation={sim}
          bundleId={bundle.id}
          userProgress={getUserProgress(sim.id)}
        />
      ))}
    </Tab>
    
    <Tab label="Learning Path">
      <BundleLearningPath 
        courses={bundle.courses}
        simulations={bundle.simulations}
      />
    </Tab>
  </Tabs>
  
  {/* Progress Tracking (if user owns bundle) */}
  {userOwnsBundle && (
    <BundleProgress 
      coursesCompleted={3}
      coursesTotal={5}
      simulationsCompleted={2}
      simulationsTotal={7}
    />
  )}
</BundleDetailPage>
```

3. Design bundle card (catalog view):
```tsx
<BundleCard>
  <BundleImage src={bundle.thumbnail} />
  <BundleTitle>{bundle.title}</BundleTitle>
  <BundleStats>
    <Stat icon="📚">{bundle.courses.length} courses</Stat>
    <Stat icon="🎮">{bundle.simulations.length} simulations</Stat>
    <Stat icon="⏱️">{bundle.estimated_hours}h total</Stat>
  </BundleStats>
  <BundlePrice>{bundle.price}</BundlePrice>
  <BuyButton />
</BundleCard>
```

4. Implementation tasks:

**Backend**:
- [ ] Verify Bundle.simulations ManyToMany exists
- [ ] Add simulation count to BundleSerializer
- [ ] Add user progress for simulations in UserBundleSerializer
- [ ] Test API endpoint: `/api/v1/bundles/{id}/` includes simulations

**Frontend**:
- [ ] Create/update `BundleDetail.tsx` page
- [ ] Add simulation tab to bundle page
- [ ] Add simulation progress tracking
- [ ] Update bundle card to show simulation count
- [ ] Add "Start Simulation" CTA from bundle page

5. Create BUNDLE_UI_IMPLEMENTATION_PLAN.md:
   - UI component tree
   - API changes needed (if any)
   - File changes:
     - `frontend/src/pages/BundleDetail.tsx`
     - `frontend/src/components/BundleCard.tsx`
     - `backend/api/bundles/serializers.py` (maybe)
   - Testing checklist
   - Estimated effort

6. If API changes are needed, include them:
```python
# Example serializer update
class BundleSerializer(serializers.ModelSerializer):
    simulations = SimulationTemplateSerializer(many=True, read_only=True)
    simulation_count = serializers.SerializerMethodField()
    
    def get_simulation_count(self, obj):
        return obj.simulations.filter(is_active=True).count()
    
    class Meta:
        model = Bundle
        fields = ['id', 'title', 'simulations', 'simulation_count', ...]
```

DELIVERABLE:
- BUNDLE_UI_IMPLEMENTATION_PLAN.md
- Component specifications
- Implementation checklist

This can be IMPLEMENTED or remain as design (your choice).

START NOW.
```

---

### **PHASE 4 COMPLETION CHECKLIST**

After running all 4 prompts, you should have:

- [ ] COURSE_SIMULATION_LINKS.md + COURSE_INTEGRATION_PLAN.md
- [ ] MASAR_INTEGRATION_DESIGN.md
- [ ] ROADMAP_INTEGRATION_DESIGN.md
- [ ] BUNDLE_UI_IMPLEMENTATION_PLAN.md

**Decision Point**: 
- If all 4 plans approved → Proceed to implementation
- If cross-team coordination needed → Schedule integration sprint
- If resource constrained → Prioritize 1-2 integrations for v2.0

---

## 🎯 **EXECUTION ROADMAP**

### **Immediate (v1.0 Stabilization)**
- Run Phase 1 (2 weeks)
- Run Phase 2 (3 weeks)
- **Total: 5 weeks**

### **Near-term (v2.0 Enhancement)**
- Optionally run Phase 3 (4 weeks) if user data shows demand
- Run Phase 4 design (2 weeks)
- **Total: +6 weeks**

### **Mid-term (v2.0 Implementation)**
- Implement Phase 4 integrations (4 weeks)
- Cross-team coordination (2 weeks)
- Testing and iteration (2 weeks)
- **Total: +8 weeks**

### **Long-term (v3.0 Advanced Features)**
- Continuous narrative system
- Full dynamic generation
- Advanced analytics
- Mobile apps
- *Not defined in this document*

---

## 📊 **ESTIMATED EFFORT**

| Phase | Duration | Complexity | Resources |
|-------|----------|------------|-----------|
| Phase 1 | 2 weeks | Low | 1 person |
| Phase 2 | 3 weeks | Medium | 1-2 people |
| Phase 3 | 4 weeks | Medium | 1-2 people + content |
| Phase 4 Design | 2 weeks | Medium | 1 person |
| Phase 4 Implementation | 4 weeks | High | 2-3 people + cross-team |

**Minimum v2.0**: Phase 1 + 2 + 4 = 9 weeks  
**Complete v2.0**: All phases = 15 weeks  

---

## ✅ **SUCCESS METRICS**

### **Phase 1 Success**:
- All 7 journeys validated
- Quality scores ≥7 for ≥80% of simulations
- <5% critical empty states

### **Phase 2 Success**:
- Quality scores improve by ≥15%
- All P0 issues resolved
- Specialization coherence ≥7/10

### **Phase 3 Success** (optional):
- 20-30 high-demand simulations added
- Type distribution closer to 60/15/15/5/5 target
- Zero P0 empty states remain

### **Phase 4 Success**:
- All integration designs approved
- ≥2 integrations implemented
- End-to-end testing passed

---

## 🚀 **GETTING STARTED**

1. Copy **PROMPT 1.1** to Claude and run
2. Wait for output, then run **PROMPT 1.2**
3. Continue through Phase 1
4. Review all Phase 1 reports
5. Decide whether to continue to Phase 2 or fix critical issues
6. Repeat for subsequent phases

---

**END OF PHASED EXECUTION PLAN**

Each prompt is designed to be self-contained and executable. Run them sequentially for best results.
