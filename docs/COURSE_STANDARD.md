# 📘 E-USAM Course Standard - Official Specification
## **Version 3.0 - Final Locked Standard**

**Status:** 🔒 **LOCKED** - This is the single source of truth for all courses  
**Effective Date:** 2026-07-20  
**Applies To:** All existing and future courses

---

## 🎯 **Core Requirements**

### **1. Minimum Card Count**
- ✅ **MANDATORY:** Every course MUST contain at least **30 cards**
- ✅ No exceptions - courses with <30 cards will be automatically flagged
- ✅ AI generator enforces this minimum automatically

### **2. Bilingual Content**
- ✅ **MANDATORY:** All content in both English AND Arabic
- ✅ Modern Standard Arabic (فصحى) for all Arabic text
- ✅ Technical terms remain in English within Arabic text
- ✅ Fields requiring bilingual content:
  - `title` / `title_ar`
  - `subtitle` / `subtitle_ar`
  - `description` / `description_ar`
  - `learning_outcomes` / `learning_outcomes_ar`
  - `prerequisites` / `prerequisites_ar`
  - Card `title` / `title_ar`
  - Card `content` / `content_ar`
  - Card `details` / `details_ar`

### **3. Card Types & Distribution**
- ✅ **Knowledge Cards:** 45% - Educational content, theory, examples
- ✅ **Quiz Cards:** 30% - Multiple choice questions (4 options)
- ✅ **Action Cards:** 15% - Hands-on exercises and practice
- ✅ **Discussion Cards:** 8% - Critical thinking prompts
- ✅ **Power Cards:** 2% - Game mechanics and engagement

### **4. Visual Learning Elements**
- ✅ **Target:** 40-60% of knowledge cards include visual elements
- ✅ **Supported Types:**
  - Charts (bar, line, pie) with structured data
  - Tables for comparisons and specifications
  - Timelines for sequences and history
  - Flowcharts for processes and algorithms
  - Diagrams for architecture and relationships
  - Comparisons for side-by-side analysis
  - Infographics for multi-faceted concepts
- ✅ Stored as JSON in card `details.visualElements` field

---

## 📋 **Course Metadata Requirements**

### **Required Fields:**
```yaml
title: String (max 200 chars)
title_ar: String (max 200 chars)
subtitle: String (max 100 chars) - Engaging one-liner
subtitle_ar: String (max 100 chars)
description: Text (200-300 words) - Comprehensive overview
description_ar: Text (200-300 words)
difficulty: Enum ['beginner', 'intermediate', 'advanced']
category: ForeignKey - Must be assigned
duration_hours: Integer - Realistic estimate
language: String (default: 'en')
instructor: ForeignKey - Must be assigned
status: Enum ['draft', 'published', 'archived']
```

### **Learning Objectives:**
```yaml
learning_outcomes: Array[String] (5-8 items)
learning_outcomes_ar: Array[String] (5-8 items)
skills_covered: Array[String] (3-5 skills)
prerequisites: Text - Clear requirements or "None"
prerequisites_ar: Text
what_you_learn: Array[String] - Student-facing benefits
what_you_learn_ar: Array[String]
```

### **Optional but Recommended:**
```yaml
thumbnail: ImageField - High-quality course image
cover_image: ImageField - Hero banner
preview_video_url: URL - Course trailer
meta_description: String (150-160 chars) - SEO
meta_description_ar: String (150-160 chars)
```

---

## 🎴 **Card Structure Standard**

### **Knowledge Card:**
```json
{
  "card_type": "knowledge",
  "card_id": "K1",
  "order": 1,
  "title": "Concept Title",
  "title_ar": "عنوان المفهوم",
  "content": "Comprehensive educational content (300-500 words)",
  "content_ar": "محتوى تعليمي شامل",
  "points": 15,
  "details": {
    "explanation": "Deep dive into the concept",
    "example": "Practical real-world example",
    "whyItMatters": "Real-world relevance",
    "keyTakeaways": ["point 1", "point 2", "point 3"],
    "visualElements": {
      "type": "chart|diagram|table|timeline|flowchart|comparison",
      "title": "Visual element title",
      "description": "What this visual represents",
      "data": {
        "labels": ["label1", "label2"],
        "values": [10, 20]
      }
    }
  },
  "details_ar": { /* Arabic version of details */ },
  "is_preview": false,
  "is_active": true
}
```

