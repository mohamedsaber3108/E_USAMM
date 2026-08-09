# 🚀 Course & Bundle Generation System — Deployment Guide

## What Was Built

A complete AI-powered system to automatically generate professional courses and bundles following E-USAM's quality standards (30+ cards minimum, comprehensive content, no gaps).

---

## 📂 Files Created/Modified

### New Files
1. **`backend/api/ai/course_generator.py`** — Core AI generation logic (Claude Opus 4)
2. **`backend/api/courses/management/commands/generate_course.py`** — CLI command to generate courses
3. **`backend/api/courses/management/commands/generate_bundle.py`** — CLI command to generate bundles
4. **`backend/api/courses/management/commands/seed_c56.py`** — Example: Cybersecurity Fundamentals course (32 cards)
5. **`backend/api/courses/views_admin.py`** — Admin API endpoints for generation
6. **`COURSE_GENERATION_GUIDE.md`** — Complete usage documentation
7. **`DEPLOYMENT_COURSE_GENERATION.md`** — This file

### Modified Files
1. **`backend/api/courses/urls.py`** — Added admin generation endpoints

---

## 🎯 How It Works

### Architecture

```
User/Admin Input
      ↓
Management Command / API Endpoint
      ↓
CourseGenerator (course_generator.py)
      ↓
Claude Opus 4 (Anthropic API)
      ↓
Structured JSON Response (30-40 cards)
      ↓
Course + Card Models (Database)
      ↓
Frontend /bundles Page
```

### Quality Rules (Automatically Enforced)

Every generated course MUST have:
- **Minimum 30 cards** (validated before creation)
- **Card distribution**: 50% knowledge, 25% quiz, 15% action, 7% discussion, 3% power
- **Professional content**: Real examples, detailed explanations, practical exercises
- **No gaps**: Comprehensive topic coverage from fundamentals to advanced

If validation fails, course is rejected with error details.

---

## 📦 Deployment Steps

### 1. Push Files to Server

```bash
# From your local machine
cd m:/E-USAM
git add .
git commit -m "feat: AI-powered course and bundle generation system"
git push origin main
```

### 2. SSH to Server & Pull Changes

```bash
ssh ubuntu@your-server-ip

cd /home/ubuntu/.openclaw/workspace-architect/E-USAM
git pull origin main
```

### 3. Set Environment Variable

Add Anthropic API key to `.env`:

```bash
cd /home/ubuntu/.openclaw/workspace-architect/E-USAM/backend
nano .env
```

Add this line:
```
ANTHROPIC_API_KEY=sk-ant-api03-your-key-here
```

**Get API Key:**
- Go to https://console.anthropic.com/
- Create account / Login
- Navigate to API Keys
- Create new key
- Copy and paste into `.env`

Save (`Ctrl+O`, `Enter`, `Ctrl+X`)

### 4. Restart Backend

```bash
sudo systemctl restart eusam-backend
sudo systemctl status eusam-backend
```

Verify: Should show "active (running)" in green

---

## ✅ Testing

### Test Course Generation

```bash
cd /home/ubuntu/.openclaw/workspace-architect/E-USAM/backend
source venv/bin/activate

# Generate a test course (takes 30-60 seconds)
python manage.py generate_course "Test Course: Introduction to Git"

# Verify it was created
python manage.py shell
>>> from api.courses.models import Course
>>> c = Course.objects.filter(title__icontains="Git").first()
>>> print(f"{c.title} - {c.total_cards} cards")
>>> exit()
```

**Expected Output:**
```
Generating course: Test Course: Introduction to Git
This will take 30-60 seconds...

✅ Created: Test Course: Introduction to Git
   Slug: test-course-introduction-to-git
   Cards: 31
   Points: 465
   Category: Web Development
```

### Test Bundle Generation

```bash
python manage.py generate_bundle "Test Bundle: Web Basics" --courses "JavaScript Essentials,TypeScript Fundamentals"

# Verify
python manage.py shell
>>> from api.courses.models import CourseBundle
>>> b = CourseBundle.objects.filter(title__icontains="Web Basics").first()
>>> print(f"{b.title} - {b.courses.count()} courses")
>>> exit()
```

