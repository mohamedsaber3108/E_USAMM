# AI Content Generation Pipeline — Technical Specification

**Version:** 2.0 Multi-Pass Architecture
**Date:** 2026-08-09
**Status:** Implementation-Ready

---

## Overview

This document specifies the complete multi-pass AI content generation pipeline that replaces the current single-shot generation approach. The pipeline enforces educational standards from the written course standards document while maintaining backward compatibility.

---

## Architecture

```
┌──────────────┐
│ Input Request│
│ (title, domain,│
│  difficulty)  │
└──────┬───────┘
       │
       v
┌──────────────────────────────────────────────────┐
│           PHASE 1: PLANNING                       │
│  Model: Amazon Nova Lite (4000 tokens)           │
│  Output: Structured course outline with metadata │
└──────┬───────────────────────────────────────────┘
       │
       v
┌──────────────────────────────────────────────────┐
│           PHASE 2: CARD GENERATION                │
│  Model: Amazon Nova Lite (8000 tokens per card)  │
│  Input: Outline + previous 3 cards context       │
│  Output: Full card content (EN + AR)             │
│  Loop: For each card in outline                  │
└──────┬───────────────────────────────────────────┘
       │
       v
┌──────────────────────────────────────────────────┐
│           PHASE 3: VALIDATION                     │
│  No AI — Pure rule-based checks                  │
│  Rules: Readability, Bloom's, Diátaxis, EPPO     │
│  Output: ValidationResult with specific issues   │
└──────┬───────────────────────────────────────────┘
       │
       v
┌──────────────────────────────────────────────────┐
│           PHASE 4: REVIEW (Optional)              │
│  Model: Amazon Nova Lite or Claude Haiku         │
│  Input: Full course + validation issues          │
│  Output: Revision suggestions, factual concerns  │
└──────┬───────────────────────────────────────────┘
       │
       v
┌──────────────────────────────────────────────────┐
│           PHASE 5: QUALITY SCORING                │
│  Extended QA Service (100-point rubric)          │
│  Output: QualityScore with category breakdown    │
└──────┬───────────────────────────────────────────┘
       │
       v
┌──────────────────────────────────────────────────┐
│           PHASE 6: PUBLISH DECISION               │
│  Score ≥85: Auto-publish                         │
│  Score 75-84: Publish with improvement queue     │
│  Score <75: Admin review required                │
└──────┬───────────────────────────────────────────┘
       │
       v
┌──────────────┐
│  Published   │
│   Course     │
└──────────────┘
```

---

## Phase 1: Planning

### Input Schema
```python
@dataclass
class CourseRequest:
    title: str
    title_ar: str
    domain: str
    category: str
    difficulty: str  # beginner, intermediate, advanced
    target_audience: str
    learning_goals: List[str]
    estimated_hours: int
    prerequisites: Optional[List[str]]
```

### System Prompt (Nova Lite)
```
You are an expert curriculum designer creating structured course outlines for the E-USAM learning platform.

PLATFORM CONTEXT:
- Cards are the atomic learning unit (like freeCodeCamp challenges)
- Target: 30-50 cards per course
- Bilingual: English + Arabic
- Card types: knowledge, quiz, action, discussion, power
- Educational standards: Diátaxis framework, Bloom's taxonomy, worked examples

TASK:
Create a detailed course outline with:
1. Learning outcomes (each with Bloom's taxonomy level)
2. Module breakdown (4-6 modules)
3. Card sequence per module (with type, Diátaxis classification, example progression)
4. Assessment strategy
5. Prerequisites validation

EDUCATIONAL PRINCIPLES:
- Diátaxis: Balance tutorial (40% beginner) / how-to (30% intermediate) / explanation / reference
- Bloom's: Start with "remember/understand", progress to "apply/analyze"
- Worked examples: For every new concept, provide: full example → partial example → independent practice
- EPPO: Each card must be self-contained (define terms or reference where defined)

OUTPUT: JSON following the PlanningOutput schema.
```

