# Simulation Improvement Plan

## Issues Identified

### 1. Static Scenarios
- Guided mode simulations are mostly static
- Limited randomization/variation
- Low replay value

### 2. Quality Consistency
- Uneven difficulty calibration
- Some simulations lack depth
- AI feedback quality varies

### 3. Integration Gaps
- Simulations not linked to specific courses
- No course capstone simulations
- Not integrated into career roadmaps
- Bundle support exists in model but not implemented

---

## Implementation Plan

### Phase 1: Dynamic Scenario Generation (Static → Dynamic)

#### 1.1 Enhanced Randomization System
**File**: `backend/services/simulation_ai_service.py`

Add dynamic scenario generation methods:
- `generate_scenario_variations()` - Create multiple versions of the same scenario
- `generate_random_events()` - Trigger context-aware random events
- `generate_adaptive_difficulty()` - Adjust difficulty based on learner performance

**Key Features**:
- Scenario templates with multiple variations
- Random event triggers based on context
- Adaptive difficulty based on real-time performance

#### 1.2 Dynamic Phase Generation
**File**: `backend/api/simulations/models.py`

Add new model: `DynamicPhaseTemplate`
- Template for generating phases dynamically
- Contains phase templates with multiple variations
- Supports context-aware phase selection

#### 1.3 Random Event System
**File**: `backend/api/simulations/models.py`

Enhance `SimulationPhase` model:
- Add `random_event_chances` field (JSON)
- Add `event_trigger_conditions` field (JSON)
- Add `event_responses` field (JSON)

---

### Phase 2: Quality Consistency Measures

#### 2.1 Quality Scoring for Simulations
**File**: `backend/services/simulation_quality_service.py` (NEW)

Create new quality assurance service for simulations:
- Difficulty calibration scoring
- Depth analysis (phases, choices, consequences)
- AI feedback quality metrics
- Consistency checks across simulations

**Scoring Components**:
- Phase variety (0-25 points)
- Choice diversity (0-25 points)
- Consequence depth (0-25 points)
- AI prompt quality (0-25 points)

#### 2.2 Difficulty Calibration System
**File**: `backend/services/simulation_quality_service.py`

Implement difficulty calibration:
- Beginner: Clear guidance, fewer choices, simpler consequences
- Intermediate: Moderate guidance, balanced choices, complex consequences
- Advanced: Minimal guidance, many choices, multi-layer consequences

#### 2.3 AI Feedback Quality Monitoring
**File**: `backend/services/simulation_quality_service.py`

Add quality monitoring:
- Feedback completeness check
- Feedback specificity scoring
- Feedback actionability rating
- Consistency with rubric

---

### Phase 3: Course Integration

#### 3.1 Course-Simulation Linking
**File**: `backend/api/simulations/models.py`

Enhance `SimulationTemplate` model:
- Already has `course` FK (line 255-260)
- Add `course_module` FK for module-level integration
- Add `lesson_alignment` field for lesson-specific simulations

#### 3.2 Capstone Simulation System
**File**: `backend/api/simulations/models.py`

Enhance `SimulationTemplate` model:
- Already has `is_capstone` field (line 261-263)
- Add `capstone_requirements` field (JSON)
- Add `capstone_prerequisites` field (JSON)

#### 3.3 Course Integration API
**File**: `backend/api/simulations/views.py`

Add new viewset: `CourseSimulationViewSet`
- Get simulations for a course
- Get capstone simulation for a course
- Get module-aligned simulations

---

### Phase 4: Career Roadmap Integration

#### 4.1 Enhanced Career Journey System
**File**: `backend/api/simulations/models.py`

Enhance `CareerJourney` model:
- Already exists (lines 713-851)
- Add `roadmap_alignment` field
- Add `skill_progression` field (JSON)

#### 4.2 Roadmap Milestone Integration
**File**: `backend/api/careers/models.py`

Enhance `RoadmapMilestone` model:
- Already has `simulation` FK (lines 120-127)
- Add `simulation_difficulty_override` field
- Add `simulation_context` field (JSON)

#### 4.3 Career Journey Progression
**File**: `backend/api/simulations/views.py`

Add new viewset: `CareerJourneySimulationViewSet`
- Get journey simulations by week
- Get next simulation in journey
- Get milestone completion status

---

### Phase 5: Bundle Support Implementation

#### 5.1 Bundle Model
**File**: `backend/api/bundles/models.py` (NEW)

Create new bundle app:
```python
class Bundle(models.Model):
    name = models.CharField(max_length=200)
    description = models.TextField()
    courses = models.ManyToManyField('courses.Course', blank=True)
    simulations = models.ManyToManyField('simulations.SimulationTemplate', blank=True)
    career_journeys = models.ManyToManyField('simulations.CareerJourney', blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    discount_percentage = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
```

#### 5.2 Bundle API
**File**: `backend/api/bundles/views.py` (NEW)

Create bundle viewset:
- List bundles
- Get bundle details
- Purchase bundle
- Get bundle progress

#### 5.3 Bundle User Progress
**File**: `backend/api/bundles/models.py`

Create `UserBundle` model:
- Track user bundle purchases
- Track bundle progress
- Track completion status

---

## Implementation Order

1. **Phase 1: Dynamic Scenario Generation** (Week 1-2)
   - Add randomization system
   - Create dynamic phase templates
   - Implement random event system

2. **Phase 2: Quality Consistency** (Week 3)
   - Create simulation quality service
   - Implement difficulty calibration
   - Add AI feedback monitoring

3. **Phase 3: Course Integration** (Week 4)
   - Enhance course-simulation linking
   - Implement capstone system
   - Create course integration API

4. **Phase 4: Career Roadmap Integration** (Week 5)
   - Enhance career journey system
   - Integrate with roadmap milestones
   - Create career journey progression API

5. **Phase 5: Bundle Support** (Week 6)
   - Create bundle app and models
   - Implement bundle API
   - Add bundle user progress tracking

---

## Files to Create/Modify

### New Files
- `backend/services/simulation_quality_service.py`
- `backend/api/bundles/models.py`
- `backend/api/bundles/views.py`
- `backend/api/bundles/serializers.py`
- `backend/api/bundles/urls.py`

### Modified Files
- `backend/api/simulations/models.py`
- `backend/api/simulations/views.py`
- `backend/api/simulations/serializers.py`
- `backend/api/simulations/urls.py`
- `backend/services/simulation_ai_service.py`
- `backend/api/careers/models.py`

---

## Testing Strategy

### Unit Tests
- Test random scenario generation
- Test quality scoring
- Test course-simulation linking
- Test career journey progression
- Test bundle functionality

### Integration Tests
- Test end-to-end simulation flow
- Test course-simulation integration
- Test career journey completion
- Test bundle purchase and progress

### Quality Assurance
- Test difficulty calibration across domains
- Test AI feedback quality consistency
- Test random event variety
- Test career journey progression

---

## Success Metrics

### Static Scenarios → Dynamic
- [ ] 80% of simulations have at least 3 variations
- [ ] Random events trigger in 50% of sessions
- [ ] Replay value increases by 40%

### Quality Consistency
- [ ] 90% of simulations meet quality threshold (70/100)
- [ ] Difficulty calibration error < 10%
- [ ] AI feedback quality score > 80%

### Integration
- [ ] 100% of courses have linked simulations
- [ ] 50% of career journeys have capstone simulations
- [ ] Bundle support fully functional

### Bundle Support
- [ ] 5+ bundles created
- [ ] Bundle purchase flow working
- [ ] Bundle progress tracking functional