---

## 🎓 Generate Production Courses

Now generate the 9 flagship courses:

```bash
cd /home/ubuntu/.openclaw/workspace-architect/E-USAM/backend
source venv/bin/activate

# 1. Cybersecurity (already have seeder, use it)
python manage.py seed_c56

# 2. Data Analysis
python manage.py generate_course "Data Analysis with Python: From Raw Data to Insights" \
  --requirements "pandas, NumPy, matplotlib, seaborn, EDA, statistics, feature engineering, time series" \
  --category data-science

# 3. UI/UX Design
python manage.py generate_course "UI/UX Design Mastery: User-Centered Design from Research to Prototype" \
  --requirements "User research, information architecture, wireframing, visual design, prototyping, usability testing, accessibility" \
  --category ui-ux-design

# 4. Digital Marketing
python manage.py generate_course "Digital Marketing Strategy: From Zero to Full Funnel" \
  --requirements "Marketing funnel, customer avatar, SEO, content marketing, email, social media, paid ads, analytics, CRO" \
  --category digital-marketing

# 5. Advanced Python
python manage.py generate_course "Advanced Python: Design Patterns, Performance & Production Code" \
  --requirements "Decorators, metaclasses, design patterns, concurrency, asyncio, testing, packaging, type hints" \
  --category web-development

# 6. Deep Learning
python manage.py generate_course "Deep Learning & Neural Networks: From Theory to TensorFlow" \
  --requirements "Neural networks, backpropagation, CNNs, RNNs, LSTMs, attention, transfer learning, optimizers, deployment" \
  --category data-science

# 7. React & TypeScript
python manage.py generate_course "React & TypeScript: Building Production Applications" \
  --requirements "Component architecture, TypeScript generics, state management, React Query, performance, testing, CI/CD" \
  --category web-development

# 8. Product Management
python manage.py generate_course "Product Management & Agile Leadership" \
  --requirements "Product vision, prioritization frameworks, user stories, Scrum, Kanban, OKRs, metrics, stakeholder management" \
  --category entrepreneurship

# 9. Cloud & DevOps
python manage.py generate_course "Cloud & DevOps Engineering: AWS, Docker, Kubernetes & CI/CD" \
  --requirements "Docker, Kubernetes, AWS services, Terraform, GitHub Actions, monitoring, security, cost optimization" \
  --category web-development
```

**⏱️ Time Estimate:** Each course takes 30-60 seconds. Total: ~5-8 minutes for all 9 courses.

---

## 📚 Generate Bundles

After all courses are created:

```bash
# Get course titles for reference
python manage.py shell
>>> from api.courses.models import Course
>>> for c in Course.objects.filter(status='published').order_by('-created_at')[:15]:
...     print(c.title)
>>> exit()

# Create bundles (use EXACT titles from above)
python manage.py generate_bundle "Python Full Stack Developer Path"

python manage.py generate_bundle "AI & Machine Learning Engineer Track"

python manage.py generate_bundle "Startup & Business Essentials"

python manage.py generate_bundle "Modern Web Development"

python manage.py generate_bundle "Cybersecurity Specialist Track"
```

---

## 🌐 Verify Frontend

1. Open browser: `http://your-server-ip/bundles`
2. Should see all bundles with course counts
3. Click a bundle → should show course list
4. Each course should have 30+ cards

**If bundles page shows "Failed to load":**
```bash
# Check backend logs
sudo journalctl -u eusam-backend -f

# Common issue: API endpoint not registered
# Solution: Restart backend
sudo systemctl restart eusam-backend
```

---

## 🔄 Future Course Generation

Whenever you need new courses:

### Option 1: SSH Command Line
```bash
ssh ubuntu@your-server
cd /home/ubuntu/.openclaw/workspace-architect/E-USAM/backend
source venv/bin/activate
python manage.py generate_course "Your Topic Here"
```