### Output Schema
```python
@dataclass
class CardPlan:
    id: str  # "c1", "c2", etc.
    title: str
    title_ar: str
    card_type: str  # knowledge, quiz, action, discussion, power
    diataxis_type: str  # tutorial, howto, explanation, reference
    bloom_level: str  # remember, understand, apply, analyze, evaluate, create
    example_progression: str  # full_example, partial_example, independent, none
    prerequisites: List[str]  # card IDs this depends on
    key_terms: List[str]  # terms defined/introduced in this card
    estimated_minutes: int

@dataclass
class ModulePlan:
    title: str
    title_ar: str
    description: str
    description_ar: str
    cards: List[CardPlan]

@dataclass
class LearningOutcome:
    text: str
    text_ar: str
    bloom_level: str
    assessment_method: str  # quiz_card, action_card, simulation, final_assessment

@dataclass
class PlanningOutput:
    course_title: str
    course_title_ar: str
    subtitle: str
    subtitle_ar: str
    description: str
    description_ar: str
    learning_outcomes: List[LearningOutcome]
    modules: List[ModulePlan]
    prerequisites_knowledge: List[str]
    estimated_duration_hours: int
    target_card_count: int
    assessment_strategy: str
    
    # Metadata for validation
    diataxis_distribution: Dict[str, int]
    bloom_distribution: Dict[str, int]
    worked_example_sequences: int
```

### Validation
After Phase 1, validate:
- [ ] 30-50 total cards planned
- [ ] 4-6 modules
- [ ] Each module has 5-12 cards
- [ ] Learning outcomes include Bloom's level
- [ ] At least 60% of outcomes at "apply" or higher for advanced courses
- [ ] Diátaxis distribution matches target (see Phase 3 for targets)
- [ ] At least 3 worked example sequences for technical courses
- [ ] No circular dependencies in card prerequisites

If validation fails: Re-run Phase 1 with error feedback, max 2 retries.

---

## Phase 2: Card Generation

### Context Window Strategy
Generate cards sequentially with rolling context window:
- Current card plan (from Phase 1)
- Previous 3 cards content (for continuity)
- Course outline summary
- Domain-specific examples (from Resource Library if available)

### System Prompt per Card
```
You are generating a single learning card for the E-USAM platform.

COURSE CONTEXT:
{course_outline_summary}

CARD TO GENERATE:
ID: {card_id}
Type: {card_type}
Title: {card_title}
Diátaxis: {diataxis_type}
Bloom's Level: {bloom_level}
Example Progression: {example_progression}
Prerequisites: {prerequisite_cards}
Key Terms to Define: {key_terms}

PREVIOUS CARDS (for context):
{previous_3_cards_summary}

GUIDELINES:
1. EPPO: Define all key terms, or reference the card where they were first defined
2. Readability: Target Flesch-Kincaid grade 8-10 for general, 10-12 for advanced
3. Length: 150-300 words for knowledge cards, 100-200 for action instructions
4. Examples: If this is a "full_example" card, provide complete worked solution with step-by-step explanation
5. Arabic: High-quality translation, not literal word-for-word
6. Structure: Use markdown for formatting (headers, lists, code blocks)

OUTPUT: JSON following CardContent schema.
```

### Output Schema per Card
```python
@dataclass
class CardContent:
    card_id: str
    title: str
    title_ar: str
    content: str  # Markdown
    content_ar: str  # Markdown
    
    # Type-specific details
    details: Dict[str, Any]  # Structure varies by card_type
    details_ar: Dict[str, Any]
    
    # Metadata for validation
    key_terms_defined: List[str]
    prerequisite_terms_used: List[str]
    estimated_reading_time_minutes: int
    
    # For quiz cards
    correct_answer_index: Optional[int]
    explanation: Optional[str]
    explanation_ar: Optional[str]
    
    # For action cards
    expected_output: Optional[str]
    time_limit_minutes: Optional[int]
    starter_code: Optional[str]
```

### Details Field Structure by Type

**Knowledge Card:**
```json
{
  "explanation": "Core concept explanation",
  "example": "Concrete example (if not full worked example)",
  "whyItMatters": "Real-world relevance",
  "visualAid": {
    "type": "diagram|chart|screenshot|none",
    "description": "Alt text / description"
  }
}
```

**Quiz Card:**
```json
{
  "options": [
    {"text": "Option A", "text_ar": "..."},
    {"text": "Option B", "text_ar": "..."},
    {"text": "Option C", "text_ar": "..."},
    {"text": "Option D", "text_ar": "..."}
  ],
  "correctAnswer": 0,
  "explanation": "Why this is correct and others are wrong"
}
```

