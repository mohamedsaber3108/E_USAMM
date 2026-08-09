# Simulation Quality Standards

## Minimum Requirements for Production

### Narrative Quality
- [ ] Context is clear within 2 sentences
- [ ] Learner role and responsibilities explicitly stated
- [ ] Stakes/consequences are evident
- [ ] Scenario feels realistic (no cartoon villains or absurd situations)

### Decision Design
- [ ] Each choice has distinct trade-offs (no obvious "right" answer)
- [ ] Choices reflect real-world complexity
- [ ] At least 3 options per decision (when using structured choices)
- [ ] Consequences are logical and traceable

### AI Feedback
- [ ] Feedback references specific decision details
- [ ] Explains WHY a choice was good/bad
- [ ] Provides actionable improvement suggestions
- [ ] Avoids generic praise ("Good job!")

### Progression
- [ ] Difficulty escalates appropriately across phases
- [ ] Each phase builds on previous decisions
- [ ] Final outcome feels earned, not arbitrary
- [ ] Replay value exists (different paths yield different insights)

### Technical
- [ ] No broken links or missing data
- [ ] Arabic content is natural (not machine-translated word salad)
- [ ] Time limits (if present) are calibrated to actual completion time
- [ ] XP rewards align with simulation length and difficulty

### Domain Authenticity
- [ ] Terminology is correct for the profession
- [ ] Scenarios reflect current industry practices
- [ ] Metrics/KPIs match real-world standards
- [ ] No outdated references (tools, platforms, methods)

---

## Quality Scoring Rubric

### 1. Narrative Quality (25 points max)

| Score | Criteria |
|-------|----------|
| 25 | Exceptional - Immersive, realistic, clear context within 2 sentences |
| 20 | Good - Realistic scenario with minor clarity issues |
| 15 | Fair - Context is somewhat clear but lacks detail |
| 10 | Poor - Confusing context, unrealistic elements |
| 0 | Unacceptable - No clear context or role |

### 2. Decision Design (25 points max)

| Score | Criteria |
|-------|----------|
| 25 | Exceptional - 3+ meaningful choices with clear trade-offs |
| 20 | Good - 2-3 choices with some trade-offs |
| 15 | Fair - Choices lack clear differentiation |
| 10 | Poor - Obvious "right" answer, no real decision |
| 0 | Unacceptable - No meaningful choices |

### 3. AI Feedback (20 points max)

| Score | Criteria |
|-------|----------|
| 20 | Exceptional - Specific, actionable feedback with improvement suggestions |
| 15 | Good - Feedback explains why but lacks specific suggestions |
| 10 | Fair - Generic feedback ("Good job!") |
| 5 | Poor - Inaccurate or confusing feedback |
| 0 | Unacceptable - No feedback provided |

### 4. Progression (15 points max)

| Score | Criteria |
|-------|----------|
| 15 | Exceptional - Clear difficulty escalation, builds on previous phases |
| 10 | Good - Some progression but not always logical |
| 5 | Fair - Difficulty doesn't escalate consistently |
| 0 | Poor - Random difficulty or no progression |

### 5. Technical Quality (15 points max)

| Score | Criteria |
|-------|----------|
| 15 | Exceptional - No technical issues, Arabic is natural |
| 10 | Good - Minor technical issues, Arabic needs review |
| 5 | Fair - Several technical issues |
| 0 | Poor - Multiple broken elements |

### 6. Domain Authenticity (10 points max)

| Score | Criteria |
|-------|----------|
| 10 | Exceptional - Industry-standard terminology and practices |
| 7 | Good - Mostly accurate with minor issues |
| 5 | Fair - Some outdated or incorrect references |
| 0 | Poor - Multiple accuracy issues |

---

## Quality Thresholds

| Quality Level | Minimum Score | Requirements |
|---------------|---------------|--------------|
| **Production** | 85/100 | All core requirements met |
| **Beta** | 70/100 | Minor issues acceptable |
| **Alpha** | 50/100 | Major issues acceptable for testing |
| **Draft** | <50/100 | Needs significant work |

---

## Automated Quality Checks

### Pre-Deployment Checklist

- [ ] All simulations have at least 2 phases
- [ ] All simulations have at least 2 decision points
- [ ] All simulations have defined endings
- [ ] All simulations have AI config assigned
- [ ] All simulations have difficulty level set
- [ ] All simulations have estimated time set
- [ ] All simulations have XP reward set
- [ ] All simulations have passing score set
- [ ] All Arabic fields are populated
- [ ] No simulations have empty titles
- [ ] No simulations have empty descriptions