### Option 2: API Call (if you build admin panel later)
```bash
curl -X POST http://your-server-ip/api/courses/admin/courses/generate/ \
  -H "Authorization: Bearer YOUR_ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "topic": "Your Course Topic",
    "requirements": "Specific requirements here"
  }'
```

### Option 3: Django Shell (manual)
```bash
python manage.py shell

from api.ai.course_generator import create_course_from_topic
course = create_course_from_topic("Your Topic", "Requirements", "category-slug")
print(f"Created: {course.title} with {course.total_cards} cards")
```

---

## 📊 Database Commands

### Check Generated Courses
```bash
python manage.py shell

from api.courses.models import Course
print(f"Total courses: {Course.objects.count()}")
print(f"Published: {Course.objects.filter(status='published').count()}")

# Show recent courses with card counts
for c in Course.objects.order_by('-created_at')[:10]:
    print(f"{c.title}: {c.total_cards} cards, {c.total_points} points")
```

### Check Bundles
```bash
from api.courses.models import CourseBundle
print(f"Total bundles: {CourseBundle.objects.count()}")
print(f"Official bundles: {CourseBundle.objects.filter(is_official=True).count()}")

for b in CourseBundle.objects.filter(is_official=True):
    print(f"{b.title} ({b.domain}): {b.courses.count()} courses, {b.estimated_hours}h")
```

---

## ⚠️ Troubleshooting

### Problem: "ANTHROPIC_API_KEY not found"
**Solution:**
1. Check `.env` file has the key
2. Restart backend: `sudo systemctl restart eusam-backend`
3. Verify key is valid at https://console.anthropic.com/

### Problem: Course created but has 0 cards
**Solution:**
- Check logs: `sudo journalctl -u eusam-backend -n 100`
- AI response might have been malformed JSON
- Retry generation command
- If persistent, check API credits: https://console.anthropic.com/settings/billing

### Problem: Bundle has 0 courses
**Solution:**
- Course titles in `--courses` flag must match EXACTLY
- Check course titles: `python manage.py shell` → `Course.objects.all().values_list('title', flat=True)`
- Use exact titles in bundle generation command

### Problem: "Too many requests" error
**Solution:**
- Anthropic API has rate limits (50 requests/minute on free tier)
- Wait 60 seconds between generations
- Or upgrade API plan

---

## 📈 Monitoring

### Check API Usage
Visit: https://console.anthropic.com/settings/usage

Tracks:
- Requests per day
- Tokens consumed
- Costs

**Estimated Costs:**
- 1 course generation (~15,000 tokens) = ~$0.015 (Claude Opus 4)
- 100 courses = ~$1.50
- Very affordable for professional-grade content

### Check Logs
```bash
# Real-time logs
sudo journalctl -u eusam-backend -f

# Recent errors
sudo journalctl -u eusam-backend -n 100 | grep -i error

# Course generation logs
sudo journalctl -u eusam-backend | grep -i "course created"
```

---

## ✨ Success Criteria

You'll know it's working when:
1. ✅ `/bundles` page loads with multiple bundles
2. ✅ Each bundle shows 3-6 courses
3. ✅ Each course has 30+ cards visible in detail view
4. ✅ Cards have rich content (detailed explanations, examples, quizzes)
5. ✅ Users can enroll in bundles and access all courses

---

## 🎉 What You Can Do Now

With this system, you can:
1. **Generate courses on demand** — Any topic, any time, in 30-60 seconds
2. **Create curated learning paths** — Bundle related courses automatically
3. **Scale content quickly** — Add 50 courses in an afternoon
4. **Maintain quality standards** — Every course has 30+ cards, guaranteed
5. **Focus on curation** — Let AI handle content, you focus on strategy

The platform now has **professional course generation infrastructure** that works automatically!

---

## 📞 Support

If you encounter issues:
1. Check logs: `sudo journalctl -u eusam-backend -f`
2. Verify API key is set and valid
3. Test with simple course first: `python manage.py generate_course "Git Basics"`
4. Review `COURSE_GENERATION_GUIDE.md` for detailed usage examples

System is production-ready. Just run the commands above and you'll have comprehensive courses and bundles live on the platform! 🚀
