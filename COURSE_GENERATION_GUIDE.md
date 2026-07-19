# AI-Powered Course & Bundle Generation System

## Overview

The E-USAM platform now includes a fully automated system to generate professional-grade courses and bundles using Claude AI (Anthropic). This system ensures every course meets the platform's quality standards: 30+ cards, comprehensive coverage, no content gaps, professional-grade content.

## Features

- **Automatic Course Generation**: Generate complete courses with 30-40 cards from a single topic prompt
- **Automatic Bundle Generation**: Create curated learning paths from existing courses
- **Quality Enforcement**: Built-in validation ensures 30+ cards minimum and proper content distribution
- **Admin API**: RESTful endpoints for programmatic course/bundle creation
- **Management Commands**: CLI tools for batch generation

---

## 🎯 Course Generation Requirements (Enforced Automatically)

Every generated course MUST have:

### Card Distribution
- **Minimum 30 cards** (can go up to 40 for complex topics)
- **50% Knowledge Cards** (k1, k2, k3...): Detailed explanations with examples
- **25% Quiz Cards** (q1, q2, q3...): 4-option multiple choice with explanations
- **15% Action Cards** (a1, a2, a3...): Practical exercises with deliverables
- **7% Discussion Cards** (d1, d2...): Reflection prompts for engagement
- **3% Power Cards** (p1): Peer review or challenge activities

### Content Quality Standards
- Professional-grade content (worth paying for)
- No topic gaps — comprehensive progression
- Real-world examples with specifics (company names, numbers, code samples)
- Each card provides standalone value
- Progressive complexity (fundamentals → advanced)

### Card Structure

**Knowledge Cards:**
```json
{
  "card_id": "k1",
  "card_type": "knowledge",
  "title": "Clear, specific title",
  "content": "Hook paragraph (2-3 sentences)",
  "details": {
    "explanation": "3-4 paragraphs of detailed content",
    "example": "Real-world example with specifics",
    "whyItMatters": "Professional relevance"
  },
  "points": 10,
  "order": 1,
  "is_preview": true  // only for first card
}
```

**Quiz Cards:**
```json
{
  "card_id": "q1",
  "card_type": "quiz",
  "title": "Quiz title",
  "content": "Question text",
  "details": {
    "options": ["Option A", "Option B", "Option C", "Option D"],
    "correctAnswer": 2,  // 0-indexed
    "explanation": "Why correct and why others are wrong"
  },
  "points": 15,
  "order": 5
}
```

**Action Cards:**
```json
{
  "card_id": "a1",
  "card_type": "action",
  "title": "Exercise title",
  "content": "Task description",
  "details": {
    "timeLimit": "20 minutes",
    "expectedOutput": "Specific deliverable description",
    "instructorTip": "Guidance for completion"
  },
  "points": 20,
  "order": 10
}
```

---

## 📚 Usage Methods

### Method 1: Management Command (Recommended for Batch Generation)

```bash
# Generate a single course
python manage.py generate_course "Cybersecurity Fundamentals"

# With additional requirements
python manage.py generate_course "React Advanced Patterns" --requirements "Focus on hooks, performance optimization, TypeScript"

# Specify category
python manage.py generate_course "Digital Marketing Strategy" --category digital-marketing

# Generate a bundle
python manage.py generate_bundle "Full Stack Developer Career Path"

# Bundle with specific courses
python manage.py generate_bundle "AI/ML Engineer Track" --courses "Machine Learning Basics,Deep Learning,Python Data Science"
```

### Method 2: Admin API (Programmatic Access)

**Generate Course:**
```bash
POST /api/courses/admin/courses/generate/
Authorization: Bearer <admin_token>
Content-Type: application/json

{
  "topic": "Cybersecurity Fundamentals",
  "requirements": "Focus on web security and OWASP Top 10",
  "category_slug": "web-development"
}
```

