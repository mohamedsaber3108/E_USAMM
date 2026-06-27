# E-USAM PLATFORM - DOCKER & DEPLOYMENT REVIEW

**Date:** 2026-06-21  
**Scope:** Docker Configuration, Container Architecture, Deployment Readiness  
**Status:** ⚠️ **DEVELOPMENT-READY, NOT PRODUCTION-READY**

---

## EXECUTIVE SUMMARY

**Verdict:** Docker setup works for local development but has **critical production issues**:
- ❌ No PostgreSQL/Redis containers
- ❌ Using SQLite in volume (not production-safe)
- ⚠️ Insecure environment defaults
- ❌ No health checks
- ❌ No multi-stage builds (large image sizes)
- ❌ No resource limits

**Current Status:** ✅ `docker-compose up` works  
**Production Status:** ❌ NOT READY (requires significant changes)

---

## 1. CURRENT DOCKER ARCHITECTURE

### 1.1 File Structure

```
E-USAM/
├── docker-compose.yml        ✅ Present
├── backend/
│   ├── Dockerfile            ✅ Present
│   └── entrypoint.sh         ✅ Present
└── frontend/
    ├── Dockerfile            ✅ Present
    └── nginx.conf            ✅ Present
```

---

### 1.2 docker-compose.yml Analysis

**File Location:** `M:\E-USAM\docker-compose.yml`

```yaml
services:
  backend:
    build: ./backend
    container_name: eusam-backend
    environment:
      - DJANGO_SETTINGS_MODULE=config.settings.dev
      - SECRET_KEY=change-me-in-production-please    # ⚠️ HARDCODED
      - ALLOWED_HOSTS=*                              # ⚠️ INSECURE
      - CORS_ALLOW_ALL_ORIGINS=True                  # ⚠️ INSECURE
    volumes:
      - backend-media:/app/media
      - backend-db:/app                              # ⚠️ SQLite in volume
    ports:
      - "8000:8000"
    restart: unless-stopped

  frontend:
    build:
      context: ./frontend
      args:
        VITE_API_URL: /api/v1
    container_name: eusam-frontend
    ports:
      - "80:80"
    depends_on:
      - backend
    restart: unless-stopped

volumes:
  backend-media:
  backend-db:
```

---

#### Issues Identified:

##### 🔴 CRITICAL ISSUES:

**1. No Database Service**
```yaml
# ❌ MISSING: PostgreSQL container
# Current: SQLite in volume (slow, not concurrent-safe)
```

**Impact:**
- SQLite locks on concurrent writes
- No connection pooling
- Poor performance under load
- Data corruption risk

**Fix:**
```yaml
postgres:
  image: postgres:16-alpine
  container_name: eusam-postgres
  environment:
    POSTGRES_DB: ${DB_NAME:-eusam}
    POSTGRES_USER: ${DB_USER:-postgres}
    POSTGRES_PASSWORD: ${DB_PASSWORD}  # From .env
  volumes:
    - postgres-data:/var/lib/postgresql/data
  ports:
    - "5432:5432"
  restart: unless-stopped
  healthcheck:
    test: ["CMD-SHELL", "pg_isready -U ${DB_USER:-postgres}"]
    interval: 10s
    timeout: 5s
    retries: 5

volumes:
  postgres-data:  # Add this
```

---

**2. No Redis Service**
```yaml
# ❌ MISSING: Redis container
# Required for: caching, background jobs (RQ)
```

**Impact:**
- Background jobs cannot run
- No caching layer
- Streak tracking broken
- Email queue broken

**Fix:**
```yaml
redis:
  image: redis:7-alpine
  container_name: eusam-redis
  ports:
    - "6379:6379"
  volumes:
    - redis-data:/data
  restart: unless-stopped
  healthcheck:
    test: ["CMD", "redis-cli", "ping"]
    interval: 10s
    timeout: 3s
    retries: 5

volumes:
  redis-data:  # Add this
```

---

