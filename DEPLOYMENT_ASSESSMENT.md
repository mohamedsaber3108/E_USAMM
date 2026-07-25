# Assessment System Deployment Guide

## Overview
This deploys Phase 1-5 of the Final Assessment & Certification Architecture:
- ✅ Database models (CourseAssessment, AssessmentQuestion, AssessmentAttempt)
- ✅ Assessment generator service (AI-powered question generation)
- ✅ Backend API endpoints (fetch/start/submit/results/generate)
- ✅ Frontend assessment page
- ✅ Completion logic fix (interactive cards now require actual completion)

---

## Step 1: Run Database Migration

```bash
cd ~/.openclaw/workspace-architect/E-USAM/backend
source .venv/bin/activate
python manage.py migrate
```

**Expected output:**
```
Running migrations:
  Applying courses.0105_course_assessment_models... OK
```

**Verify migration:**
```bash
python manage.py showmigrations courses | grep 0105
```
Should show: `[X] 0105_course_assessment_models`

---

## Step 2: Build Frontend

```bash
cd ~/.openclaw/workspace-architect/E-USAM/frontend
npm run build
```

**Expected:** Build completes without errors, creates `dist/` directory.

---

## Step 3: Deploy Frontend

```bash
sudo cp -r dist/* /var/www/hub/
```

**Verify:**
```bash
ls -la /var/www/hub/index.html
```

---

## Step 4: Restart Django (Gunicorn)

```bash
# Kill old processes
pkill -f 'gunicorn.*8002'

# Start fresh
cd ~/.openclaw/workspace-architect/E-USAM/backend
source .venv/bin/activate
gunicorn config.wsgi:application --bind 127.0.0.1:8002 --workers 3 --timeout 120 --daemon

# Verify running
curl -s http://127.0.0.1:8002/api/v1/health/ | jq .
```

**Expected:** `{"status": "ok", "time": "..."}`

---

## Step 5: Enable Assessment for a Course (Admin)

### Via Django Admin (Browser)

1. Go to: `https://your-domain.com/admin/courses/course/`
2. Edit a course (e.g., "Career Success Lab")
3. Check these boxes:
   - ☑ **Require assessment**
   - ☑ **Require card completion** (should already be checked)
4. Save

### Generate Assessment Questions (API)

**As admin user**, call:

```bash
curl -X POST "http://127.0.0.1:8002/api/v1/courses/career-success-lab/assessment/generate/" \
  -H "Content-Type: application/json" \
  -H "Cookie: your-admin-session-cookie" \
  -d '{"question_count": 20}'
```

**Expected response:**
```json
{
  "message": "Assessment generated successfully.",
  "assessment_id": 1,
  "questions_generated": 20,
  "questions_saved": 20
}
```

**Or via Django shell:**
```bash
python manage.py shell
```
```python
from api.courses.models import Course
from services.assessment_generator import get_assessment_generator

course = Course.objects.get(slug='career-success-lab')
generator = get_assessment_generator()
result = generator.generate_assessment(course, question_count=20)
assessment = generator.save_assessment(course, result['questions'])
print(f"Generated {assessment.questions.count()} questions")
exit()
```

---

## Step 6: Test the Flow

### As a Learner:

1. **Enroll in the course** (with `require_assessment=True`)
2. **Complete ALL cards** (interactive cards must be answered, not just viewed)
3. **When you complete the last card:**
   - Modal appears: "Final Assessment Required" 📝
   - Button: "Take Assessment"
4. **Click "Take Assessment"** → navigates to `/course/{slug}/assessment`
5. **Assessment page shows:**
   - Passing score (default: 70%)
   - Max attempts (default: 3)
   - Time limit (default: none)
   - "Start Assessment" button
6. **Take the assessment:**
   - Questions appear one by one
   - Progress bar tracks answered questions
   - Timer (if time limit set)
   - Navigate between questions
   - Submit answers
7. **Results screen:**
   - Score, pass/fail status
   - Correct answers count
   - Attempts remaining
   - Button to retry (if failed)
8. **On pass:**
   - Enrollment marked "completed"
   - Certificate auto-generated (if course has certificates enabled)
   - Certificate appears in `/certificates`

