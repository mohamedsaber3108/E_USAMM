# E-USAM Platform - Production Deployment Guide

## Prerequisites

- Docker & Docker Compose installed
- AWS credentials with Bedrock access (us-east-2 region)
- Domain configured (DNS pointing to server)

## Environment Setup

Create a `.env` file in the project root:

```bash
# Required
SECRET_KEY=<generate-with: python -c "import secrets; print(secrets.token_urlsafe(50))">
POSTGRES_PASSWORD=<strong-random-password>

# AWS Bedrock (for AI simulations)
AWS_ACCESS_KEY_ID=<your-key>
AWS_SECRET_ACCESS_KEY=<your-secret>
AWS_REGION=us-east-2

# Domain
ALLOWED_HOSTS=edu.usamif.com,eusam.com,www.eusam.com
CORS_ALLOWED_ORIGINS=https://edu.usamif.com,https://eusam.com
FRONTEND_URL=https://edu.usamif.com

# Optional overrides
POSTGRES_DB=eusam_production
POSTGRES_USER=eusam_user
SECURE_SSL_REDIRECT=False
```

## Deploy

```bash
docker compose up -d --build
```

This will:
1. Start PostgreSQL 15 + Redis 7
2. Build & start Django backend (runs migrations, seeds data, starts gunicorn)
3. Build & start React frontend (Vite build, served via nginx)

## Verify

```bash
# Check all services are healthy
docker compose ps

# Check backend logs
docker compose logs backend

# Test API
curl http://localhost:3000/api/v1/health/

# Test simulations endpoint
curl http://localhost:3000/api/v1/simulations/templates/
```

## Admin Access

Default superuser created on first run:
- URL: `http://localhost:3000/admin/`
- Email: `admin@usam.com`
- Password: `admin123`

Change the password immediately after first login.

## Architecture

```
nginx (:80) --> React SPA (static)
           --> /api/*  --> Django/Gunicorn (:8000)
           --> /admin/* --> Django/Gunicorn (:8000)

Django --> PostgreSQL (:5432)
       --> Redis (:6379)
       --> AWS Bedrock (DeepSeek v3 for AI)
```

## Manual Deployment (without Docker)

### Backend
```bash
cd backend
python manage.py migrate
python manage.py seed_simulations
python manage.py collectstatic --noinput
gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 3
```

### Frontend
```bash
cd frontend
npm install
VITE_API_URL=/api/v1 npm run build
# Serve dist/ with nginx
```