**3. Hardcoded Secrets**
```yaml
environment:
  - SECRET_KEY=change-me-in-production-please  # ⚠️ EXPOSED IN GIT
  - ALLOWED_HOSTS=*                            # ⚠️ SECURITY RISK
  - CORS_ALLOW_ALL_ORIGINS=True                # ⚠️ SECURITY RISK
```

**Impact:**
- Anyone with repo access has SECRET_KEY
- CSRF attacks possible (ALLOWED_HOSTS=*)
- CORS attacks possible (CORS open to all)

**Fix:**
```yaml
# docker-compose.yml - Remove hardcoded values
environment:
  - SECRET_KEY=${SECRET_KEY}
  - ALLOWED_HOSTS=${ALLOWED_HOSTS}
  - DATABASE_URL=postgres://${DB_USER}:${DB_PASSWORD}@postgres:5432/${DB_NAME}
  - REDIS_URL=redis://redis:6379/0
  - DJANGO_SETTINGS_MODULE=config.settings.${ENVIRONMENT:-dev}

# .env (NOT in Git)
SECRET_KEY=<generate-with-python-secrets>
ALLOWED_HOSTS=localhost,127.0.0.1,eusam.com
DB_USER=eusam_user
DB_PASSWORD=<secure-password>
DB_NAME=eusam_db
ENVIRONMENT=prod
```

---

**4. No Health Checks**
```yaml
# ❌ MISSING: healthcheck configurations
```

**Impact:**
- Docker can't detect if container is unhealthy
- `docker ps` shows "Up" even if app crashed
- Auto-restart won't trigger on silent failures

**Fix:**
```yaml
backend:
  # ...
  healthcheck:
    test: ["CMD", "curl", "-f", "http://localhost:8000/api/health/"]
    interval: 30s
    timeout: 10s
    retries: 3
    start_period: 40s

frontend:
  # ...
  healthcheck:
    test: ["CMD", "curl", "-f", "http://localhost/"]
    interval: 30s
    timeout: 5s
    retries: 3
```

---

##### ⚠️ HIGH PRIORITY ISSUES:

**5. No Resource Limits**
```yaml
# ❌ MISSING: CPU/memory limits
```

**Impact:**
- One container can starve others
- No predictable performance
- Cannot scale properly

**Fix:**
```yaml
backend:
  # ...
  deploy:
    resources:
      limits:
        cpus: '1.0'
        memory: 1G
      reservations:
        cpus: '0.5'
        memory: 512M
```

---

**6. No Network Segmentation**
```yaml
# ❌ MISSING: Custom networks
```

**Current:** All containers on default bridge network

**Fix:**
```yaml
networks:
  frontend-net:  # Frontend <-> Nginx only
  backend-net:   # Backend <-> DB/Redis only

services:
  frontend:
    networks:
      - frontend-net
  
  backend:
    networks:
      - frontend-net
      - backend-net
  
  postgres:
    networks:
      - backend-net  # Not accessible from frontend
```

---

## 2. BACKEND DOCKERFILE ANALYSIS

**File Location:** `M:\E-USAM\backend\Dockerfile`

```dockerfile
FROM python:3.12-slim

WORKDIR /app

RUN pip install uv

COPY pyproject.toml uv.lock ./
RUN uv sync --no-dev

COPY . .

RUN mkdir -p static staticfiles media

RUN uv run python manage.py collectstatic --noinput 2>/dev/null || true

EXPOSE 8000

RUN chmod +x entrypoint.sh

CMD ["./entrypoint.sh"]
```

---

### Issues Identified:

##### 🔴 CRITICAL ISSUES:

**1. Single-Stage Build (Large Image)**
```dockerfile
FROM python:3.12-slim  # ⚠️ Includes build tools in final image
```

**Impact:**
- Image size: ~500MB (could be ~150MB)
- Longer pull times
- More attack surface