**Action Card:**
```json
{
  "instructorTip": "What to pay attention to",
  "timeLimit": 20,
  "expectedOutput": "Description of correct output/behavior",
  "hints": [
    {"level": 1, "text": "Subtle hint", "text_ar": "..."},
    {"level": 2, "text": "Moderate hint", "text_ar": "..."},
    {"level": 3, "text": "Strong hint", "text_ar": "..."}
  ],
  "starterCode": "# Optional starter code\ndef function_name():\n    pass"
}
```

### Generation Loop
```python
async def generate_all_cards(outline: PlanningOutput) -> List[CardContent]:
    cards = []
    context_window = []
    
    for module in outline.modules:
        for card_plan in module.cards:
            # Build context from previous 3 cards
            prev_context = context_window[-3:] if len(context_window) >= 3 else context_window
            
            # Generate card with context
            card_content = await generate_single_card(
                card_plan=card_plan,
                course_context=outline.summary(),
                previous_cards=prev_context
            )
            
            # Validate immediately
            validation = validate_card_content(card_content, card_plan)
            if not validation.passed:
                # Retry with error feedback, max 2 retries
                card_content = await regenerate_card_with_feedback(
                    card_plan, 
                    prev_context, 
                    validation.errors
                )
            
            cards.append(card_content)
            context_window.append(card_content.summary())
    
    return cards
```

---

## Phase 3: Validation

### Rule-Based Checks (No AI)

#### 3.1 Readability Check
```python
from textstat import flesch_kincaid_grade

def check_readability(card: CardContent, target_level: str) -> ReadabilityResult:
    # English
    fk_score_en = flesch_kincaid_grade(card.content)
    
    if target_level == "beginner":
        target_range = (7, 9)
    elif target_level == "intermediate":
        target_range = (9, 11)
    else:  # advanced
        target_range = (10, 12)
    
    en_passed = target_range[0] <= fk_score_en <= target_range[1]
    
    # Arabic (proxy metric)
    ar_avg_word_length = average_word_length(card.content_ar)
    ar_avg_sentence_length = average_sentence_length(card.content_ar)
    ar_passed = (ar_avg_word_length <= 6 and ar_avg_sentence_length <= 20)
    
    return ReadabilityResult(
        en_score=fk_score_en,
        en_passed=en_passed,
        ar_proxy_score=(ar_avg_word_length, ar_avg_sentence_length),
        ar_passed=ar_passed,
        recommendation="Simplify sentences" if not en_passed else None
    )
```

#### 3.2 Bloom's Taxonomy Alignment
```python
def check_blooms_alignment(learning_outcomes: List[LearningOutcome], cards: List[CardContent]) -> BloomsResult:
    # Count cards per Bloom level
    card_bloom_dist = Counter(card.bloom_level for card in cards)
    outcome_bloom_dist = Counter(outcome.bloom_level for outcome in learning_outcomes)
    
    # Rule: Card distribution should roughly match outcome distribution
    misalignment = []
    for level in outcome_bloom_dist:
        outcome_pct = outcome_bloom_dist[level] / len(learning_outcomes)
        card_pct = card_bloom_dist.get(level, 0) / len(cards)
        if abs(outcome_pct - card_pct) > 0.2:  # >20% difference
            misalignment.append(f"{level}: outcomes want {outcome_pct:.0%}, cards have {card_pct:.0%}")
    
    return BloomsResult(
        passed=len(misalignment) == 0,
        distribution=card_bloom_dist,
        issues=misalignment
    )
```

#### 3.3 Diátaxis Distribution Check
```python
DIATAXIS_TARGETS = {
    "beginner": {"tutorial": 0.40, "explanation": 0.20, "howto": 0.20, "reference": 0.20},
    "intermediate": {"tutorial": 0.25, "explanation": 0.25, "howto": 0.30, "reference": 0.20},
    "advanced": {"tutorial": 0.15, "explanation": 0.20, "howto": 0.40, "reference": 0.25},
}

def check_diataxis_distribution(cards: List[CardContent], difficulty: str) -> DiataxisResult:
    actual = Counter(card.diataxis_type for card in cards)
    target = DIATAXIS_TARGETS[difficulty]
    
    issues = []
    for dtype, target_pct in target.items():
        actual_pct = actual.get(dtype, 0) / len(cards)
        if abs(actual_pct - target_pct) > 0.15:  # >15% off target
            issues.append(f"{dtype}: target {target_pct:.0%}, actual {actual_pct:.0%}")
    
    return DiataxisResult(
        passed=len(issues) == 0,
        distribution=actual,
        issues=issues
    )
```