### Automated Scoring

```python
# Pseudocode for automated quality scoring
def calculate_quality_score(simulation):
    score = 0
    
    # Narrative Quality (25 pts)
    if len(simulation.description) >= 50:
        score += 10
    if simulation.learner_role:
        score += 10
    if simulation.scenario_context:
        score += 5
    
    # Decision Design (25 pts)
    decision_count = count_decisions(simulation)
    if decision_count >= 3:
        score += 25
    elif decision_count >= 2:
        score += 15
    elif decision_count >= 1:
        score += 5
    
    # AI Feedback (20 pts)
    if simulation.ai_config:
        score += 20
    elif simulation.evaluation_criteria:
        score += 15
    else:
        score += 5
    
    # Progression (15 pts)
    phase_count = count_phases(simulation)
    if phase_count >= 4:
        score += 15
    elif phase_count >= 3:
        score += 10
    elif phase_count >= 2:
        score += 5
    
    # Technical (15 pts)
    if simulation.time_mode and simulation.xp_reward and simulation.passing_score:
        score += 15
    elif simulation.time_mode and simulation.xp_reward:
        score += 10
    elif simulation.time_mode:
        score += 5
    
    # Domain Authenticity (10 pts)
    if simulation.domain and simulation.specialization:
        score += 10
    elif simulation.domain:
        score += 5
    
    return min(score, 100)
```

---

## Manual Quality Review

### Review Checklist

1. **Read the simulation narrative**
   - Is the context clear within 2 sentences?
   - Is the learner's role and responsibilities clear?
   - Are the stakes/consequences evident?

2. **Test the decisions**
   - Are there at least 3 meaningful choices?
   - Do choices have distinct trade-offs?
   - Are consequences logical and traceable?

3. **Review AI feedback**
   - Does feedback reference specific decisions?
   - Does feedback explain WHY a choice was good/bad?
   - Does feedback provide actionable improvement suggestions?

4. **Check progression**
   - Does difficulty escalate appropriately?
   - Does each phase build on previous decisions?
   - Does the final outcome feel earned?

5. **Verify technical quality**
   - Are there any broken links or missing data?
   - Is Arabic content natural (not machine-translated)?
   - Are time limits calibrated correctly?
   - Do XP rewards align with difficulty?

6. **Assess domain authenticity**
   - Is terminology correct for the profession?
   - Do scenarios reflect current industry practices?
   - Do metrics/KPIs match real-world standards?
   - Are there any outdated references?

---

## Quality Improvement Process

### Phase 1: Initial Seed (Current)
- [x] Create domain specialization taxonomy
- [x] Audit existing simulations
- [ ] Define quality standards
- [ ] Identify gaps

### Phase 2: Fill Critical Gaps
- [ ] Create simulations for UI/UX Design domain
- [ ] Create simulations for Entrepreneurship domain
- [ ] Fill difficulty gaps (advanced for Marketing)
- [ ] Map existing simulations to specializations

### Phase 3: Expand Experience Types
- [ ] Add debug simulations for technical domains
- [ ] Add incident simulations for security domains
- [ ] Add conversation simulations for soft skills
- [ ] Add campaign simulations for marketing domains

### Phase 4: Quality Review
- [ ] Review all simulations against quality standards
- [ ] Fix any quality issues identified
- [ ] Update AI configs based on feedback
- [ ] Calibrate time limits and XP rewards

### Phase 5: Final Deployment
- [ ] Final testing of all simulations
- [ ] User acceptance testing
- [ ] Production deployment
- [ ] Monitor quality metrics post-deployment

---

## Quality Metrics to Track

| Metric | Target | Current |
|--------|--------|---------|
| Average Quality Score | 85+ | TBD |
| Simulations Meeting Production Threshold | 100% | TBD |
| Average Completion Time vs Estimated | ±15% | TBD |
| Average Pass Rate | 60-80% | TBD |
| User Satisfaction Rating | 4.0+ stars | TBD |

---

## Notes

- Quality standards are aspirational and may be adjusted based on user feedback
- Automated scoring is a starting point; manual review is essential
- Arabic content quality is critical for user experience
- Time limits should be calibrated based on actual user completion times
- XP rewards should reflect the time and difficulty of simulations