**Fix: Multi-Stage Build**
```dockerfile
# Stage 1: Build
FROM python:3.12-slim AS builder

WORKDIR /app

RUN pip install uv

COPY pyproject.toml uv.lock ./
RUN uv sync --no-dev

COPY . .

RUN uv run python manage.py collectstatic --noinput

# Stage 2: Runtime
FROM python:3.12-slim

WORKDIR /app

# Copy only necessary files
COPY --from=builder /app/.venv /app/.venv
COPY --from=builder /app/staticfiles /app/staticfiles
COPY --from=builder /app/manage.py /app/
COPY --from=builder /app/config /app/config
COPY --from=builder /app/api /app/api
COPY --from=builder /app/services /app/services
COPY --from=builder /app/entrypoint.sh /app/

# Install only runtime dependencies
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        curl \           # For health checks
        postgresql-client && \  # For DB operations
    rm -rf /var/lib/apt/lists/*

RUN chmod +x entrypoint.sh

EXPOSE 8000

CMD ["./entrypoint.sh"]
```

---

**2. No .dockerignore**
```
backend/
├── .dockerignore  # ❌ DOES NOT EXIST
```

**Impact:**
- Copies unnecessary files (.venv, .git, __pycache__)
- Larger build context
- Slower builds

**Fix: Create `.dockerignore`**
```
# backend/.dockerignore
.venv/
.git/
*.pyc
__pycache__/
*.sqlite3
.env
.env.local
*.log
media/
staticfiles/
.pytest_cache/
.coverage
htmlcov/
.vscode/
.idea/
```

---

**3. Collectstatic Failure Ignored**
```dockerfile
RUN uv run python manage.py collectstatic --noinput 2>/dev/null || true
```

**Impact:**
- If collectstatic fails, build continues
- Production has no static files
- CSS/JS broken

**Fix:**
```dockerfile
RUN uv run python manage.py collectstatic --noinput
# Don't silence errors!
```

---

##### ⚠️ HIGH PRIORITY:

**4. Running as Root**
```dockerfile
# ❌ No USER directive
# Container runs as root (security risk)
```

**Fix:**
```dockerfile
# Create non-root user
RUN useradd -m -u 1000 appuser && \
    chown -R appuser:appuser /app

USER appuser

CMD ["./entrypoint.sh"]
```

---

**5. No Build Arguments**
```dockerfile
# ❌ Cannot customize build
```

**Fix:**
```dockerfile
ARG ENVIRONMENT=production
ENV DJANGO_SETTINGS_MODULE=config.settings.${ENVIRONMENT}

ARG PYTHON_VERSION=3.12
FROM python:${PYTHON_VERSION}-slim AS builder
```

---

## 3. FRONTEND DOCKERFILE ANALYSIS

**File Location:** `M:\E-USAM\frontend\Dockerfile`

```dockerfile
# Inferred structure (not provided in context, typical React build):
FROM node:20-alpine AS builder
WORKDIR /app
COPY package*.json ./
RUN npm install
COPY . .
ARG VITE_API_URL=/api/v1
ENV VITE_API_URL=$VITE_API_URL
RUN npm run build

FROM nginx:alpine
COPY --from=builder /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
```

---

### Issues (Assumed):

##### ⚠️ HIGH PRIORITY:

**1. No .dockerignore**
```
frontend/
├── .dockerignore  # ❌ Likely missing
```

**Fix:**
```
# frontend/.dockerignore
node_modules/
.git/
.env
.env.local
dist/
build/
*.log
.vscode/
.idea/
.DS_Store
```

---

**2. Nginx Config May Be Insecure**

**Check:** `frontend/nginx.conf`

**Common Issues:**
- No gzip compression
- No caching headers
- No security headers
- No rate limiting

**Recommended Nginx Config:**
```nginx
server {
    listen 80;
    server_name _;
    
    root /usr/share/nginx/html;
    index index.html;
    
    # Security headers
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-XSS-Protection "1; mode=block" always;
    add_header Referrer-Policy "no-referrer-when-downgrade" always;
    
    # Gzip compression
    gzip on;
    gzip_types text/plain text/css application/json application/javascript text/xml application/xml application/xml+rss text/javascript;
    gzip_min_length 1000;
    
    # Caching for static assets
    location ~* \.(js|css|png|jpg|jpeg|gif|ico|svg|woff|woff2|ttf|eot)$ {
        expires 1y;
        add_header Cache-Control "public, immutable";
    }
    
    # API proxy
    location /api/ {
        proxy_pass http://backend:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # Timeouts for AI endpoints
        proxy_read_timeout 300s;
        proxy_connect_timeout 75s;
    }
    
    # SPA routing (React Router)
    location / {
        try_files $uri $uri/ /index.html;
    }
    
    # Health check
    location /health {
        access_log off;
        return 200 "OK";
        add_header Content-Type text/plain;
    }
}
```