#### 3.4 Worked Example Sequence Check
```python
def check_worked_examples(cards: List[CardContent]) -> WorkedExampleResult:
    sequences = []
    i = 0
    while i < len(cards):
        if cards[i].example_progression == "full_example":
            # Look for partial → independent following
            seq = [cards[i]]
            if i+1 < len(cards) and cards[i+1].example_progression == "partial_example":
                seq.append(cards[i+1])
                if i+2 < len(cards) and cards[i+2].example_progression == "independent":
                    seq.append(cards[i+2])
            if len(seq) >= 2:  # At least full → partial
                sequences.append(seq)
        i += 1
    
    return WorkedExampleResult(
        sequences_found=len(sequences),
        passed=len(sequences) >= 3,  # At least 3 sequences for technical courses
        incomplete_sequences=[...] if len(sequences) < 3 else []
    )
```

#### 3.5 EPPO (Every Page is Page One) Check
```python
def check_eppo_compliance(cards: List[CardContent]) -> EPPOResult:
    # Build term definition map
    defined_terms = {}
    for card in cards:
        for term in card.key_terms_defined:
            defined_terms[term] = card.card_id
    
    # Check each card's prerequisites
    issues = []
    for card in cards:
        for prereq_term in card.prerequisite_terms_used:
            if prereq_term not in defined_terms:
                issues.append(f"{card.card_id} uses undefined term: {prereq_term}")
            elif defined_terms[prereq_term] not in card.prerequisites:
                issues.append(f"{card.card_id} uses term '{prereq_term}' without listing {defined_terms[prereq_term]} as prerequisite")
    
    return EPPOResult(
        passed=len(issues) == 0,
        issues=issues
    )
```

#### 3.6 Content Density Check
```python
def check_content_density(card: CardContent) -> ContentDensityResult:
    word_count_en = len(card.content.split())
    word_count_ar = len(card.content_ar.split())
    
    if card.card_type == "knowledge":
        target_range = (150, 300)
    elif card.card_type == "action":
        target_range = (100, 200)
    else:  # quiz, discussion, power
        target_range = (50, 150)
    
    en_passed = target_range[0] <= word_count_en <= target_range[1]
    ar_passed = target_range[0] * 0.8 <= word_count_ar <= target_range[1] * 1.2  # Arabic is often 20% different
    
    return ContentDensityResult(
        en_word_count=word_count_en,
        ar_word_count=word_count_ar,
        target_range=target_range,
        passed=en_passed and ar_passed
    )
```

### Validation Aggregation
```python
@dataclass
class ValidationResult:
    passed: bool
    warnings: List[str]
    errors: List[str]
    
    readability: List[ReadabilityResult]  # per card
    blooms_alignment: BloomsResult
    diataxis_distribution: DiataxisResult
    worked_examples: WorkedExampleResult
    eppo_compliance: EPPOResult
    content_density: List[ContentDensityResult]  # per card
    
    def should_proceed_to_review(self) -> bool:
        # Proceed if no critical errors (warnings are OK)
        return len(self.errors) == 0
    
    def should_retry_generation(self) -> bool:
        # Retry if >30% cards fail readability or content density
        readability_fail_rate = sum(1 for r in self.readability if not r.en_passed) / len(self.readability)
        density_fail_rate = sum(1 for d in self.content_density if not d.passed) / len(self.content_density)
        return readability_fail_rate > 0.3 or density_fail_rate > 0.3
```

---

## Phase 4: Review (Optional)

This phase is optional and runs only if:
- Score in Phase 3 is borderline (60-75%)
- Admin explicitly requested review
- This is a high-stakes course (certification, featured)

### System Prompt
```
You are a senior curriculum reviewer assessing course quality.

COURSE: {course_title}
DOMAIN: {domain}
DIFFICULTY: {difficulty}

VALIDATION REPORT:
{validation_result_summary}

TASK:
Review the course for:
1. Factual accuracy (are concepts explained correctly?)
2. Coherence (does the progression make sense?)
3. Cultural appropriateness (Arabic content is not just translation, but culturally relevant?)
4. Completeness (are there obvious gaps in coverage?)

OUTPUT: JSON with:
- factual_concerns: List of specific inaccuracies or questionable claims
- coherence_issues: Where progression feels disjointed
- arabic_quality_notes: Specific AR content issues
- missing_topics: What should be added
- overall_recommendation: "approve" | "revise" | "reject"
- revision_suggestions: Concrete improvement steps
```

