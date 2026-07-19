# 🚀 E-USAM - QUICK START DEPLOYMENT

**Target:** Production Ubuntu server  
**Time:** ~15 minutes  
**Prerequisites:** Server with PostgreSQL, Redis, Nginx installed

---

## ⚡ ONE-COMMAND DEPLOYMENT

```bash
cd /home/ubuntu/.openclaw/workspace-architect/E-USAM && ./DEPLOY.sh
```

That's it! The existing `DEPLOY.sh` handles everything.

---

## 📝 STEP-BY-STEP (If you prefer manual)

### 1. Pull Latest Code
```bash
cd /home/ubuntu/.openclaw/workspace-architect/E-USAM
git pull origin main
```

### 2. Backend
```bash
cd backend
source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py collectstatic --noinput
```

### 3. Frontend
```bash
cd ../frontend
npm install
npm run build
sudo cp -r dist/* /var/www/eusam/
```

### 4. Restart
```bash
sudo systemctl restart eusam-backend
sudo systemctl restart nginx
```

### 5. Verify
```bash
curl http://localhost:8000/api/v1/health/
sudo systemctl status eusam-backend
```

---

## 🔧 ENVIRONMENT SETUP (First Time Only)

Create `backend/.env`:

```bash
# Core
SECRET_KEY=your-secret-key
DEBUG=False
ALLOWED_HOSTS=your-domain.com

# Database
DB_NAME=eusam_db
DB_USER=eusam_user
DB_PASSWORD=your-password
DB_HOST=localhost
DB_PORT=5432

# Redis
REDIS_URL=redis://localhost:6379/0

# AWS Bedrock (AI)
AWS_ACCESS_KEY_ID=your-aws-key
AWS_SECRET_ACCESS_KEY=your-aws-secret
AWS_BEDROCK_REGION=us-east-2
AI_PROVIDER=bedrock
AI_MODEL=amazon.nova-lite-v1:0

# Frontend
FRONTEND_URL=https://your-domain.com
```

---

## 📚 GENERATE FIRST COURSES

### Option 1: Via Django Shell (Recommended for testing)

```bash
python manage.py shell

from services.unified_course_generator import generate_course_from_topic

# Generate a test course
result = generate_course_from_topic(
    topic="Introduction to Python Programming",
    requirements="Cover basics, syntax, data types, control flow",
    category_slug="web-development"
)

print(result)
```

### Option 2: Via Masar AI (Production method)

1. Login as user
2. Open AI Coach
3. Ask: "I want to learn Kubernetes"
4. If course doesn't exist, Masar auto-creates CourseRequest
5. Admin approves → Course auto-generates
6. User gets notification when ready

### Option 3: Admin Panel (Manual)

1. Go to `/admin`
2. Navigate to: Courses → Course Requests
3. Click "Add Course Request"
4. Fill form → Save
5. Click "Approve" button
6. Background task generates course
7. Review → Publish

---

## 🎯 KEY FEATURES

### ✅ Automatic Course Generation
- **Min 30 cards** per course (enforced)
- **Bilingual** (Arabic/English)
- **5-8 modules** with progressive difficulty
- **Quality validated** before publish

### ✅ Masar AI Integration
- Auto-detects missing courses
- Creates CourseRequests automatically
- Recommends from catalog
- Generates bundles (2+ courses)

### ✅ Admin Control
- Toggle auto/manual generation
- Review quality before publish
- Edit courses after generation
- Monitor generation progress

---

## 🔍 VERIFY DEPLOYMENT

### Test Backend
```bash
curl http://localhost:8000/api/v1/health/
# Should return: {"status": "healthy"}
```

### Test Frontend
```bash
curl https://your-domain.com
# Should return: HTML content
```

### Test AI Service
```bash
python manage.py shell

from services.ai_service import get_ai_service
ai = get_ai_service()
response = ai._call_api(
    prompt="Say hello",
    task_type=ai.TaskType.LEARNING_COACH,
    max_tokens=50
)
print(response)
# Should return AI response
```

---

## 📊 MONITOR

```bash
# Backend logs
sudo journalctl -u eusam-backend -f

# Worker logs
sudo journalctl -u eusam-worker -f

# Nginx logs
tail -f /var/log/nginx/access.log
tail -f /var/log/nginx/error.log

# Check services
sudo systemctl status eusam-backend
sudo systemctl status eusam-worker
sudo systemctl status postgresql
sudo systemctl status redis
sudo systemctl status nginx
```

---

## 🐛 TROUBLESHOOTING

### Backend won't start
```bash
# Check logs
sudo journalctl -u eusam-backend -n 50

# Common fixes
cd /home/ubuntu/.openclaw/workspace-architect/E-USAM/backend
source venv/bin/activate
python manage.py check
python manage.py migrate
```

### Course generation fails
```bash
# Check worker is running
sudo systemctl status eusam-worker

# Check AI credentials
python manage.py shell
>>> import os
>>> print(os.getenv('AWS_ACCESS_KEY_ID'))
>>> print(os.getenv('AWS_SECRET_ACCESS_KEY'))
```

### Frontend not loading
```bash
# Rebuild
cd /home/ubuntu/.openclaw/workspace-architect/E-USAM/frontend
npm run build
sudo cp -r dist/* /var/www/eusam/
sudo systemctl restart nginx
```

---

## 📖 FULL DOCUMENTATION

For comprehensive documentation, see:
- **`FINAL_PRODUCTION_REVIEW.md`** - Complete architecture, integrations, deployment
- **`COURSE_GENERATION_GUIDE.md`** - AI course generation details
- **`README.md`** - Project overview

---

## 🎉 SUCCESS!

If all services are running and tests pass, your platform is live!

**Next steps:**
1. Create admin account: `python manage.py createsuperuser`
2. Login to admin: `https://your-domain.com/admin`
3. Create first courses (see "Generate First Courses" above)
4. Test Masar AI chat
5. Invite beta users

---

**Platform is production-ready. Start building your course catalog!** 🚀