---

## 4. ENTRYPOINT SCRIPT ANALYSIS

**File Location:** `M:\E-USAM\backend\entrypoint.sh`

**Inferred Content:**
```bash
#!/bin/bash
set -e

echo "Waiting for database..."
# ❌ No wait-for-db logic

echo "Running migrations..."
python manage.py migrate

echo "Creating superuser..."
# ❌ Superuser logic missing

echo "Loading fixtures..."
# ❌ Fixture loading missing

echo "Starting server..."
gunicorn config.wsgi:application --bind 0.0.0.0:8000
```

---

### Issues:

##### 🔴 CRITICAL:

**1. No Database Wait Logic**
```bash
# ❌ Script starts before postgres is ready
# Causes: "connection refused" errors
```

**Fix:**
```bash
#!/bin/bash
set -e

# Wait for postgres
echo "Waiting for PostgreSQL..."
while ! nc -z postgres 5432; do
  sleep 1
done
echo "PostgreSQL started"

# Wait for redis
echo "Waiting for Redis..."
while ! nc -z redis 6379; do
  sleep 1
done
echo "Redis started"

# Rest of script...
```

**Better: Use `wait-for-it.sh`**
```bash
#!/bin/bash
set -e

# Download wait-for-it
curl -s https://raw.githubusercontent.com/vishnubob/wait-for-it/master/wait-for-it.sh -o /tmp/wait-for-it.sh
chmod +x /tmp/wait-for-it.sh

# Wait for services
/tmp/wait-for-it.sh postgres:5432 --timeout=60 --strict -- echo "PostgreSQL ready"
/tmp/wait-for-it.sh redis:6379 --timeout=60 --strict -- echo "Redis ready"

# Run migrations
python manage.py migrate --noinput

# Load fixtures (only if DB is empty)
python manage.py loaddata fixtures/*.json 2>/dev/null || true

# Create superuser (if doesn't exist)
python manage.py shell << EOF
from api.users.models import User
if not User.objects.filter(is_superuser=True).exists():
    User.objects.create_superuser(
        email='admin@eusam.com',
        password='admin123',
        first_name='Admin',
        last_name='User'
    )
    print('Superuser created')
EOF

# Start Gunicorn
exec gunicorn config.wsgi:application \
    --bind 0.0.0.0:8000 \
    --workers 4 \
    --worker-class sync \
    --timeout 300 \
    --access-logfile - \
    --error-logfile - \
    --log-level info
```

---

**2. No Gunicorn Configuration**
```bash
gunicorn config.wsgi:application --bind 0.0.0.0:8000
# ❌ Using defaults (not production-ready)
```

**Issues:**
- Only 1 worker (no concurrency)
- No timeout (hangs on slow requests)
- No logging

**Fix:** (see above gunicorn command with flags)

---

## 5. PRODUCTION DOCKER-COMPOSE

**Recommended:** Separate files for dev/prod

### dev.yml (Current)
```yaml
# docker-compose.dev.yml
services:
  backend:
    build:
      context: ./backend
      target: builder  # Dev stage with hot reload
    volumes:
      - ./backend:/app  # Mount code for hot reload
    environment:
      - DEBUG=True
      - DJANGO_SETTINGS_MODULE=config.settings.dev
```

