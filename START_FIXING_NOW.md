# 🚀 START FIXING NOW - QUICK CHECKLIST

**Goal:** Get E-USAM production-ready in 2 weeks  
**Current Status:** 60% ready (excellent code, needs infrastructure)  
**Time Required:** 5-8 days of focused work

---

## ⚡ TODAY (DAY 1) - 4 hours

### 1. PostgreSQL Setup (1.5 hours)

```bash
# Install PostgreSQL
# Option A: Docker (recommended)
docker run -d --name postgres-eusam -p 5432:5432 \
  -e POSTGRES_DB=eusam_db \
  -e POSTGRES_USER=eusam_user \
  -e POSTGRES_PASSWORD=changeme123 \
  postgres:15-alpine

# Option B: Windows installer from postgresql.org
```

**Update config/settings/production.py:**
```python
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.getenv("POSTGRES_DB", "eusam_db"),
        "USER": os.getenv("POSTGRES_USER", "eusam_user"),
        "PASSWORD": os.getenv("POSTGRES_PASSWORD", "changeme123"),
        "HOST": os.getenv("POSTGRES_HOST", "localhost"),
        "PORT": os.getenv("POSTGRES_PORT", "5432"),
    }
}
```

**Update .env:**
```env
POSTGRES_DB=eusam_db
POSTGRES_USER=eusam_user
POSTGRES_PASSWORD=changeme123
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
```

**Migrate:**
```bash
cd m:/E-USAM/backend
python manage.py migrate --settings=config.settings.production
python manage.py loaddata fixtures/*.json
```

✅ **Checkpoint:** `python manage.py check --settings=config.settings.production`

---

### 2. Redis Setup (30 minutes)

```bash
# Docker (recommended)
docker run -d --name redis-eusam -p 6379:6379 redis:7-alpine

# Test
redis-cli ping  # Should return: PONG
```

**Test Django connection:**
```bash
python manage.py shell
```
```python
from django.core.cache import cache
cache.set('test', 'working', 30)
print(cache.get('test'))  # Should print: working
```

✅ **Checkpoint:** Redis responding and Django can cache

---

### 3. SECRET_KEY Fix (15 minutes)

**Generate new key:**
```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

**Update .env:**
```env
SECRET_KEY=<paste-generated-key>
```

**Fix config/settings/base.py line 32:**
```python
# OLD:
SECRET_KEY = os.getenv("SECRET_KEY", default="secret_key")

# NEW:
SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY:
    raise ValueError("SECRET_KEY must be set in environment")
```

✅ **Checkpoint:** Server starts with no SECRET_KEY warnings

---

### 4. Email Setup - Brevo (45 minutes)

**Get API key:**
1. Sign up at https://www.brevo.com/ (free)
2. Go to SMTP & API → API Keys
3. Create new key

**Update .env:**
```env
BREVO_API_KEY=xkeysib-your-key-here
DEFAULT_FROM_EMAIL=career@usamif.com
```

**Test:**
```bash
python manage.py shell
```
```python
from django.core.mail import send_mail
send_mail(
    'E-USAM Test Email',
    'Email service is working!',
    'career@usamif.com',
    ['your-test-email@example.com'],
    fail_silently=False,
)
```

✅ **Checkpoint:** Test email received in inbox

---

## 📅 DAY 2 - 4 hours

### 5. AWS Bedrock Configuration (2 hours)

**Update .env:**
```env
# Keep existing
ANTHROPIC_API_KEY=your-key

# Add AWS
AWS_ACCESS_KEY_ID=<user-will-provide>
AWS_SECRET_ACCESS_KEY=<user-will-provide>
AWS_REGION=us-east-1
AWS_BEDROCK_REGION=us-east-1

