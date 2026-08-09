# Course Content Standards

## E-USAM AI-Generated Course Quality Guidelines

This document defines the mandatory standards for all AI-generated courses on the E-USAM platform.

---

## 1. Card Type Distribution

All AI-generated courses must follow this card type distribution:

| Card Type | Target % | Min | Max | Color |
|-----------|----------|-----|-----|-------|
| **Knowledge** | 40-50% | 40% | 60% | Red |
| **Quiz** | 25-30% | 20% | 35% | Blue |
| **Action** | 15-20% | 10% | 25% | Green |
| **Discussion** | 5-10% | 5% | 15% | Yellow |
| **Power** | 5% | 0% | 10% | Black |

### Card Type Definitions

#### Knowledge Cards (40-50%)
- Core educational content
- Must include: explanation, real-world example, why it matters
- Structure: theory → application → common mistakes → best practices
- Points: 10-15

#### Quiz Cards (25-30%)
- Multiple choice questions (4 options)
- Must include: clear question, 4 plausible options, correct answer index, explanation
- Explanation must explain why correct answer is right AND why wrong answers are wrong
- Points: 15-20

#### Action Cards (15-20%)
- Practical hands-on exercises
- Must include: time limit, step-by-step instructions, expected output, evaluation criteria
- Clear deliverable that learner must produce
- Points: 20-30

#### Discussion Cards (5-10%)
- Reflection and discussion prompts
- Must include: thought-provoking question, discussion points, evaluation criteria
- Encourages critical thinking
- Points: 15-20

#### Power Cards (5%)
- Special game mechanics (bonus XP, streak protection, etc.)
- Optional but recommended for engagement
- Points: Variable (25-50)

---

## 2. Minimum Course Requirements

### Mandatory Elements

Every course MUST have:

1. **Objectives** (learning_outcomes)
   - Minimum 5 learning outcomes
   - Maximum 10 learning outcomes
   - Must be specific and measurable
   - Bilingual (English + Arabic)

2. **Prerequisites**
   - Clear statement of required prior knowledge
   - Bilingual content
   - Can be "None" for beginner courses

3. **Completion Criteria**
   - Minimum cards per course: **10**
   - Recommended cards per course: **15-25**
   - All cards must have bilingual content

4. **Duration**
   - Auto-calculated: `duration_hours = ceil(total_cards * 10 / 60)`
   - Minimum: 2 hours
   - Maximum: 40 hours

---

## 3. Bilingual Content Requirements

### Mandatory Bilingual Fields

All content must be provided in both English and Arabic:

| Field | English | Arabic |
|-------|---------|--------|
| Title | `title` / `title_en` | `title_ar` |
| Subtitle | `subtitle` / `subtitle_en` | `subtitle_ar` |
| Description | `description` / `description_en` | `description_ar` |
| Learning Outcomes | `learning_outcomes_en` | `learning_outcomes_ar` |
| Card Title | `title_en` | `title_ar` |
| Card Content | `content_en` | `content_ar` |
| Card Details | `details` | `details_ar` |

### Arabic Content Quality

- Use Modern Standard Arabic (فصحى)
- Proper Arabic punctuation: ، ؛ ؟ !
- Keep technical terms in English when appropriate (API, SQL, HTML, etc.)
- NO machine translation artifacts
- Natural, fluent Arabic phrasing

---

## 4. Action Card Standards

### Required Fields

```json
{
  "card_type": "action",
  "title_en": "Practice: [Topic]",
  "title_ar": "تطبيق: [الموضوع]",
  "content_en": "Clear instructions",
  "content_ar": "تعليمات واضحة",
  "details": {
    "timeLimit": "20 minutes",
    "instructions": ["Step 1", "Step 2", "Step 3"],
    "expectedOutput": "What learner produces",
    "evaluationCriteria": ["Criterion 1", "Criterion 2"],
    "instructorTip": "How to evaluate"
  },
  "details_ar": {
    "timeLimit": "20 دقيقة",
    "instructions": ["الخطوة 1", "الخطوة 2"],
    "expectedOutput": "المخرج المتوقع",
    "evaluationCriteria": ["المعيار 1"],
    "instructorTip": "كيفية التقييم"
  },
  "points": 20
}
```

### Deliverable Requirements

- Clear, tangible output (code, document, analysis, etc.)
- Time estimate: 10-30 minutes
- Self-assessment criteria provided
- Instructor evaluation guidance

---

## 5. Quiz Card Standards

### Required Fields

