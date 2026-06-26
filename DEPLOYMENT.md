# E-USAM Deployment Guide

This guide provides comprehensive instructions for deploying the E-USAM (E-University for Skills and Money) learning management system to production.

## Table of Contents

1. [Prerequisites](#1-prerequisites)
2. [Environment Variables](#2-environment-variables)
3. [Step-by-Step Deployment Guide](#3-step-by-step-deployment-guide)
4. [Database Backup and Restore](#4-database-backup-and-restore)
5. [Troubleshooting Common Issues](#5-troubleshooting-common-issues)
6. [Monitoring Setup](#6-monitoring-setup)
7. [Scaling Recommendations](#7-scaling-recommendations)

---

## 1. Prerequisites

### 1.1 Server Requirements

| Component | Minimum | Recommended |
|-----------|---------|-------------|
| CPU | 2 cores | 4+ cores |
| RAM | 4 GB | 8+ GB |
| Storage | 20 GB SSD | 50+ GB SSD |
| OS | Ubuntu 22.04 LTS | Ubuntu 24.04 LTS |

### 1.2 Required Software

- **Docker**: v24.0+
- **Docker Compose**: v2.20+
- **Git**: v2.40+

### 1.3 Domain and SSL

1. **Domain Name**: Purchase a domain (e.g., `eusam.com`)
2. **DNS Configuration**: Point A records to your server IP
   ```
   eusam.com        A     YOUR_SERVER_IP
   www.eusam.com    A     YOUR_SERVER_IP
   api.eusam.com    A     YOUR_SERVER_IP
   ```

3. **SSL Certificate**: Options for SSL:
   - **Let's Encrypt** (Recommended - Free)
   - **Cloudflare** (Free tier available)
   - **AWS Certificate Manager** (If using AWS)

### 1.4 External Services

| Service | Purpose | Provider Options |
|---------|---------|------------------|
| Database | PostgreSQL | AWS RDS, DigitalOcean, Self-hosted |
| Cache | Redis | AWS ElastiCache, Redis Labs, Self-hosted |
| Email | Transactional Email | Brevo (Sendinblue), SendGrid, AWS SES |
| Storage | Media Files | AWS S3, DigitalOcean Spaces, MinIO |
| AI | OpenAI API | OpenAI, Azure OpenAI |

---

## 2. Environment Variables

### 2.1 Backend Environment Variables

Create a `.env` file in the `backend/` directory:

```bash
# ===========================================
# DJANGO CORE SETTINGS
# ===========================================
DJANGO_SETTINGS_MODULE=config.settings.production
SECRET_KEY=your-super-secret-key-change-this-in-production
DEBUG=False
ALLOWED_HOSTS=eusam.com,www.eusam.com,api.eusam.com

# ===========================================
# DATABASE SETTINGS (PostgreSQL)
# ===========================================
DB_NAME=eusam
DB_USER=eusam_user
DB_PASSWORD=your-secure-db-password
DB_HOST=your-db-host
DB_PORT=5432

# ===========================================
# REDIS CACHE SETTINGS
# ===========================================
REDIS_URL=redis://your-redis-host:6379/1

# ===========================================
# EMAIL SETTINGS (Brevo/Sendinblue)
# ===========================================
BREVO_API_KEY=your-brevo-api-key
DEFAULT_FROM_EMAIL=noreply@eusam.com

# ===========================================
# AWS S3 STORAGE (Optional)
# ===========================================
AWS_STORAGE_BUCKET_NAME=your-bucket-name
AWS_S3_REGION_NAME=us-east-1
AWS_ACCESS_KEY_ID=your-access-key
AWS_SECRET_ACCESS_KEY=your-secret-key

# ===========================================
# AI SERVICE SETTINGS
# ===========================================
OPENAI_API_KEY=your-openai-api-key
OPENAI_MODEL=gpt-4o-mini

# ===========================================
# CORS SETTINGS
# ===========================================
CORS_ALLOWED_ORIGINS=https://eusam.com,https://www.eusam.com

# ===========================================
# SECURITY SETTINGS
# ===========================================
SECURE_SSL_REDIRECT=True
SESSION_COOKIE_SECURE=True
CSRF_COOKIE_SECURE=True

# ===========================================
# MONITORING (Optional)
# ===========================================
SENTRY_DSN=your-sentry-dsn
```

### 2.2 Frontend Environment Variables

Set during build time in `docker-compose.prod.yml`:

```yaml
args:
  VITE_API_URL: https://api.eusam.com/api/v1
  VITE_APP_NAME: E-USAM
```

### 2.3 Generating Secure Values

```bash
# Generate SECRET_KEY
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"

# Or use openssl
openssl rand -base64 50
```

---

## 3. Step-by-Step Deployment Guide

### 3.1 Initial Server Setup

```bash
# Update system packages
sudo apt update && sudo apt upgrade -y

# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# Install Docker Compose
sudo apt install docker-compose-plugin -y

# Add user to docker group
sudo usermod -aG docker $USER

# Verify installation
docker --version
docker compose version
```

### 3.2 Clone and Configure Application

```bash
# Clone repository
git clone https://github.com/your-org/e-usam.git
cd e-usam

# Create production environment file
cp .env.example .env
nano .env  # Edit with your values

# Create production docker-compose
cp docker-compose.yml docker-compose.prod.yml
```

### 3.3 Production Docker Compose Configuration

Create `docker-compose.prod.yml`:

```yaml
version: "3.8"

services:
  db:
    image: postgres:15-alpine
    container_name: eusam-db
    environment:
      POSTGRES_DB: ${DB_NAME}
      POSTGRES_USER: ${DB_USER}
      POSTGRES_PASSWORD: ${DB_PASSWORD}
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./backups:/backups
    restart: unless-stopped
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ${DB_USER} -d ${DB_NAME}"]
      interval: 10s
      timeout: 5s
      retries: 5

  redis:
    image: redis:7-alpine
    container_name: eusam-redis
    volumes:
      - redis_data:/data
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 5s
      retries: 5

  backend:
    build:
      context: ./backend
      args:
        DJANGO_SETTINGS_MODULE: config.settings.production
    container_name: eusam-backend
    env_file:
      - .env
    environment:
      - DJANGO_SETTINGS_MODULE=config.settings.production
      - DB_HOST=db
      - REDIS_URL=redis://redis:6379/1
    volumes:
      - backend_media:/app/media
      - backend_static:/app/staticfiles
    depends_on:
      db:
        condition: service_healthy
      redis:
        condition: service_healthy
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/api/v1/health/"]
      interval: 30s
      timeout: 10s
      retries: 3
    command: >
      sh -c "uv run python manage.py migrate --noinput &&
             uv run python manage.py collectstatic --noinput &&
             uv run gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 4 --timeout 120"

  frontend:
    build:
      context: ./frontend
      args:
        VITE_API_URL: https://api.eusam.com/api/v1
    container_name: eusam-frontend
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx/ssl:/etc/nginx/ssl:ro
      - ./nginx/conf.d:/etc/nginx/conf.d:ro
    depends_on:
      - backend
    restart: unless-stopped

volumes:
  postgres_data:
  redis_data:
  backend_media:
  backend_static:
```

### 3.4 Nginx Configuration

Create `nginx/conf.d/default.conf`:

```nginx
# Rate limiting
limit_req_zone $binary_remote_addr zone=api:10m rate=10r/s;
limit_req_zone $binary_remote_addr zone=login:10m rate=5r/m;

# Upstream servers
upstream backend {
    server backend:8000;
}

# HTTP redirect to HTTPS
server {
    listen 80;
    server_name eusam.com www.eusam.com api.eusam.com;
    return 301 https://$server_name$request_uri;
}

# HTTPS - Main Application
server {
    listen 443 ssl http2;
    server_name eusam.com www.eusam.com;

    ssl_certificate /etc/nginx/ssl/fullchain.pem;
    ssl_certificate_key /etc/nginx/ssl/privkey.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers ECDHE-ECDSA-AES128-GCM-SHA256:ECDHE-RSA-AES128-GCM-SHA256;
    ssl_prefer_server_ciphers off;

    # Security headers
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-XSS-Protection "1; mode=block" always;
    add_header Referrer-Policy "strict-origin-when-cross-origin" always;

    # Frontend static files
    root /usr/share/nginx/html;
    index index.html;

    location / {
        try_files $uri $uri/ /index.html;
    }

    # Cache static assets
    location ~* \.(js|css|png|jpg|jpeg|gif|ico|svg|woff|woff2)$ {
        expires 1y;
        add_header Cache-Control "public, immutable";
    }
}

# HTTPS - API
server {
    listen 443 ssl http2;
    server_name api.eusam.com;

    ssl_certificate /etc/nginx/ssl/fullchain.pem;
    ssl_certificate_key /etc/nginx/ssl/privkey.pem;
    ssl_protocols TLSv1.2 TLSv1.3;

    # Security headers
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;

    # API proxy
    location /api/ {
        limit_req zone=api burst=20 nodelay;
        
        proxy_pass http://backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 120s;
    }

    # Admin endpoint
    location /admin/ {
        limit_req zone=login burst=5 nodelay;
        proxy_pass http://backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # Media files
    location /media/ {
        proxy_pass http://backend;
        expires 30d;
        add_header Cache-Control "public";
    }
}
```

### 3.5 SSL Certificate Setup (Let's Encrypt)

```bash
# Install Certbot
sudo apt install certbot -y

# Obtain SSL certificate
sudo certbot certonly --standalone -d eusam.com -d www.eusam.com -d api.eusam.com

# Copy certificates to nginx directory
sudo mkdir -p nginx/ssl
sudo cp /etc/letsencrypt/live/eusam.com/fullchain.pem nginx/ssl/
sudo cp /etc/letsencrypt/live/eusam.com/privkey.pem nginx/ssl/

# Set up auto-renewal
sudo crontab -e
# Add this line:
0 12 * * * certbot renew --quiet && cp /etc/letsencrypt/live/eusam.com/*.pem /path/to/e-usam/nginx/ssl/
```

### 3.6 Deploy Application

```bash
# Build and start containers
docker compose -f docker-compose.prod.yml up -d --build

# Check container status
docker compose -f docker-compose.prod.yml ps

# View logs
docker compose -f docker-compose.prod.yml logs -f backend

# Create superuser (first deployment only)
docker compose -f docker-compose.prod.yml exec backend uv run python manage.py shell -c "
from api.users.models import User
if not User.objects.filter(is_superuser=True).exists():
    User.objects.create_superuser(
        email='admin@eusam.com',
        password='CHANGE_THIS_PASSWORD',
        first_name='Admin',
        last_name='E-USAM'
    )
    print('Superuser created')
"

# Load initial data (optional)
docker compose -f docker-compose.prod.yml exec backend uv run python manage.py load_sample_courses
```

### 3.7 Verify Deployment

```bash
# Check health endpoint
curl https://api.eusam.com/api/v1/health/

# Check frontend
curl https://eusam.com

# Check admin
curl https://api.eusam.com/admin/
```

---

## 4. Database Backup and Restore

### 4.1 Manual Backup

```bash
# Create backup directory
mkdir -p backups

# Full database backup
docker compose -f docker-compose.prod.yml exec db pg_dump -U ${DB_USER} -d ${DB_NAME} -F c -f /backups/backup_$(date +%Y%m%d_%H%M%S).dump

# SQL backup (human-readable)
docker compose -f docker-compose.prod.yml exec db pg_dump -U ${DB_USER} -d ${DB_NAME} > backups/backup_$(date +%Y%m%d_%H%M%S).sql
```

### 4.2 Automated Backup Script

Create `scripts/backup.sh`:

```bash
#!/bin/bash
set -e

# Configuration
BACKUP_DIR="/path/to/e-usam/backups"
DB_NAME="eusam"
DB_USER="eusam_user"
RETENTION_DAYS=30

# Create backup
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="${BACKUP_DIR}/backup_${TIMESTAMP}.dump"

docker compose -f docker-compose.prod.yml exec -T db pg_dump -U ${DB_USER} -d ${DB_NAME} -F c -f /backups/backup_${TIMESTAMP}.dump

# Compress backup
gzip ${BACKUP_FILE}

# Upload to S3 (optional)
aws s3 cp ${BACKUP_FILE}.gz s3://your-backup-bucket/eusam/

# Clean old backups
find ${BACKUP_DIR} -name "backup_*.dump.gz" -mtime +${RETENTION_DAYS} -delete

echo "Backup completed: ${BACKUP_FILE}.gz"
```

### 4.3 Restore Database

```bash
# Stop application
docker compose -f docker-compose.prod.yml stop backend

# Restore from backup file
docker compose -f docker-compose.prod.yml exec -T db pg_restore -U ${DB_USER} -d ${DB_NAME} -c --if-exists < backups/backup_20240101_120000.dump

# Or restore from SQL file
docker compose -f docker-compose.prod.yml exec -T db psql -U ${DB_USER} -d ${DB_NAME} < backups/backup_20240101_120000.sql

# Start application
docker compose -f docker-compose.prod.yml start backend
```

### 4.4 Scheduled Backups (Cron)

```bash
# Edit crontab
crontab -e

# Add daily backup at 2 AM
0 2 * * * /path/to/e-usam/scripts/backup.sh >> /var/log/eusam-backup.log 2>&1
```

---

## 5. Troubleshooting Common Issues

### 5.1 Container Won't Start

**Symptoms**: Container exits immediately or keeps restarting

**Diagnosis**:
```bash
# Check container logs
docker compose -f docker-compose.prod.yml logs backend

# Check container status
docker compose -f docker-compose.prod.yml ps

# Inspect container
docker inspect eusam-backend
```

**Common Solutions**:
```bash
# Database connection issues
docker compose -f docker-compose.prod.yml exec backend uv run python manage.py check --database default

# Missing migrations
docker compose -f docker-compose.prod.yml exec backend uv run python manage.py migrate --plan

# Environment variables not loaded
docker compose -f docker-compose.prod.yml exec backend env | grep DJANGO
```

### 5.2 Database Connection Errors

**Error**: `FATAL: password authentication failed`

**Solution**:
```bash
# Verify database credentials
docker compose -f docker-compose.prod.yml exec db psql -U ${DB_USER} -d ${DB_NAME} -c "SELECT 1;"

# Reset password
docker compose -f docker-compose.prod.yml exec db psql -U postgres -c "ALTER USER ${DB_USER} WITH PASSWORD 'new_password';"
```

**Error**: `could not connect to server: Connection refused`

**Solution**:
```bash
# Check if database is running
docker compose -f docker-compose.prod.yml ps db

# Check network connectivity
docker compose -f docker-compose.prod.yml exec backend ping db

# Verify DB_HOST in environment
docker compose -f docker-compose.prod.yml exec backend env | grep DB_HOST
```

### 5.3 SSL/HTTPS Issues

**Error**: `NET::ERR_CERT_AUTHORITY_INVALID`

**Solution**:
```bash
# Check certificate files
ls -la nginx/ssl/

# Verify certificate
openssl x509 -in nginx/ssl/fullchain.pem -text -noout

# Renew certificate
sudo certbot renew --force-renewal
```

### 5.4 Static Files Not Loading

**Symptoms**: 404 errors for CSS/JS files

**Solution**:
```bash
# Collect static files
docker compose -f docker-compose.prod.yml exec backend uv run python manage.py collectstatic --noinput

# Check static files directory
docker compose -f docker-compose.prod.yml exec backend ls -la staticfiles/

# Verify Nginx configuration
docker compose -f docker-compose.prod.yml exec frontend nginx -t
```

### 5.5 Memory Issues

**Symptoms**: Container killed, OOM errors

**Solution**:
```bash
# Check memory usage
docker stats

# Increase container memory limit
# Add to docker-compose.prod.yml:
services:
  backend:
    deploy:
      resources:
        limits:
          memory: 2G

# Reduce Gunicorn workers
# Change in entrypoint:
gunicorn config.wsgi:application --workers 2 --timeout 120
```

### 5.6 Email Not Sending

**Symptoms**: Emails not being delivered

**Diagnosis**:
```bash
# Test email configuration
docker compose -f docker-compose.prod.yml exec backend uv run python manage.py shell -c "
from django.core.mail import send_mail
send_mail('Test', 'Test message', 'noreply@eusam.com', ['test@example.com'])
"

# Check Brevo API key
docker compose -f docker-compose.prod.yml exec backend env | grep BREVO
```

### 5.7 Performance Issues

**Symptoms**: Slow response times

**Diagnosis**:
```bash
# Check database query performance
docker compose -f docker-compose.prod.yml exec backend uv run python manage.py shell -c "
from django.db import connection
from django.test.utils import CaptureQueriesContext
# Run queries and check
"

# Check Redis connection
docker compose -f docker-compose.prod.yml exec backend uv run python -c "
import redis
r = redis.from_url('redis://redis:6379/1')
print(r.ping())
"

# Monitor container resources
docker compose -f docker-compose.prod.yml top
```

---

## 6. Monitoring Setup

### 6.1 Health Check Endpoints

The application provides health check endpoints:

| Endpoint | Purpose |
|----------|---------|
| `/api/v1/health/` | Basic health check |
| `/api/v1/health/db/` | Database connectivity |
| `/api/v1/health/cache/` | Redis connectivity |

### 6.2 Sentry Integration

Add to `backend/config/settings/base.py`:

```python
import sentry_sdk
from sentry_sdk.integrations.django import DjangoIntegration

if SENTRY_DSN := os.environ.get("SENTRY_DSN"):
    sentry_sdk.init(
        dsn=SENTRY_DSN,
        integrations=[DjangoIntegration()],
        traces_sample_rate=0.1,
        profiles_sample_rate=0.1,
        environment=os.environ.get("DJANGO_SETTINGS_MODULE", "development").split(".")[-1],
    )
```

### 6.3 Prometheus Metrics

Create `backend/config/settings/monitoring.py`:

```python
# Add django-prometheus
INSTALLED_APPS += ["django_prometheus"]
MIDDLEWARE = ["django_prometheus.middleware.PrometheusBeforeMiddleware"] + MIDDLEWARE + ["django_prometheus.middleware.PrometheusAfterMiddleware"]
```

Add to `docker-compose.prod.yml`:

```yaml
  prometheus:
    image: prom/prometheus:latest
    container_name: eusam-prometheus
    volumes:
      - ./monitoring/prometheus.yml:/etc/prometheus/prometheus.yml
    ports:
      - "9090:9090"
    restart: unless-stopped

  grafana:
    image: grafana/grafana:latest
    container_name: eusam-grafana
    volumes:
      - grafana_data:/var/lib/grafana
    ports:
      - "3000:3000"
    restart: unless-stopped
```

### 6.4 Log Management

Configure structured logging in `backend/config/settings/base.py`:

```python
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "json": {
            "()": "pythonjsonlogger.jsonlogger.JsonFormatter",
            "format": "%(asctime)s %(name)s %(levelname)s %(message)s",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "json",
        },
    },
    "root": {
        "handlers": ["console"],
        "level": "INFO",
    },
    "loggers": {
        "django": {"handlers": ["console"], "level": "INFO", "propagate": False},
        "api": {"handlers": ["console"], "level": "DEBUG", "propagate": False},
        "services": {"handlers": ["console"], "level": "DEBUG", "propagate": False},
    },
}
```

### 6.5 Uptime Monitoring

Use external services for uptime monitoring:
- **UptimeRobot** (Free tier available)
- **Pingdom**
- **Better Uptime**

Configure webhook alerts to:
- Slack
- PagerDuty
- Email

---

## 7. Scaling Recommendations

### 7.1 Vertical Scaling

For moderate traffic (up to 10,000 users):

| Component | Configuration |
|-----------|---------------|
| Server | 8 vCPU, 16 GB RAM |
| Database | db.r5.large (AWS RDS) |
| Redis | cache.r5.large (AWS ElastiCache) |
| Workers | 4 Gunicorn workers |

### 7.2 Horizontal Scaling

For high traffic (10,000+ users):

```yaml
# docker-compose.scale.yml
services:
  backend:
    deploy:
      replicas: 3
      resources:
        limits:
          cpus: '2'
          memory: 2G
        reservations:
          cpus: '1'
          memory: 1G
```

**Load Balancer Configuration**:

```nginx
upstream backend {
    least_conn;
    server backend-1:8000 weight=5;
    server backend-2:8000 weight=5;
    server backend-3:8000 weight=5;
    keepalive 32;
}
```

### 7.3 Database Scaling

**Read Replicas**:

```python
# settings/production.py
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ.get("DB_NAME"),
        "USER": os.environ.get("DB_USER"),
        "PASSWORD": os.environ.get("DB_PASSWORD"),
        "HOST": os.environ.get("DB_HOST"),
        "PORT": os.environ.get("DB_PORT"),
    },
    "replica": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ.get("DB_NAME"),
        "USER": os.environ.get("DB_USER"),
        "PASSWORD": os.environ.get("DB_PASSWORD"),
        "HOST": os.environ.get("DB_REPLICA_HOST"),
        "PORT": os.environ.get("DB_PORT"),
    }
}

DATABASE_ROUTERS = ["config.routers.ReadReplicaRouter"]
```

### 7.4 Caching Strategy

**Multi-level caching**:

```python
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": os.environ.get("REDIS_URL"),
        "OPTIONS": {
            "CLIENT_CLASS": "django_redis.client.DefaultClient",
        }
    },
    "local": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "unique-snowflake",
    }
}
```

### 7.5 CDN Configuration

Use CloudFront, Cloudflare, or similar CDN:

```nginx
# Add to nginx config
location /static/ {
    alias /usr/share/nginx/html/static/;
    expires 1y;
    add_header Cache-Control "public, immutable";
    
    # CDN headers
    add_header X-Cache-Status $upstream_cache_status;
}

location /media/ {
    proxy_pass http://backend;
    expires 30d;
    add_header Cache-Control "public";
}
```

### 7.6 Queue Processing

For background tasks, add Celery workers:

```yaml
# docker-compose.prod.yml
  celery_worker:
    build: ./backend
    container_name: eusam-celery
    command: uv run celery -A config worker -l INFO --concurrency=4
    env_file:
      - .env
    depends_on:
      - redis
      - db
    restart: unless-stopped

  celery_beat:
    build: ./backend
    container_name: eusam-celery-beat
    command: uv run celery -A config beat -l INFO
    env_file:
      - .env
    depends_on:
      - redis
    restart: unless-stopped
```

### 7.7 Resource Monitoring

Monitor these metrics for scaling decisions:

| Metric | Scale Up Threshold |
|--------|-------------------|
| CPU Usage | > 70% sustained |
| Memory Usage | > 80% sustained |
| Response Time | > 500ms p95 |
| Error Rate | > 1% |
| Queue Length | > 1000 pending |

---

## Quick Reference Commands

```bash
# Start all services
docker compose -f docker-compose.prod.yml up -d

# Stop all services
docker compose -f docker-compose.prod.yml down

# View logs
docker compose -f docker-compose.prod.yml logs -f

# Restart specific service
docker compose -f docker-compose.prod.yml restart backend

# Execute command in container
docker compose -f docker-compose.prod.yml exec backend uv run python manage.py shell

# Update deployment
git pull origin main
docker compose -f docker-compose.prod.yml up -d --build

# Database migrations
docker compose -f docker-compose.prod.yml exec backend uv run python manage.py migrate

# Create superuser
docker compose -f docker-compose.prod.yml exec backend uv run python manage.py createsuperuser

# Check container health
docker compose -f docker-compose.prod.yml ps
docker stats --no-stream
```

---

## Support

For deployment issues:
1. Check logs: `docker compose -f docker-compose.prod.yml logs -f`
2. Review this documentation
3. Check GitHub Issues
4. Contact: dev-team@eusam.com