### **Quiz Card:**
```json
{
  "card_type": "quiz",
  "card_id": "Q1",
  "order": 2,
  "title": "Quiz: Topic Name",
  "title_ar": "اختبار: اسم الموضوع",
  "content": "Clear, unambiguous question?",
  "content_ar": "سؤال واضح؟",
  "points": 20,
  "details": {
    "options": [
      "Option A - plausible distractor",
      "Option B - correct answer",
      "Option C - common misconception",
      "Option D - another distractor"
    ],
    "correctAnswer": 1,
    "explanation": "Why B is correct (comprehensive)",
    "wrongAnswerExplanations": [
      "Why A is incorrect",
      "Why C is incorrect",
      "Why D is incorrect"
    ]
  },
  "details_ar": { /* Arabic version */ },
  "is_preview": false,
  "is_active": true
}
```

### **Action Card:**
```json
{
  "card_type": "action",
  "card_id": "A1",
  "order": 3,
  "title": "Practice: Hands-on Exercise",
  "title_ar": "تطبيق: تمرين عملي",
  "content": "Step-by-step instructions (200-300 words)",
  "content_ar": "تعليمات خطوة بخطوة",
  "points": 25,
  "details": {
    "timeLimit": "25 minutes",
    "instructions": ["Step 1", "Step 2", "Step 3"],
    "expectedOutput": "What the result should look like",
    "evaluationCriteria": ["criterion 1", "criterion 2"],
    "hints": ["hint 1", "hint 2"]
  },
  "details_ar": { /* Arabic version */ },
  "is_preview": false,
  "is_active": true
}
```

### **Discussion Card:**
```json
{
  "card_type": "discussion",
  "card_id": "D1",
  "order": 4,
  "title": "Reflect: Critical Thinking",
  "title_ar": "تأمل: تفكير نقدي",
  "content": "Thought-provoking prompt (150-250 words)",
  "content_ar": "مطالبة تثير التفكير",
  "points": 10,
  "details": {
    "discussionGoal": "What students should consider",
    "guidingQuestions": ["question 1", "question 2"],
    "examples": ["example perspective 1", "example 2"]
  },
  "details_ar": { /* Arabic version */ },
  "is_preview": false,
  "is_active": true
}
```

### **Power Card:**
```json
{
  "card_type": "power",
  "card_id": "P1",
  "order": 5,
  "title": "Bonus: Special Achievement",
  "title_ar": "مكافأة: إنجاز خاص",
  "content": "Congratulations message",
  "content_ar": "رسالة تهنئة",
  "points": 50,
  "details": {
    "powerType": "milestone|bonus|achievement",
    "reward": "What the student unlocked",
    "motivation": "Encouraging message"
  },
  "details_ar": { /* Arabic version */ },
  "is_preview": false,
  "is_active": true
}
```

---

## 🎨 **Visual Design Consistency**

### **Card Layout:**
- ✅ Consistent typography across all cards
- ✅ Proper spacing and padding
- ✅ Color scheme matches platform theme
- ✅ Icons appropriate for card type
- ✅ Responsive design for all devices

### **Content Formatting:**
- ✅ Headings use proper hierarchy (H1, H2, H3)
- ✅ Lists for multiple items
- ✅ Code blocks with syntax highlighting (when applicable)
- ✅ Blockquotes for important notes
- ✅ Bold/italic for emphasis (sparingly)

---

## 📊 **Quality Standards**

### **Content Quality:**
- ✅ **Academically accurate** - No misinformation
- ✅ **Comprehensive** - Covers topic thoroughly
- ✅ **Engaging** - Varied wording, not repetitive
- ✅ **Practical** - Real-world examples and applications
- ✅ **Progressive** - Logical difficulty curve
- ✅ **Professional** - Well-written, no typos

### **Technical Quality:**
- ✅ All JSON fields properly formatted
- ✅ No broken references or missing fields
- ✅ Images optimized and properly sized
- ✅ Videos accessible and working
- ✅ Links valid and not broken

---

## 📦 **Bundle Organization**

### **Bundle Requirements:**
- ✅ **Minimum:** 2 courses per bundle
- ✅ **Maximum:** 8 courses per bundle (recommended)
- ✅ **Coherence:** All courses relate to bundle theme
- ✅ **Progression:** Courses ordered by difficulty
- ✅ **Bilingual:** Bundle title and description in EN + AR

