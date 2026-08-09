# Educational Standards Reference Guide
## Practical Application of Written Course Standards to E-USAM Platform

**Based on:** `written-course-standards-all-fields.md`
**For:** Content creators, AI generation prompts, quality reviewers
**Date:** 2026-08-09

---

## Quick Reference Table

| Standard | What It Means for E-USAM Cards | Quality Check |
|----------|-------------------------------|---------------|
| **Diátaxis** | Classify every card as tutorial / how-to / explanation / reference | Distribution matches target for difficulty level |
| **EPPO** | Each card stands alone, defines or links terms | No undefined prerequisite terms |
| **Bloom's Taxonomy** | Learning outcomes tagged by cognitive level | Card distribution matches outcome distribution |
| **Worked Examples** | Full example → Partial → Independent sequence | ≥3 sequences per technical course |
| **Flesch-Kincaid** | Readability grade level matches audience | FK score in target range (8-12) |
| **Minimalism** | Let learners start tasks immediately, cut fluff | Action cards appear early, descriptions <200 words |

---

## 1. Diátaxis Framework (from Divio Documentation System)

### The Four Content Types

| Type | Purpose | When to Use for Cards | Example E-USAM Card |
|------|---------|---------------------|---------------------|
| **Tutorial** | Learning-oriented; teaches by doing | First exposure to a new skill | "Your First React Component" — step-by-step guided build |
| **How-to Guide** | Task-oriented; solves a specific problem | After fundamentals are learned | "How to Debug CORS Errors" — goal-oriented solution |
| **Explanation** | Understanding-oriented; clarifies concepts | When theory/why matters | "Why REST APIs Use HTTP Verbs" — conceptual deep-dive |
| **Reference** | Information-oriented; precise facts | Quick lookup, no teaching | "HTTP Status Codes Cheat Sheet" — power card |

### Target Distribution by Difficulty

| Difficulty | Tutorial | How-to | Explanation | Reference |
|-----------|----------|--------|-------------|-----------|
| Beginner | 40% | 20% | 20% | 20% |
| Intermediate | 25% | 30% | 25% | 20% |
| Advanced | 15% | 40% | 20% | 25% |

**Implementation:**
- Add `diataxis_type` field to Card model (CharField with choices)
- AI generation prompt must specify type per card
- Quality validation checks distribution (see validation rules below)

---

## 2. EPPO (Every Page is Page One) — Mark Baker

### Core Principle
> "Readers enter documentation at any page via search, not linearly. Each page must make sense in isolation."

### For E-USAM Cards
Each card must:
1. **Define key terms** on first use, OR
2. **Link to the card** where term was first defined, OR
3. **Assume** only prerequisite knowledge explicitly listed

### Anti-Pattern Example
❌ **BAD:**
```
Card 12: "Now use the hook we defined earlier to fetch data."
```
Problem: "the hook" is undefined. Which card? What if learner skipped it?

✅ **GOOD:**
```
Card 12: "Use the `useFetch` hook (defined in Card 8) to fetch data from the API."
```
Or even better:
```
Card 12: "Create a custom `useFetch` hook to fetch data. (If you already built this in Card 8, reuse it.)"
```

### Implementation
- Add `key_terms` JSON field to Card (list of terms this card defines)
- Add `prerequisite_terms` JSON field (terms used but not defined here)
- Validation: For every `prerequisite_term`, ensure it exists in `key_terms` of a prior card
- Validation: Card's prerequisites list must include the card that defines each prerequisite term

---

## 3. Bloom's Taxonomy (Cognitive Levels)

### The Six Levels

| Level | Description | Verbs | E-USAM Card Type | Example |
|-------|-------------|-------|-----------------|---------|
| **Remember** | Recall facts | List, define, identify | Knowledge (quiz) | "What is a variable in Python?" |
| **Understand** | Explain concepts | Explain, describe, summarize | Knowledge (explanation) | "Explain how for-loops work" |
| **Apply** | Use in new situations | Implement, solve, use | Action | "Write a function to reverse a string" |
| **Analyze** | Break down, compare | Compare, contrast, analyze | Discussion, Quiz (scenario) | "Compare REST vs GraphQL trade-offs" |
| **Evaluate** | Make judgments | Critique, justify, recommend | Discussion, Simulation | "Evaluate this UI design for accessibility" |
| **Create** | Build something new | Design, construct, develop | Action (project), Simulation | "Design a database schema for a blog" |

