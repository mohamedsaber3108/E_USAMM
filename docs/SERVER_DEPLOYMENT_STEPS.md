# Production Deployment Steps - Clean Migrations

## Overview
These steps will cleanly reset and redeploy the E-USAM platform with properly structured migrations that break the circular dependency between `courses` and `careers` apps.

## Pre-Deployment Checklist
- [ ] All migrations tested locally (✅ DONE - all migrations applied successfully)
- [ ] Migration dependency order verified
- [ ] Docker Compose configuration ready
- [ ] `.env.production` file configured with AWS credentials

## Deployment Steps

### Step 1: SSH to Server
```bash
ssh ubuntu@ip-172-31-34-239.us-east-2.compute.internal
cd ~/.openclaw/workspace-architect/E-USAM
```

### Step 2: Stop Containers and Clean Database
```bash
# Stop all containers
docker compose --env-file .env.production down

# Remove PostgreSQL volume to start fresh
docker volume rm e-usam_postgres_data

# Verify volume removed
docker volume ls | grep e-usam
```

### Step 3: Backup and Clean Old Migrations
```bash
# Backup existing migrations
mkdir -p migration_backups/$(date +%Y%m%d_%H%M%S)
for app in ai_coach ai_workspace analytics careers core courses gamification marketing notifications onboarding simulations translation users; do
  cp -r backend/api/$app/migrations migration_backups/$(date +%Y%m%d_%H%M%S)/$app/ 2>/dev/null || true
done

# Clean all migrations except __init__.py
for app in ai_coach ai_workspace analytics careers core courses gamification marketing notifications onboarding simulations translation users; do
  find backend/api/$app/migrations -name "*.py" ! -name "__init__.py" -delete 2>/dev/null || true
done

# Verify cleanup
find backend/api/*/migrations -name "*.py" ! -name "__init__.py" | wc -l
# Should output: 0
```

### Step 4: Transfer New Migrations from Local Machine

**On your local machine** (Windows):
```powershell
# From m:\E-USAM directory
cd backend\api
tar -czf ..\..\migrations.tar.gz */migrations/*.py
cd ..\..

# Transfer to server
scp migrations.tar.gz ubuntu@ip-172-31-34-239.us-east-2.compute.internal:~/.openclaw/workspace-architect/E-USAM/
```

**Back on the server:**
```bash
cd ~/.openclaw/workspace-architect/E-USAM

# Extract migrations
tar -xzf migrations.tar.gz -C backend/api/

# Verify extraction
find backend/api/*/migrations -name "*.py" ! -name "__init__.py" | wc -l
# Should show all migration files

# Check key migrations exist
ls -la backend/api/courses/migrations/0001_initial.py
ls -la backend/api/courses/migrations/0002_add_career_goals.py
ls -la backend/api/careers/migrations/0001_initial.py
ls -la backend/api/careers/migrations/0002_initial.py
```

### Step 5: Build and Start Containers
```bash
# Build backend with new migrations
docker compose --env-file .env.production build backend

# Start all services
docker compose --env-file .env.production up -d

# Check status
docker compose --env-file .env.production ps
```

### Step 6: Monitor Migration Progress
```bash
# Watch backend logs in real-time
docker compose --env-file .env.production logs backend -f

# In another terminal, check if migrations succeeded
docker compose --env-file .env.production logs backend | grep "Applying"

# Should see successful migration applications:
#   Applying courses.0001_initial... OK
#   Applying careers.0001_initial... OK
#   Applying courses.0002_add_career_goals... OK
#   Applying careers.0002_initial... OK
#   ... etc
```

### Step 7: Verify Deployment
```bash
# Check all containers are running
docker compose --env-file .env.production ps

# Test backend API
curl http://localhost:8000/api/health/ || curl http://localhost:8000/

# Test frontend
curl http://localhost:4000/

# Check database tables
docker compose --env-file .env.production exec backend python manage.py showmigrations

# Verify superuser was created
docker compose --env-file .env.production logs backend | grep "Superuser"
```

### Step 8: Access the Platform
- **Frontend:** http://localhost:4000 (or your domain)
- **Backend API:** http://localhost:8000/api/
- **Admin Panel:** http://localhost:8000/admin/
  - Email: admin@usam.com
  - Password: admin123

## Migration Order (Should See This in Logs)

```
✅ Phase 1: Core Dependencies
  - users.0001_initial
  - core.0001_initial, core.0002_initial

✅ Phase 2: Base Tables (No Cross-References)
  - careers.0001_initial (creates CareerGoal, Roadmap, etc.)
  - courses.0001_initial (creates Course, WITHOUT career_goals field)

✅ Phase 3: Cross-References
  - courses.0002_add_career_goals (adds M2M to CareerGoal)
  - careers.0002_initial (adds FK to Course)

✅ Phase 4: Remaining Apps
  - gamification, ai_coach, ai_workspace, etc.
```

## Troubleshooting

### Issue: Migration dependency errors
**Solution:** Verify migration files match the order above. Check:
```bash
grep -A3 "dependencies = \[" backend/api/courses/migrations/0001_initial.py
grep -A3 "dependencies = \[" backend/api/courses/migrations/0002_add_career_goals.py
grep -A3 "dependencies = \[" backend/api/careers/migrations/0001_initial.py
grep -A3 "dependencies = \[" backend/api/careers/migrations/0002_initial.py
```

### Issue: "relation already exists" errors
**Solution:** Database wasn't fully cleaned. Re-run Step 2.

### Issue: Port conflicts
**Solution:** Ensure ports 4000, 8000, 5432, 6379 are not in use:
```bash
netstat -tuln | grep -E "4000|8000|5432|6379"
```

### Issue: DeepSeek AI not working
**Solution:** Verify AWS credentials in `.env.production`:
```bash
docker compose --env-file .env.production exec backend env | grep AWS
```

## Rollback Plan

If deployment fails:
```bash
# Stop containers
docker compose --env-file .env.production down

# Restore previous migrations
BACKUP_DIR=$(ls -t migration_backups/ | head -1)
for app in ai_coach ai_workspace analytics careers core courses gamification marketing notifications onboarding simulations translation users; do
  rm -rf backend/api/$app/migrations/*
  cp -r migration_backups/$BACKUP_DIR/$app/* backend/api/$app/migrations/ 2>/dev/null || true
done

# Restart with old migrations
docker compose --env-file .env.production up -d --build
```

## Post-Deployment

- [ ] Test simulation system: http://localhost:4000/simulations
- [ ] Test admin panel: http://localhost:8000/admin
- [ ] Verify DeepSeek AI responses
- [ ] Check course browsing
- [ ] Test user registration/login
- [ ] Monitor logs for errors:
  ```bash
  docker compose --env-file .env.production logs -f
  ```

## Success Criteria
- ✅ All containers running (`docker compose ps` shows "Up")
- ✅ No migration errors in logs
- ✅ Admin panel accessible
- ✅ Frontend loads on port 4000
- ✅ API responds on port 8000
- ✅ Simulations work with DeepSeek AI
- ✅ Database has all expected tables

---

**Migration Architecture:**
- Total apps: 13 (users, core, courses, careers, + 9 others)
- Circular dependency: RESOLVED ✅
- Migration strategy: Two-phase (base tables → relationships)
- Database: PostgreSQL 15 (Docker)
- AI Model: DeepSeek v3 via AWS Bedrock