### **Bundle Metadata:**
```yaml
title: String - Clear bundle theme
title_ar: String
description: Text - What students will achieve
description_ar: Text
domain: String - Subject area
skill_level: Enum ['beginner', 'intermediate', 'advanced', 'mixed']
estimated_hours: Integer - Sum of all courses
is_official: Boolean - Platform-curated vs user-created
is_active: Boolean
```

---

## 🎓 **Certificate Requirements**

### **Certificate Generation:**
- ✅ **Automatic:** Generated upon course completion
- ✅ **Fast:** < 5 seconds generation time
- ✅ **Template-based:** No AI model required
- ✅ **Fields:**
  - Student name
  - Course title
  - Completion date
  - Certificate ID (unique)
  - Institution logo
  - Instructor signature (image)
  - QR code for verification

### **Certificate Template:**
```python
{
  "student_name": "Full name",
  "course_title": "Course completed",
  "completion_date": "YYYY-MM-DD",
  "certificate_id": "CERT-XXXX-XXXX",
  "total_points": 525,
  "grade": "A+",
  "institution": "E-USAM",
  "logo": "path/to/logo.png",
  "signature": "path/to/signature.png",
  "verification_url": "https://edu.usamif.com/verify/CERT-ID"
}
```

---

## 🔍 **Course Audit Checklist**

Every course must pass these checks:

- [ ] **Card Count:** ≥30 cards
- [ ] **Bilingual:** All fields have EN + AR versions
- [ ] **Card Distribution:** Follows 45/30/15/8/2 ratio
- [ ] **Visual Elements:** 40-60% of knowledge cards have visuals
- [ ] **Metadata:** All required fields filled
- [ ] **Learning Outcomes:** 5-8 outcomes defined
- [ ] **Prerequisites:** Clearly stated or "None"
- [ ] **Category:** Assigned to valid category
- [ ] **Instructor:** Assigned to instructor
- [ ] **Thumbnail:** High-quality image present
- [ ] **Quality Score:** ≥70/100
- [ ] **Status:** Draft/Published appropriate
- [ ] **Bundle:** Grouped with related courses (if applicable)

---

## 🚀 **AI Generation Standards**

### **When AI Generates Courses:**
- ✅ Uses Amazon Nova Lite (cost-effective)
- ✅ Enforces 30+ card minimum automatically
- ✅ Generates complete bilingual content
- ✅ Includes visual elements in 40-60% of knowledge cards
- ✅ Follows exact card distribution ratios
- ✅ Creates engaging, varied content
- ✅ Includes real-world examples
- ✅ Academic accuracy verified

### **AI Prompt Requirements:**
- ✅ Specifies exact card count
- ✅ Specifies difficulty level
- ✅ Requests visual elements explicitly
- ✅ Requests bilingual content
- ✅ Provides clear topic and scope
- ✅ Includes quality standards

---

## 📝 **Update History**

### **Version 3.0 (2026-07-20) - LOCKED**
- ✅ Added visual elements requirement (40-60% coverage)
- ✅ Enforced 30-card minimum (no exceptions)
- ✅ Enhanced bilingual content requirements
- ✅ Added certificate generation standards
- ✅ Added bundle organization requirements
- ✅ Added card type distribution ratios
- ✅ Locked as single source of truth

### **Version 2.0 (2026-07-15)**
- Added enhanced card structures
- Improved quality standards

### **Version 1.0 (2026-07-01)**
- Initial standard definition

---

## ⚠️ **Enforcement**

### **Automatic Enforcement:**
- ✅ AI generator enforces standards automatically
- ✅ Course validation on save checks compliance
- ✅ Quality score calculated based on standard
- ✅ Courses <30 cards flagged for expansion

### **Manual Review:**
- ✅ Admin can review compliance via dashboard
- ✅ Non-compliant courses marked for update
- ✅ Quality assurance process checks standards

---

## 📞 **Questions or Updates**

This is the **LOCKED** course standard. Any deviations require:
1. Documentation of rationale
2. Review by platform admin
3. Update to this document if approved

**For questions:** Contact E-USAM Platform Team

---

**🔒 This document is the single source of truth for all course creation and maintenance.**