```json
{
  "card_type": "quiz",
  "title_en": "Quiz: [Topic]",
  "title_ar": "اختبار: [الموضوع]",
  "content_en": "Clear, unambiguous question?",
  "content_ar": "سؤال واضح؟",
  "details": {
    "options": ["Option A", "Option B", "Option C", "Option D"],
    "correctAnswer": 0,
    "explanation": "Why this is correct",
    "wrongAnswerExplanations": ["Why A is wrong", "Why B is wrong", "Why C is wrong"]
  },
  "details_ar": {
    "options": ["الخيار أ", "الخيار ب", "الخيار ج", "الخيار د"],
    "correctAnswer": 0,
    "explanation": "لماذا هذه الإجابة صحيحة",
    "wrongAnswerExplanations": ["لماذا أ خطأ", "لماذا ب خطأ"]
  },
  "points": 15
}
```

### Quiz Quality Standards

- Question must be clear and unambiguous
- All 4 options must be plausible
- Only ONE correct answer
- Explanation for correct answer required
- Explanations for wrong answers recommended
- No trick questions

---

## 6. Quality Assurance Pipeline

### Draft Status

All AI-generated courses start as **"Draft"** status.

### Quality Score Calculation

```python
quality_score = {
    "completeness": 0-40 points,
    "balance": 0-30 points,
    "translations": 0-30 points,
}
# Total: 0-100 points
```

#### Completeness (40 points)
- Has title (5 pts)
- Has description (5 pts)
- Has learning outcomes (10 pts)
- Has prerequisites (5 pts)
- Minimum 10 cards (10 pts)
- All cards have content (5 pts)

#### Balance (30 points)
- Knowledge cards 40-50% (10 pts)
- Quiz cards 25-30% (10 pts)
- Action cards 15-20% (5 pts)
- Discussion cards 5-10% (5 pts)

#### Translations (30 points)
- All fields bilingual (15 pts)
- Arabic quality check (15 pts)

### Approval Threshold

- **Minimum quality score for approval: 70/100**
- Admin must review and approve before "Published"
- Courses below 70 require manual fixes or regeneration

---

## 7. Admin Workflow

### Generation Process

1. Admin clicks "Generate with AI" on CourseRequest
2. System shows generation progress (polling/WebSocket)
3. Course generated with "Draft" status
4. Quality score calculated and displayed
5. Admin reviews content and quality score
6. Admin approves → Course becomes "Published"
7. Or admin requests regeneration with feedback

### Admin Actions

- **Approve**: Mark as published (requires quality_score >= 70)
- **Reject**: Mark as rejected with reason
- **Regenerate**: Re-generate with specific feedback
- **Edit**: Manual content editing
- **Preview**: View course as learner

---

## 8. JSON Schema for Structured Output

### Course Generation Schema

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "type": "object",
  "required": ["title_en", "title_ar", "description_en", "description_ar", "learning_outcomes_en", "learning_outcomes_ar", "cards"],
  "properties": {
    "title_en": { "type": "string", "maxLength": 200 },
    "title_ar": { "type": "string", "maxLength": 200 },
    "description_en": { "type": "string", "minLength": 100 },
    "description_ar": { "type": "string", "minLength": 100 },
    "learning_outcomes_en": { "type": "array", "minItems": 5, "maxItems": 10 },
    "learning_outcomes_ar": { "type": "array", "minItems": 5, "maxItems": 10 },
    "prerequisites_en": { "type": "string" },
    "prerequisites_ar": { "type": "string" },
    "cards": {
      "type": "array",
      "minItems": 10,
      "items": { "$ref": "#/definitions/card" }
    }
  },
  "definitions": {
    "card": {
      "type": "object",
      "required": ["card_type", "title_en", "title_ar", "content_en", "content_ar", "points"],
      "properties": {
        "card_type": { "enum": ["knowledge", "quiz", "action", "discussion", "power"] },
        "title_en": { "type": "string", "maxLength": 200 },
        "title_ar": { "type": "string", "maxLength": 200 },
        "content_en": { "type": "string" },
        "content_ar": { "type": "string" },
        "details": { "type": "object" },
        "details_ar": { "type": "object" },
        "points": { "type": "integer", "minimum": 5, "maximum": 50 }
      }
    }
  }
}
```

---

## 9. Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0 | 2026-07-15 | Initial standards document |

---

## 10. Compliance Checklist

Before approving any AI-generated course, verify:

- [ ] Minimum 10 cards
- [ ] Card type distribution within targets
- [ ] All mandatory fields present
- [ ] All content bilingual (EN + AR)
- [ ] Quiz cards have explanations
- [ ] Action cards have deliverables
- [ ] Quality score >= 70
- [ ] No placeholder or filler content
- [ ] Arabic content is natural (not machine-translated)