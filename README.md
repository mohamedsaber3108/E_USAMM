# E-USAM - Gamified E-Learning Platform

A card-based, gamified learning platform with AI-powered coaching, career path recommendations, and bilingual (Arabic/English) support.

## Tech Stack

- **Backend**: Django 5.2, Django REST Framework, PostgreSQL, Redis
- **Frontend**: React 18, TypeScript, Vite, Tailwind CSS, shadcn/ui
- **AI**: Amazon Bedrock (Nova Lite) for coaching, evaluation, and content generation
- **Auth**: JWT via dj-rest-auth with HTTP-only cookies
- **Admin**: Django Unfold
- **Deployment**: Ubuntu server, nginx, systemd, gunicorn

## Quick Start (Development)

### Backend

```bash
cd backend
cp .env.example .env  # Edit with your credentials
uv sync
uv run python manage.py migrate
uv run python manage.py runserver
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

## Deployment

```bash
./deploy.sh main
```

## Project Structure

```
backend/
  api/           # Django apps (users, courses, careers, gamification, ai_coach, etc.)
  config/        # Django settings (base, dev, production)
  services/      # AI, email, certificate, gamification services
  middleware/    # Rate limiting, request logging
frontend/
  src/
    api/         # Axios client + typed API functions
    components/  # Reusable UI components (shadcn/ui)
    contexts/    # Auth, Theme providers
    pages/       # Route pages
    i18n/        # Arabic/English translations
```

## Key Features

- Card-based learning (Knowledge, Quiz, Action, Discussion, Power)
- AI Coach "Masar" (career coaching, tutoring, evaluation)
- Gamification (XP, badges, streaks, leaderboard, challenges)
- Career paths with roadmaps and milestones
- Certificate generation (PDF with QR verification)
- Code Sandbox (Monaco editor with execution)
- Dark mode
- Bilingual Arabic/English with RTL support
- PWA-ready

## Production URL

https://edu.usamif.com