**Response:**
```json
{
  "success": true,
  "message": "Course created: Cybersecurity Fundamentals",
  "course": {
    "id": 123,
    "title": "Cybersecurity Fundamentals",
    "slug": "cybersecurity-fundamentals",
    "total_cards": 32,
    "total_points": 485,
    "category": {...}
  }
}
```

**Generate Bundle:**
```bash
POST /api/courses/admin/bundles/generate/
Authorization: Bearer <admin_token>
Content-Type: application/json

{
  "topic": "Full Stack Web Developer",
  "course_titles": [
    "React & TypeScript Production",
    "Node.js API Development",
    "SQL Database Fundamentals"
  ]
}
```

### Method 3: Python API (For Scripts/Admin Panel)

```python
from api.ai.course_generator import create_course_from_topic, create_bundle_from_topic

# Generate course
course = create_course_from_topic(
    topic="Advanced Python: Design Patterns & Performance",
    requirements="Focus on real-world production patterns",
    category_slug="web-development"
)

if course:
    print(f"Created: {course.title} with {course.total_cards} cards")

# Generate bundle
bundle = create_bundle_from_topic(
    topic="Data Science Career Track",
    course_titles=["Python Fundamentals", "Data Analysis with Pandas", "Machine Learning Basics"]
)

if bundle:
    print(f"Created: {bundle.title} with {bundle.courses.count()} courses")
```

---

## 🔧 Configuration

### Environment Variables

Ensure these are set in your `.env`:

```bash
# Anthropic API for course generation
ANTHROPIC_API_KEY=sk-ant-xxxxx...

# AWS Bedrock for Masar AI (if integrating with coach)
AWS_BEDROCK_ACCESS_KEY_ID=xxxxx
AWS_BEDROCK_SECRET_ACCESS_KEY=xxxxx
AWS_BEDROCK_REGION=us-east-2
```

### Available Categories

When generating courses, use these category slugs:
- `web-development` - Programming, frameworks, APIs
- `data-science` - ML, data analysis, AI
- `digital-marketing` - SEO, content, ads
- `ui-ux-design` - Design, user research, prototyping
- `entrepreneurship` - Startups, business, product management
- `leadership` - Management, teams, communication
- `productivity` - Efficiency, tools, workflows
- `communication` - Writing, speaking, presentation

---

## 🎓 Example: Manual Course Generation

If you need to generate specific courses manually:

```bash
# 1. Cybersecurity Fundamentals (32 cards)
python manage.py generate_course "Cybersecurity Fundamentals: Protect Your Digital World" \
  --requirements "Cover CIA triad, social engineering, encryption, network security, OWASP Top 10, incident response" \
  --category web-development

# 2. Data Analysis with Python (33 cards)
python manage.py generate_course "Data Analysis with Python: From Raw Data to Insights" \
  --requirements "pandas, NumPy, visualization, EDA, statistics, feature engineering" \
  --category data-science

# 3. UI/UX Design Mastery (32 cards)
python manage.py generate_course "UI/UX Design Mastery: User-Centered Design" \
  --requirements "User research, information architecture, wireframing, visual design, prototyping, usability testing" \
  --category ui-ux-design

# 4. Digital Marketing Strategy (32 cards)
python manage.py generate_course "Digital Marketing Strategy: From Zero to Full Funnel" \
  --requirements "Marketing funnel, SEO, content marketing, social media, email, paid ads, analytics, CRO" \
  --category digital-marketing

# 5. Advanced Python (34 cards)
python manage.py generate_course "Advanced Python: Design Patterns, Performance & Production Code" \
  --requirements "Decorators, metaclasses, design patterns, concurrency, testing, packaging, type hints" \
  --category web-development

# 6. Deep Learning (34 cards)
python manage.py generate_course "Deep Learning & Neural Networks: From Theory to TensorFlow" \
  --requirements "Neural networks, backpropagation, CNNs, RNNs, LSTMs, attention, optimizers, deployment" \
  --category data-science

# 7. React & TypeScript (33 cards)
python manage.py generate_course "React & TypeScript: Building Production Applications" \
  --requirements "Component architecture, TypeScript generics, state management, performance, testing, deployment" \
  --category web-development

# 8. Product Management (31 cards)
python manage.py generate_course "Product Management & Agile Leadership" \
  --requirements "Product strategy, prioritization, user stories, Scrum, Kanban, OKRs, metrics, stakeholders" \
  --category entrepreneurship

# 9. Cloud & DevOps (34 cards)
python manage.py generate_course "Cloud & DevOps Engineering: AWS, Docker, Kubernetes & CI/CD" \
  --requirements "Docker, Kubernetes, AWS, Terraform, CI/CD, monitoring, security, cost optimization" \
  --category web-development
```