# Choose provider
AI_PROVIDER=bedrock
AI_MODEL=anthropic.claude-3-5-sonnet-20241022-v2:0
```

**Update services/ai_service.py** (see PRODUCTION_FIXES_IMPLEMENTATION.md, Fix #5)

**Test:**
```python
from services.ai_service import get_ai_service
service = get_ai_service()
result = service.coach_respond([], "Hello, I need career advice")
print(result)
```

✅ **Checkpoint:** AI responds via Bedrock

---

### 6. docker-compose.yml Creation (2 hours)

**Create m:/E-USAM/docker-compose.yml** (see PRODUCTION_FIXES_IMPLEMENTATION.md, Fix #6)

**Create .env for Docker:**
```env
POSTGRES_DB=eusam_production
POSTGRES_USER=eusam_user
POSTGRES_PASSWORD=strong-password-here
SECRET_KEY=<generated-key>
ANTHROPIC_API_KEY=<your-key>
AWS_ACCESS_KEY_ID=<your-key>
AWS_SECRET_ACCESS_KEY=<your-secret>
BREVO_API_KEY=<your-key>
```

**Test:**
```bash
cd m:/E-USAM
docker-compose up -d
docker-compose ps  # All should be "Up"
docker-compose logs backend | tail -20
```

**Check endpoints:**
```bash
curl http://localhost:8000/api/v1/health/
curl http://localhost:3000/
```

✅ **Checkpoint:** All containers running, APIs responding

---

## 📅 DAY 3 - 3 hours

### 7. Translation Decision (30 minutes)

**Recommendation: Remove for now**

**Edit config/settings/base.py:**
```python
INSTALLED_APPS = [
    # "modeltranslation",  # COMMENT OUT THIS LINE
    "unfold",
    ...
]
```

**Test:**
```bash
python manage.py check
# Should have no modeltranslation warnings
```

✅ **Checkpoint:** No translation errors, bilingual fixtures still work

---

### 8. Frontend API Client Completion (2.5 hours)

**Update frontend/src/api/index.ts** (see PRODUCTION_FIXES_IMPLEMENTATION.md, Fix #8)

Add:
- `analyticsApi` (getMyActivity, getMyStats)
- Complete `aiCoachApi` (analyzeAssessment, getPathRecommendation, getTutorHelp, evaluateSubmission)
- `badgeProgressApi` (getBadgeProgress)

**Test in browser:**
```bash
cd m:/E-USAM/frontend
npm run dev
# Login and test AI Coach page, Badges page
```

✅ **Checkpoint:** All API calls working from frontend

---

## 📅 DAY 4 - 3 hours

### 9. Admin Configuration Models (2 hours)

**Create singleton models** (see PRODUCTION_FIXES_IMPLEMENTATION.md, Fix #9)

**Add to api/core/models.py:**
- `AIConfiguration`
- `RateLimitConfiguration`
- `EmailConfiguration`

**Register in admin:**
```python
from solo.admin import SingletonModelAdmin
```

**Migrate:**
```bash
python manage.py makemigrations
python manage.py migrate
```

**Test in admin:**
```bash
python manage.py runserver
# Visit http://localhost:8000/admin/
# Check sidebar for new config sections
```

✅ **Checkpoint:** Admin can configure AI, rate limits, email

---

### 10. Certificate Decision (1 hour)

**Recommendation: Remove field for now**

**Edit api/courses/models.py:**
```python
# Comment out or remove:
# has_certificates = models.BooleanField(default=False)
```

**Create migration:**
```bash
python manage.py makemigrations
python manage.py migrate
```

✅ **Checkpoint:** No certificate references, no errors

---

## 📅 DAY 5 - 2 hours

### 11. CORS Configuration Split (1 hour)

**config/settings/base.py:**
```python
# REMOVE CORS config (lines 429-436)
```

**config/settings/dev.py:**
```python
CORS_ALLOWED_ORIGINS = [
    "http://localhost:3000",
    "http://localhost:5173",
    "http://127.0.0.1:3000",
    "http://127.0.0.1:5173",
]
```

**config/settings/production.py:**
```python
CORS_ALLOWED_ORIGINS = [
    "https://eusam.com",
    "https://www.eusam.com",
]
```

✅ **Checkpoint:** Dev and prod CORS separated

---

### 12. Final Testing (1 hour)

**Full stack test:**
```bash
docker-compose down
docker-compose up -d
docker-compose ps  # All "Up"
```

**Check all services:**
- [ ] Backend API: http://localhost:8000/api/v1/
- [ ] Frontend: http://localhost:3000/
- [ ] Admin: http://localhost:8000/admin/
- [ ] Swagger: http://localhost:8000/swagger/
- [ ] PostgreSQL: `psql -U eusam_user -d eusam_db`
- [ ] Redis: `redis-cli ping`

**User flow test:**
1. Register new user
2. Enroll in course
3. Complete a card → Check XP earned
4. Check email notification received
5. Ask AI coach a question
6. View leaderboard
7. Check career paths

✅ **Checkpoint:** All features working end-to-end

---

## 📅 WEEK 2: LAUNCH PREP

### Day 6-7: High Priority Fixes
- [ ] Fix API schema warnings (add @extend_schema decorators)
- [ ] Add Sentry for error tracking
- [ ] Create professional email templates
- [ ] Write deployment documentation

### Day 8-9: Testing
- [ ] Load testing (100+ concurrent users)
- [ ] Security audit (`python manage.py check --deploy`)
- [ ] Browser compatibility testing
- [ ] Mobile responsive testing

### Day 10: Final Prep
- [ ] Set up staging environment
- [ ] Configure SSL certificates
- [ ] Set up automated backups
- [ ] Create rollback plan
- [ ] Write launch runbook

---

## ✅ DAILY CHECKLIST

**Copy this for each day:**

### Morning (Start of Day)
- [ ] Read today's tasks
- [ ] Check all services running (Docker)
- [ ] Pull latest code
- [ ] Create backup

### During Work
- [ ] Work on one task at a time
- [ ] Test after each fix
- [ ] Update checkpoint file
- [ ] Document any issues

### End of Day
- [ ] Run full test suite
- [ ] Commit changes
- [ ] Update progress document
- [ ] Note tomorrow's priorities

---

## 🆘 TROUBLESHOOTING

### PostgreSQL won't connect
```bash
# Check container running
docker ps | grep postgres