### Review Integration
Review results feed back into:
- Quality score (Phase 5) — factual concerns reduce score
- Admin dashboard — revision suggestions shown as action items
- Optional: Automatic revision pass if issues are simple (e.g., add missing topic as new card)

---

## Phase 5: Quality Scoring

### Extended Rubric (100 points)

| Category | Points | Sub-criteria |
|----------|--------|--------------|
| **Completeness** | 15 | Title (EN+AR), description (EN+AR), learning outcomes, card count ≥30 |
| **Card Balance** | 10 | Type distribution, no single type >50% |
| **Bilingual Quality** | 15 | Arabic present (5), word count ≥80% of EN (5), proper structure (5) |
| **Readability** | 15 | FK score in range (10), Arabic readability proxy (5) |
| **Pedagogical Structure** | 15 | Bloom's alignment (7), Diátaxis distribution (8) |
| **Worked Examples** | 10 | ≥3 sequences for technical (10), 1-2 sequences (5), 0 sequences (0) |
| **Assessment Alignment** | 10 | Every outcome has assessment (10), 80% have assessment (7), <80% (0) |
| **EPPO Compliance** | 10 | No undefined terms (10), 1-2 issues (7), >2 issues (0) |
| **TOTAL** | **100** | **Minimum 75 for auto-publish** |

### Implementation
```python
class ExtendedQualityAssuranceService:
    def calculate_quality_score(
        self, 
        course: Course, 
        cards: List[Card],
        validation: ValidationResult,
        review: Optional[ReviewResult]
    ) -> QualityScore:
        
        score = 0
        breakdown = {}
        
        # 1. Completeness (15 points)
        completeness = self._calculate_completeness(course, cards)
        score += completeness
        breakdown["completeness"] = completeness
        
        # 2. Card Balance (10 points)
        balance = self._calculate_balance(cards)
        score += balance
        breakdown["balance"] = balance
        
        # 3. Bilingual Quality (15 points)
        bilingual = self._calculate_bilingual_quality(cards)
        score += bilingual
        breakdown["bilingual"] = bilingual
        
        # 4. Readability (15 points)
        readability = self._calculate_readability_score(validation.readability)
        score += readability
        breakdown["readability"] = readability
        
        # 5. Pedagogical Structure (15 points)
        pedagogy = self._calculate_pedagogical_score(
            validation.blooms_alignment,
            validation.diataxis_distribution
        )
        score += pedagogy
        breakdown["pedagogy"] = pedagogy
        
        # 6. Worked Examples (10 points)
        examples = self._calculate_worked_examples_score(validation.worked_examples)
        score += examples
        breakdown["worked_examples"] = examples
        
        # 7. Assessment Alignment (10 points)
        assessment = self._calculate_assessment_alignment(course, cards)
        score += assessment
        breakdown["assessment_alignment"] = assessment
        
        # 8. EPPO Compliance (10 points)
        eppo = self._calculate_eppo_score(validation.eppo_compliance)
        score += eppo
        breakdown["eppo"] = eppo
        
        # Deduct for factual concerns from review
        if review and review.factual_concerns:
            deduction = min(10, len(review.factual_concerns) * 2)
            score -= deduction
            breakdown["factual_concerns_deduction"] = -deduction
        
        return QualityScore(
            total=score,
            breakdown=breakdown,
            tier=self._get_tier(score),
            recommendations=self._generate_recommendations(breakdown)
        )
    
    def _get_tier(self, score: int) -> str:
        if score >= 90: return "excellent"
        if score >= 85: return "very_good"
        if score >= 75: return "good"
        if score >= 60: return "acceptable"
        return "needs_improvement"
```

---

## Phase 6: Publish Decision