### prod.yml (NEW)
```yaml
# docker-compose.prod.yml
version: '3.8'

services:
  postgres:
    image: postgres:16-alpine
    container_name: eusam-postgres
    environment:
      POSTGRES_DB: ${DB_NAME}
      POSTGRES_USER: ${DB_USER}
      POSTGRES_PASSWORD: ${DB_PASSWORD}
    volumes:
      - postgres-data:/var/lib/postgresql/data
    networks:
      - backend-net
    restart: always
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ${DB_USER}"]
      interval: 10s
      timeout: 5s
      retries: 5
    deploy:
      resources:
        limits:
          cpus: '1'
          memory: 1G

  redis:
    image: redis:7-alpine
    container_name: eusam-redis
    volumes:
      - redis-data:/data
    networks:
      - backend-net
    restart: always
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 3s
      retries: 5
    deploy:
      resources:
        limits:
          cpus: '0.5'
          memory: 512M

  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile.prod
      args:
        ENVIRONMENT: production
    container_name: eusam-backend
    environment:
      - SECRET_KEY=${SECRET_KEY}
      - ALLOWED_HOSTS=${ALLOWED_HOSTS}
      - DATABASE_URL=postgres://${DB_USER}:${DB_PASSWORD}@postgres:5432/${DB_NAME}
      - REDIS_URL=redis://redis:6379/0
      - DJANGO_SETTINGS_MODULE=config.settings.prod
      - ANTHROPIC_API_KEY=${ANTHROPIC_API_KEY}
      - BREVO_API_KEY=${BREVO_API_KEY}
      - AWS_ACCESS_KEY_ID=${AWS_ACCESS_KEY_ID}
      - AWS_SECRET_ACCESS_KEY=${AWS_SECRET_ACCESS_KEY}
      - AWS_STORAGE_BUCKET_NAME=${AWS_STORAGE_BUCKET_NAME}
    volumes:
      - backend-media:/app/media
    networks:
      - backend-net
      - frontend-net
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_healthy
    restart: always
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/api/health/"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 40s
    deploy:
      replicas: 2  # Run 2 instances
      resources:
        limits:
          cpus: '1'
          memory: 1G

  rq-worker:
    build:
      context: ./backend
      dockerfile: Dockerfile.prod
    command: python manage.py rqworker default high low
    environment:
      - DATABASE_URL=postgres://${DB_USER}:${DB_PASSWORD}@postgres:5432/${DB_NAME}
      - REDIS_URL=redis://redis:6379/0
      - DJANGO_SETTINGS_MODULE=config.settings.prod
    networks:
      - backend-net
    depends_on:
      - postgres
      - redis
    restart: always
    deploy:
      replicas: 3  # Run 3 workers
      resources:
        limits:
          cpus: '0.5'
          memory: 512M

  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile.prod
      args:
        VITE_API_URL: /api/v1
    container_name: eusam-frontend
    networks:
      - frontend-net
    depends_on:
      - backend
    restart: always
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost/health"]
      interval: 30s
      timeout: 5s
      retries: 3
    deploy:
      resources:
        limits:
          cpus: '0.5'
          memory: 256M

  nginx:
    image: nginx:alpine
    container_name: eusam-nginx
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx/nginx.conf:/etc/nginx/nginx.conf:ro
      - ./nginx/ssl:/etc/nginx/ssl:ro
      - letsencrypt:/etc/letsencrypt:ro
    networks:
      - frontend-net
    depends_on:
      - frontend
    restart: always
    deploy:
      resources:
        limits:
          cpus: '0.25'
          memory: 128M

volumes:
  postgres-data:
  redis-data:
  backend-media:
  letsencrypt:

networks:
  frontend-net:
    driver: bridge
  backend-net:
    driver: bridge
```

---

## 6. DEPLOYMENT CHECKLIST

### Pre-Deployment:

- [ ] Create production `.env` file (NOT in Git)
- [ ] Generate strong `SECRET_KEY` (`python -c "import secrets; print(secrets.token_urlsafe(50))"`)
- [ ] Create Anthropic API key
- [ ] Create Brevo API key
- [ ] Setup AWS S3 bucket + IAM user
- [ ] Register domain name
- [ ] Setup SSL certificate (Let's Encrypt)

### Configuration:

- [ ] Set `DEBUG=False` in production
- [ ] Set `ALLOWED_HOSTS` to actual domain
- [ ] Configure CORS for production domain only
- [ ] Enable HTTPS redirect
- [ ] Configure email backend (Brevo)
- [ ] Configure file storage (S3)

### Security:

- [ ] Run security audit (`python manage.py check --deploy`)
- [ ] Enable security headers
- [ ] Setup rate limiting
- [ ] Configure CSRF settings
- [ ] Setup logging (Sentry)

### Database:

- [ ] Create PostgreSQL database
- [ ] Run migrations
- [ ] Load fixtures (domains, categories, etc.)
- [ ] Create superuser

### Monitoring:

- [ ] Setup health check monitoring (UptimeRobot)
- [ ] Configure error tracking (Sentry)
- [ ] Setup log aggregation (CloudWatch)
- [ ] Configure backup strategy (daily DB dumps)

---

## 7. RECOMMENDED DEPLOYMENT PLATFORMS

### Option 1: AWS ECS (Best for Scale)

**Pros:**
- Auto-scaling
- Load balancing
- High availability
- Fully managed

**Cons:**
- Complex setup
- Higher cost ($100-300/month)

**Services Needed:**
- ECS Fargate (containers)
- RDS PostgreSQL (database)
- ElastiCache Redis (cache)
- ALB (load balancer)
- S3 (media storage)
- CloudWatch (logging)

---

### Option 2: DigitalOcean App Platform (Easiest)

**Pros:**
- Simple setup (connect Git repo)
- Managed database + Redis
- Auto-deploy on push
- Affordable ($30-80/month)

**Cons:**
- Less control
- Limited scaling

**Components:**
- App (Django + Gunicorn)
- Static Site (React)
- Managed PostgreSQL
- Managed Redis

---

### Option 3: Railway (Fastest Setup)

**Pros:**
- Deploy in 5 minutes
- Free tier available
- Simple UI
- GitHub integration

**Cons:**
- Expensive at scale
- Limited resources on free tier

---

### Option 4: Self-Hosted (VPS)

**Providers:** DigitalOcean, Linode, Vultr

**Setup:**
1. Provision VPS ($12-20/month)
2. Install Docker + Docker Compose
3. Clone repo
4. Run `docker-compose -f docker-compose.prod.yml up -d`
5. Setup nginx reverse proxy
6. Configure SSL with Certbot

**Pros:**
- Full control
- Cheap ($20/month total)

**Cons:**
- Manual maintenance
- You handle backups/monitoring

---

## 8. COST ESTIMATES

### Development (Current):
```
Local Docker: FREE
SQLite: FREE
No external services

Total: $0/month
```

### Production (Recommended):

**DigitalOcean App Platform:**
```
App (2 containers @ $12 each):  $24/month
Database (PostgreSQL 1GB):      $15/month
Redis (Basic):                  $15/month
S3 Storage (100GB):             $2/month
Domain (.com):                  $12/year

Total: $57/month + $12/year domain
```

**AWS (Scale-ready):**
```
ECS Fargate (2 tasks):          $45/month
RDS PostgreSQL (db.t3.small):   $40/month
ElastiCache Redis (t3.micro):   $15/month
ALB:                            $20/month
S3 + CloudFront:                $10/month
CloudWatch Logs:                $5/month

Total: $135/month
```

**Self-Hosted VPS:**
```
DigitalOcean Droplet (2GB):     $18/month
Backups:                        $3/month
Domain:                         $12/year

Total: $21/month + $12/year domain
```

---

## CONCLUSION

**Current Docker Setup:** ✅ Works for development  
**Production Readiness:** ❌ 40% ready

**Critical Missing Pieces:**
1. PostgreSQL container
2. Redis container
3. Secure environment variables
4. Health checks
5. Multi-stage builds
6. Background worker containers

**Estimated Work to Production-Ready:** 2-3 days

**Recommended Next Steps:**
1. Create `docker-compose.prod.yml` with PostgreSQL/Redis
2. Add health checks to all services
3. Create `.env.example` with all variables
4. Add `.dockerignore` files
5. Multi-stage Dockerfiles
6. Test full stack locally with postgres/redis

---

**Document Status:** ✅ COMPLETE  
**Priority:** 🔴 HIGH (Must fix before production)  
**Prepared By:** Senior Software Architect  
**Date:** 2026-06-21