# Check logs
docker logs postgres-eusam

# Test direct connection
psql -h localhost -U eusam_user -d eusam_db
```

### Redis not responding
```bash
# Check container
docker ps | grep redis

# Check logs
docker logs redis-eusam

# Restart
docker restart redis-eusam
```

### Email not sending
```bash
# Check logs
docker-compose logs backend | grep email

# Test SMTP
python manage.py shell
from django.core.mail import send_mail
send_mail('Test', 'Body', 'from@example.com', ['to@example.com'])
```

### Docker build fails
```bash
# Clean rebuild
docker-compose down -v
docker-compose build --no-cache
docker-compose up -d
```

---

## 📊 PROGRESS TRACKER

Track your progress daily:

| Day | Tasks | Status | Time | Issues |
|-----|-------|--------|------|--------|
| 1 | PostgreSQL, Redis, SECRET_KEY, Email | ⏸️ | 4h | - |
| 2 | AWS Bedrock, docker-compose | ⏸️ | 4h | - |
| 3 | Translation, Frontend API | ⏸️ | 3h | - |
| 4 | Admin Config, Certificates | ⏸️ | 3h | - |
| 5 | CORS, Final Testing | ⏸️ | 2h | - |
| 6-7 | High Priority Fixes | ⏸️ | 8h | - |
| 8-9 | Testing & Security | ⏸️ | 8h | - |
| 10 | Launch Prep | ⏸️ | 4h | - |

**Total Time:** ~36 hours (5 days of focused work)

---

## 🎯 SUCCESS CRITERIA

After 5 days, you should have:

- ✅ All 11 critical/high-priority fixes complete
- ✅ PostgreSQL running with all data migrated
- ✅ Redis caching and rate limiting working
- ✅ Email notifications delivering
- ✅ AI features working (Anthropic + Bedrock)
- ✅ Docker Compose deployment tested
- ✅ Admin can configure system settings
- ✅ Frontend API fully connected
- ✅ All user flows working end-to-end
- ✅ No critical warnings or errors

**You'll be ready for staging deployment!**

---

## 📞 NEED HELP?

**If stuck, check:**
1. [PRODUCTION_FIXES_IMPLEMENTATION.md](./PRODUCTION_FIXES_IMPLEMENTATION.md) - Detailed instructions
2. [PRODUCTION_READINESS_AUDIT_REPORT.md](./PRODUCTION_READINESS_AUDIT_REPORT.md) - Full context
3. Docker logs: `docker-compose logs service-name`
4. Django errors: Check `backend/logs/` directory

**Common issues:**
- Port already in use → Stop existing service
- Permission denied → Run with sudo or check file permissions
- Migration errors → Check database connection first
- Import errors → Verify virtual environment activated

---

## 🚀 LET'S GO!

**Start with Day 1, Task 1 (PostgreSQL) right now.**  
**Each fix builds on the previous one.**  
**Test thoroughly before moving to next.**  

You've got this! The platform is well-built, just needs infrastructure configuration. 💪

**Estimated Launch:** 2 weeks from today (July 5, 2026)