---

## API Endpoints (for testing)

### Fetch Assessment Info
```bash
GET /api/v1/courses/{slug}/assessment/
```

### Start Attempt
```bash
POST /api/v1/courses/{slug}/assessment/start/
```

### Submit Answers
```bash
POST /api/v1/courses/{slug}/assessment/submit/
Body: {"attempt_id": 1, "answers": {"123": 2, "124": 0}}
```

### View Results
```bash
GET /api/v1/courses/{slug}/assessment/results/
```

### Generate Questions (Admin Only)
```bash
POST /api/v1/courses/{slug}/assessment/generate/
Body: {"question_count": 25}
```

---

## Troubleshooting

### Assessment not showing?
- Check course has `require_assessment=True` in admin
- Check progress is 100% (all cards completed, not just revealed)
- Check browser console for errors

### Questions not generated?
- Check AWS credentials in `.env`:
  ```
  AWS_ACCESS_KEY_ID=...
  AWS_SECRET_ACCESS_KEY=...
  ```
- Check Django logs:
  ```bash
  tail -f ~/.openclaw/workspace-architect/E-USAM/backend/logs/django.log
  ```

### Frontend not updating?
- Clear browser cache (Ctrl+Shift+R)
- Check nginx serves latest files:
  ```bash
  ls -lt /var/www/hub/assets/*.js | head -1
  ```

### Migration fails?
- Check for existing data conflicts
- View error:
  ```bash
  python manage.py migrate --verbosity 2
  ```

---

## Database Schema Reference

### CourseAssessment (1:1 with Course)
- `passing_score` (default: 70%)
- `max_attempts` (default: 3, 0 = unlimited)
- `time_limit_minutes` (default: 0 = none)
- `question_count` (default: 20)
- `shuffle_questions` (default: True)
- `shuffle_options` (default: True)
- `show_correct_answers` (default: True)

### AssessmentQuestion (many per assessment)
- `question_type` (mcq | true_false | multi_select)
- `difficulty` (easy | medium | hard)
- `question_text` / `question_text_ar` (bilingual)
- `options` (JSON array)
- `explanation` / `explanation_ar`
- `topic`, `points`, `order`
- `source_card` (FK to Card, nullable)

### AssessmentAttempt (many per user+assessment)
- `attempt_number` (1, 2, 3...)
- `status` (in_progress | submitted | passed | failed | expired)
- `questions_presented` (shuffled IDs)
- `answers` (JSON: {question_id: selected_index})
- `score`, `passed`, `correct_answers`
- `started_at`, `submitted_at`, `time_spent_seconds`

---

## What's Next?

**Phase 6: Admin Dashboard** (future work)
- Toggle `require_assessment` per course in a custom admin UI
- Preview/edit generated questions
- View attempt analytics (pass rates, avg scores)
- Manually adjust question pool

**AI Quality Improvements:**
- Add validation to ensure questions derive from actual course content
- Filter out generic/trivial questions
- Adjust difficulty distribution based on course complexity

**Learner Experience:**
- Show assessment status badge on course cards
- Assessment preview on course detail page
- Retake cooldown period (e.g., 24h between attempts)

---

## Files Changed

### Backend
- `backend/api/courses/models.py` — new models + fields
- `backend/api/courses/views.py` — added `assessment_required` flag
- `backend/api/courses/views_assessment.py` — NEW (assessment endpoints)
- `backend/api/courses/urls.py` — assessment routes
- `backend/api/courses/admin.py` — assessment admin
- `backend/api/courses/migrations/0105_course_assessment_models.py` — NEW
- `backend/services/assessment_generator.py` — NEW (AI question generation)

### Frontend
- `frontend/src/pages/CourseAssessment.tsx` — NEW (assessment UI)
- `frontend/src/pages/CoursePlayer.tsx` — assessment prompt + cleanup
- `frontend/src/api/index.ts` — added `assessment_required` to response type
- `frontend/src/App.tsx` — assessment route

---

**Deployment Date:** 2026-07-25  
**Status:** Ready to deploy ✅