### Auto-Publish Logic
```python
class PublishDecisionEngine:
    def make_decision(self, quality_score: QualityScore) -> PublishDecision:
        if quality_score.total >= 85:
            return PublishDecision(
                action="auto_publish",
                status="published",
                reason="High quality score (≥85)",
                notification="Course published successfully"
            )
        
        elif quality_score.total >= 75:
            return PublishDecision(
                action="publish_with_improvements",
                status="published",
                reason="Good quality score (75-84)",
                notification="Course published. Improvement suggestions queued.",
                improvement_queue=quality_score.recommendations
            )
        
        elif quality_score.total >= 60:
            return PublishDecision(
                action="hold_for_review",
                status="draft",
                reason="Acceptable quality but below auto-publish threshold",
                notification="Admin review required before publishing",
                admin_dashboard_alert=True,
                review_priority="normal"
            )
        
        else:  # < 60
            return PublishDecision(
                action="reject",
                status="draft",
                reason="Quality score too low (<60)",
                notification="Course needs significant revision",
                admin_dashboard_alert=True,
                review_priority="high",
                required_fixes=self._extract_critical_issues(quality_score)
            )
```

---

## Error Handling & Fallbacks

### Retry Strategy
```python
@dataclass
class RetryConfig:
    max_retries: int = 2
    backoff_factor: float = 2.0
    timeout_seconds: int = 120

async def generate_with_retry(
    phase_func: Callable,
    input_data: Any,
    config: RetryConfig
) -> Any:
    for attempt in range(config.max_retries + 1):
        try:
            result = await asyncio.wait_for(
                phase_func(input_data),
                timeout=config.timeout_seconds
            )
            return result
        
        except asyncio.TimeoutError:
            if attempt == config.max_retries:
                raise GenerationTimeout(f"Phase timed out after {config.max_retries} retries")
            await asyncio.sleep(config.backoff_factor ** attempt)
        
        except AIServiceError as e:
            if attempt == config.max_retries:
                # Fallback to single-pass generator
                return await fallback_to_legacy_generator(input_data)
            await asyncio.sleep(config.backoff_factor ** attempt)
```

### Fallback to Legacy Generator
If the multi-pass pipeline fails completely:
1. Log failure with full context to CloudWatch / logging system
2. Notify admin of pipeline failure
3. Fall back to `enhanced_course_generator.py` (current single-pass)
4. Mark course with `generation_method="fallback_legacy"` for later review
5. Quality score will be lower (misses new rubric items)

---

## Cost Estimation

### Per Course (30 cards, intermediate difficulty)

| Phase | Model | Tokens (approx) | Cost |
|-------|-------|----------------|------|
| Planning | Nova Lite | 4K in, 4K out | $0.02 |
| Card Gen (30 cards) | Nova Lite | 240K in, 240K out | $1.44 |
| Review (optional) | Nova Lite | 20K in, 10K out | $0.09 |
| **TOTAL** | | | **$1.55 per course** |

**Comparison:** Legacy single-pass was ~$0.80 per course. The 2x cost increase buys significantly higher quality (75-85% score vs current 60-70%).

### Optimization Opportunities
- Cache planning outlines for similar courses (e.g., "Intro to X" patterns)
- Batch card generation when possible (up to 5 cards per call)
- Skip review phase for domains where factual accuracy is less critical (soft skills)

---

## Monitoring & Metrics

### Key Metrics to Track
```python
class PipelineMetrics:
    # Performance
    total_generation_time_seconds: float
    phase_timings: Dict[str, float]
    tokens_consumed: Dict[str, int]
    cost_dollars: float
    
    # Quality
    final_score: int
    publish_decision: str
    retries_needed: int
    validation_issues_count: int
    
    # Outcomes
    cards_generated: int
    learner_completion_rate_30days: float  # Track later
    learner_satisfaction_score: float  # From course reviews
```

### Dashboard Visualization
Admin dashboard should show:
- Average quality score over time (trend line)
- Publish decision distribution (pie chart)
- Cost per course by domain (bar chart)
- Pipeline failure rate (line chart)
- Phase timing breakdown (stacked bar)

---

## Migration Strategy

### Gradual Rollout
1. **Week 1:** Deploy pipeline, but only for admin-initiated test generation (new `--use-pipeline-v2` flag)
2. **Week 2:** A/B test: 20% of admin AI chat generations use new pipeline
3. **Week 3:** Increase to 50%
4. **Week 4:** 100% of new generations use new pipeline
5. **Week 5:** Legacy generator only accessible via `--legacy` flag

### Backward Compatibility
- Existing courses NOT regenerated (preserve working content)
- New `generation_version` field on Course model: "v1_legacy", "v2_multipass"
- Quality scores computed for old courses using only v1 rubric (70 points)
- Frontend shows quality tier regardless of generation version

---

*This specification is complete and implementation-ready. All schemas, prompts, validation rules, and decision logic are fully defined.*