Then create bundles:

```bash
# Programming Bundle
python manage.py generate_bundle "Full Stack Developer Career Path" \
  --courses "JavaScript Essentials,TypeScript Fundamentals,React & TypeScript,Advanced Python,SQL for Beginners"

# AI/ML Bundle
python manage.py generate_bundle "AI & Machine Learning Engineer Track" \
  --courses "Machine Learning for Beginners,Data Analysis with Python,Deep Learning & Neural Networks"

# Cybersecurity Bundle
python manage.py generate_bundle "Cybersecurity Specialist Path" \
  --courses "Cybersecurity Fundamentals,Cloud & DevOps Engineering"

# Design Bundle
python manage.py generate_bundle "UI/UX Designer Professional Track" \
  --courses "UI/UX Design Mastery"

# Business/Marketing Bundle
python manage.py generate_bundle "Digital Marketing & Business Strategist" \
  --courses "Digital Marketing Strategy,Product Management & Agile Leadership,Building Your MVP"
```

---

## ⚠️ Troubleshooting

### Course Generation Fails

**Problem:** API returns error or course has < 30 cards

**Solutions:**
1. Check `ANTHROPIC_API_KEY` is set correctly
2. Verify API key has sufficient credits
3. Check server logs: `tail -f /var/log/eusam-backend.log`
4. Ensure topic is specific enough (not too broad like "Programming")

### Bundles Not Finding Courses

**Problem:** Bundle created but has 0 courses

**Solutions:**
1. Check course titles match exactly (case-sensitive)
2. Ensure courses are published (`status='published'`)
3. Run bundle generation after all courses are created
4. Use `--courses` flag with exact titles from database

### Rate Limiting

**Problem:** "Too many requests" error

**Solution:**
- Anthropic API has rate limits
- Wait 60 seconds between bulk generations
- Generate 5-10 courses at a time, not 50 at once

---

## 🚀 Deployment

After generating courses on the server:

```bash
# SSH to server
ssh ubuntu@your-server

# Generate courses
cd /home/ubuntu/.openclaw/workspace-architect/E-USAM/backend
source venv/bin/activate
python manage.py generate_course "Your Topic Here"

# Restart backend to ensure changes are live
sudo systemctl restart eusam-backend

# Check status
sudo systemctl status eusam-backend
```

Frontend will automatically fetch new courses via the API.

---

## 📊 Quality Metrics

Every generated course is automatically validated for:
- ✅ Minimum 30 cards
- ✅ Proper card type distribution (50% knowledge, 25% quiz, 15% action, 7% discussion, 3% power)
- ✅ All cards have required fields (title, content, details, points, order)
- ✅ Knowledge cards have explanation + example + whyItMatters
- ✅ Quiz cards have 4 options + correct answer + explanation
- ✅ Action cards have timeLimit + expectedOutput + instructorTip
- ✅ First card marked as preview
- ✅ Sequential ordering (1, 2, 3...)

If validation fails, course creation is rejected and you'll see error details.

---

## 🎯 Next Steps

1. **Generate Core Courses**: Use the commands above to create 9 flagship courses
2. **Create Bundles**: Group courses into domain-specific learning paths
3. **Test**: Visit `/bundles` page to verify bundles display correctly
4. **Iterate**: Generate more courses as needed using the same commands

The system is fully production-ready. Just run the commands and the platform will have professional-grade content!