### Target Distribution

| Difficulty | Remember-Understand | Apply | Analyze-Evaluate-Create |
|-----------|---------------------|-------|------------------------|
| Beginner | 40% | 50% | 10% |
| Intermediate | 20% | 50% | 30% |
| Advanced | 10% | 30% | 60% |

### For Learning Outcomes
Every learning outcome must specify its Bloom level:
```json
{
  "learning_outcomes": [
    {"text": "Build a REST API with Node.js", "bloom_level": "create"},
    {"text": "Explain the request-response cycle", "bloom_level": "understand"},
    {"text": "Debug common API errors", "bloom_level": "analyze"}
  ]
}
```

### For Cards
Tag each card with the Bloom level it targets (even if implicitly):
- Knowledge cards explaining concepts → **understand**
- Quiz cards testing recall → **remember**
- Action cards applying knowledge → **apply**
- Discussion cards comparing/evaluating → **analyze** or **evaluate**
- Project-like action cards → **create**

**Quality Rule:** Card-level Bloom distribution must match learning outcome distribution (±20% tolerance).

---

## 4. Worked Examples with Fading (Cognitive Load Theory)

### The Pattern
> "Full worked example → Partially worked example → Independent practice"

This is THE most evidence-backed pattern for skill acquisition. Yet most courses skip straight to independent practice, overwhelming learners.

### For Technical Courses (Web Dev, Data Science, AI/ML)

Every new concept that involves **doing** (not just understanding) must follow this sequence:

#### Step 1: Full Worked Example (Knowledge Card)
Show complete solution with step-by-step explanation:
```markdown
## Building a Login Form

Here's a complete React login form with validation:

```jsx
function LoginForm() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  
  const handleSubmit = (e) => {
    e.preventDefault();
    // Validation
    if (!email.includes('@')) {
      alert('Invalid email');
      return;
    }
    // Submit...
  };
  
  return (
    <form onSubmit={handleSubmit}>
      <input value={email} onChange={(e) => setEmail(e.target.value)} />
      <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} />
      <button>Login</button>
    </form>
  );
}
```

**Why it works:**
- `useState` creates reactive variables that trigger re-renders
- `onChange` handlers update state on each keystroke
- `onSubmit` validates before sending data
```

#### Step 2: Partially Worked Example (Action Card)
Provide scaffolding with blanks:
```markdown
## Your Turn: Add Password Strength Check

Complete this login form by adding password strength validation:

```jsx
function LoginForm() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [passwordStrength, setPasswordStrength] = useState('weak');
  
  const checkPasswordStrength = (pwd) => {
    // TODO: Return 'weak', 'medium', or 'strong'
    // Rules:
    // - <6 chars: weak
    // - 6-10 chars: medium
    // - >10 chars with number: strong
    
    // Your code here:
    
  };
  
  const handlePasswordChange = (e) => {
    const newPassword = e.target.value;
    setPassword(newPassword);
    // TODO: Call checkPasswordStrength and update passwordStrength state
  };
  
  return (
    <form>
      {/* form fields */}
      <div>Strength: {passwordStrength}</div>
    </form>
  );
}
```

**Hint:** You'll need to call `setPasswordStrength(checkPasswordStrength(newPassword))` in the handler.
```

#### Step 3: Independent Practice (Action Card)
No scaffolding:
```markdown
## Challenge: Add "Remember Me" Feature

Extend your login form to:
1. Add a checkbox: "Remember me"
2. Store the user's email in `localStorage` if checked
3. Pre-fill the email on page load if it was saved

**Requirements:**
- Use `localStorage.setItem()` and `localStorage.getItem()`
- Only save email, never password
- Clear saved email if user unchecks the box

**Expected behavior:**
- [ ] Checkbox appears below password field
- [ ] Email persists across page refreshes if checked
- [ ] Checkbox is pre-checked if email was saved
```

### Quality Rule
**Technical courses must have ≥3 worked example sequences** (3 concepts each with full→partial→independent).

**Non-technical courses** (soft skills, marketing, leadership) use adapted pattern:
- Full example: Case study with solution
- Partial example: Case study with prompts
- Independent: Open-ended scenario

---

## 5. Flesch-Kincaid Readability

### What It Measures
Average sentence length + average syllables per word → Grade level score

### Target Ranges for E-USAM

| Audience | Target FK Grade | Max Sentence Length | Notes |
|----------|----------------|---------------------|-------|
| General (beginner) | 8-10 | 15 words | High school reading level |
| Professional (intermediate) | 9-11 | 18 words | College reading level |
| Expert (advanced) | 10-12 | 20 words | Can handle technical density |

### How to Check (Python)
```python
from textstat import flesch_kincaid_grade

content = """
React is a JavaScript library for building user interfaces. 
It uses a component-based architecture. 
Components are reusable pieces of UI.
"""

score = flesch_kincaid_grade(content)
# Returns: 7.5 (approx)
```

### How to Fix High Scores
**If FK > 12 (too complex):**
1. **Split long sentences:**
   - ❌ "React uses a virtual DOM which is an in-memory representation of the real DOM that allows React to efficiently update only the parts of the page that changed."
   - ✅ "React uses a virtual DOM. This is an in-memory representation of the real DOM. It allows React to efficiently update only the parts of the page that changed."

2. **Replace complex words:**
   - "utilize" → "use"
   - "facilitate" → "help"
   - "instantiate" → "create"

3. **Use active voice:**
   - ❌ "The component is rendered by React when state changes."
   - ✅ "React renders the component when state changes."

### Arabic Readability (Proxy)
Since FK doesn't work for Arabic, use:
- **Average word length** ≤ 6 characters
- **Average sentence length** ≤ 20 words

---

## 6. Minimalism (John M. Carroll)

### Core Principles for Technical Writing

| Principle | Application to E-USAM |
|-----------|----------------------|
| **Let learners start immediately** | Action cards appear in first 5 cards, not after 20 theory cards |
| **Support error recovery** | Hints for action cards, explanations for wrong quiz answers |
| **Cut redundant explanation** | Don't explain syntax twice; link back to first definition (EPPO) |
| **Focus on real tasks** | Action cards use realistic scenarios, not toy examples |

### Anti-Pattern Example
❌ **BAD (Not Minimalist):**
```
Card 1: History of JavaScript (2000 words)
Card 2: JavaScript vs Java (comparison essay)
Card 3: JavaScript syntax overview (list of every keyword)
Card 4: Finally, your first program...
```

✅ **GOOD (Minimalist):**
```
Card 1: What is JavaScript? (100 words + "You'll write your first program in Card 2")
Card 2: ACTION — Hello World (run code, see output)
Card 3: Variables explained (now you understand what you just used)
Card 4: ACTION — Store user input in a variable
```

### For Action Cards
- **Instruction length:** 100-200 words max
- **Time to first action:** <2 minutes reading
- **Hint structure:** 3 levels (subtle → moderate → strong), learner chooses when to reveal
- **Expected output:** Describe what success looks like, not just "make it work"

---

## Practical Checklist for Content Creators

### Before Writing a Card
- [ ] Which Diátaxis type is this? (tutorial / how-to / explanation / reference)
- [ ] What Bloom's level does this target?
- [ ] What key terms will I define?
- [ ] What prerequisite terms will I use (and where were they defined)?
- [ ] If this is a new skill (apply/create level), what's my worked example sequence?

### After Writing a Card
- [ ] Run FK readability check (target range 8-12)
- [ ] Check sentence length (max 20 words/sentence for advanced, 15 for beginner)
- [ ] Verify Arabic translation is natural, not word-for-word
- [ ] For action cards: Can learner start within 2 minutes of reading?
- [ ] For knowledge cards: Is this under 300 words? (If not, split into 2 cards)

### For Full Course
- [ ] Diátaxis distribution matches target for difficulty level
- [ ] Bloom's distribution matches learning outcomes
- [ ] At least 3 worked example sequences (if technical)
- [ ] Every learning outcome has ≥1 assessment card (quiz, action, or simulation)
- [ ] No undefined prerequisite terms (EPPO check)

---

## Integration with freeCodeCamp Approach

freeCodeCamp is the gold standard for written-first technical education. Here's what E-USAM borrows:

| freeCodeCamp Pattern | E-USAM Equivalent |
|---------------------|------------------|
| Short text explanation → interactive challenge | Knowledge card → Action card |
| Challenges build on each other | Prerequisite chain enforcement |
| Immediate feedback (tests) | Quiz instant feedback, action card validation |
| Runnable code sandbox | E-USAM sandbox for code action cards |
| Bilingual content (ES, PT, etc.) | EN + AR throughout |
| No video lectures (text is primary) | Cards are primary, video optional supplementary |

### What E-USAM Adds Beyond freeCodeCamp
- **Diátaxis classification** (fCC is almost all tutorial-style; E-USAM diversifies)
- **Simulations** (real-world scenarios, not just code challenges)
- **AI coach** (Masar provides contextual help beyond static hints)
- **Formal quality scoring** (fCC relies on community review; E-USAM automated QA)
- **Learning paths** (fCC is linear; E-USAM has personalized paths + bundles)

---

## Quality Validation Rules (Summary)

Use these as automated checks in the generation pipeline:

```python
def validate_course_standards(course, cards, learning_outcomes):
    issues = []
    
    # 1. Diátaxis distribution
    diataxis_dist = Counter(card.diataxis_type for card in cards)
    target_dist = DIATAXIS_TARGETS[course.difficulty]
    for dtype, target_pct in target_dist.items():
        actual_pct = diataxis_dist.get(dtype, 0) / len(cards)
        if abs(actual_pct - target_pct) > 0.15:
            issues.append(f"Diátaxis: {dtype} is {actual_pct:.0%}, target {target_pct:.0%}")
    
    # 2. Bloom's alignment
    card_bloom = Counter(card.bloom_level for card in cards)
    outcome_bloom = Counter(o.bloom_level for o in learning_outcomes)
    # ... check similarity
    
    # 3. Readability
    for card in cards:
        fk_score = flesch_kincaid_grade(card.content)
        if not (8 <= fk_score <= 12):
            issues.append(f"Card {card.id}: FK {fk_score:.1f} out of range")
    
    # 4. Worked examples (technical only)
    if course.domain in ["Web Development", "Data Science", "AI/ML"]:
        sequences = count_worked_example_sequences(cards)
        if sequences < 3:
            issues.append(f"Only {sequences} worked example sequences (need 3)")
    
    # 5. EPPO compliance
    defined_terms = {}
    for card in cards:
        for term in card.key_terms:
            defined_terms[term] = card.id
    for card in cards:
        for term in card.prerequisite_terms:
            if term not in defined_terms:
                issues.append(f"Card {card.id} uses undefined term: {term}")
    
    # 6. Assessment coverage
    assessed_outcomes = set()
    for card in cards:
        if card.type in ["quiz", "action"] and card.outcome_id:
            assessed_outcomes.add(card.outcome_id)
    uncovered = len(learning_outcomes) - len(assessed_outcomes)
    if uncovered > 0:
        issues.append(f"{uncovered} learning outcomes lack assessment cards")
    
    return issues
```

---

## Further Reading (from Standards Document)

### Essential References
- **Diátaxis:** https://diataxis.fr
- **EPPO:** https://everypageispageone.com
- **Bloom's Taxonomy:** https://cft.vanderbilt.edu/guides-sub-pages/blooms-taxonomy/
- **Worked Examples:** Sweller (2006) - Cognitive Load Theory
- **freeCodeCamp Curriculum:** https://github.com/freeCodeCamp/freeCodeCamp/tree/main/curriculum

### Style Guides (for consistency)
- **Microsoft Writing Style Guide:** https://learn.microsoft.com/en-us/style-guide/
- **Google Developer Docs Style:** https://developers.google.com/style
- **Plain Language Guidelines:** https://www.plainlanguage.gov/guidelines/

---

*This reference guide translates abstract educational theory into concrete E-USAM implementation rules. Use it when creating content, reviewing courses, or building AI generation prompts.*
