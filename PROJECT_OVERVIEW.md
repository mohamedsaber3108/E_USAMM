# E-USAM Project Overview

## What is E-USAM?
A **gamified e-learning platform** for career development, deployed at **https://edu.usamif.com**

## Tech Stack
- **Backend**: Django 5.x + Django REST Framework, Gunicorn on port 8002
- **Frontend**: React 18 + Vite + TypeScript + Tailwind CSS + shadcn/ui
- **Database**: PostgreSQL 16 (local, user: `eusam_user`, db: `eusam_db`, pass: `eusam_pass_2024`)
- **AI**: AWS Bedrock (Amazon Nova Lite `amazon.nova-lite-v1:0`, region: `us-east-2`)
- **Deployment**: Direct on Ubuntu VPS, nginx reverse proxy, Let's Encrypt SSL
- **No Docker** in production currently

## Repository
- **URL**: `https://github.com/Mahmoud-Elwazeer/E-USAM.git`
- **Active branch**: `feature/dark-mode-ai-coach-fixes` (based on `mvp-ready-v1`)
- **Workspace**: `/home/ubuntu/.openclaw/workspace-architect/E-USAM`

## Architecture

### Backend Structure
```
backend/
├── config/settings/ (base.py, dev.py, prod.py)
├── api/
│   ├── courses/ (Course, Category, Card, Enrollment models)
│   ├── users/ (CustomUser, UserProfile)
│   ├── ai_coach/ (CoachSession, TutorSession, chat views)
│   ├── gamification/ (Points, Badges, Leaderboard, Streaks)
│   ├── notifications/ (UserNotification)
│   ├── careers/ (CareerPath, Roadmap)
│   ├── analytics/ (UserActivity, CourseAnalytics)
│   └── core/ (authentication.py, decorators.py)
├── services/
│   └── ai_service.py (AIService, BedrockClient, ModelRouter)
└── locale/ (i18n translations)
```

### Frontend Structure
```
frontend/
├── src/
│   ├── pages/ (Landing, CourseCatalog, CourseDetail, CoursePlayer,
│   │           AICoach, Leaderboard, Badges, CareerPaths, MyLearning,
│   │           Notifications, Login, Register, NotFound)
│   ├── components/ (Navbar, Footer, ui/)
│   ├── contexts/ (AuthContext, ThemeContext)
│   ├── api/ (index.ts - axios client)
│   ├── i18n/ (index.ts, en.json, ar.json)
│   └── main.tsx
├── index.html
└── vite.config.ts
```

### Deployment
- **Nginx config**: `/etc/nginx/sites-enabled/eusam`
- **Systemd service**: `/etc/systemd/system/eusam-backend.service`
- **Frontend dir**: `/var/www/eusam/`
- **Backend .env**: `/home/ubuntu/.openclaw/workspace-architect/E-USAM/backend/.env`
- **Settings module**: `config.settings.dev`

## Database Schema (Key Models)

### Course & Cards
- `Course`: title, slug, description, category, instructor, level, duration, is_published, is_featured, thumbnail, language
- `Card`: course (FK), title, content, card_type (knowledge/quiz/action/discussion/power), order, points, is_preview
- `Category`: name, slug, description, icon
- `Enrollment`: user, course, progress, completed_at

### Users
- `CustomUser`: email (username), first_name, last_name, role
- `UserProfile`: user, bio, avatar, preferences

### Gamification
- `UserPoints`: user, points, level
- `Badge`: name, description, icon, criteria
- `UserBadge`: user, badge, earned_at
- `Streak`: user, current_streak, longest_streak

### AI Coach
- `CoachSession`: user, messages (JSON), context, active
- `TutorSession`: user, course, card, messages (JSON)

## Current Data
- 55 courses, 6 categories, 4 users
- Each course has ~10 cards (seeded via management commands)
- Card types: Knowledge (4), Quiz (2), Action (2), Discussion (1), Power (1) = 130 pts per course

## What's Working ✅
1. User auth (login/register/logout with JWT cookies)
2. Course catalog (browse, filter, search)
3. Course detail & player (card-based learning)
4. AI Coach chatbot (general career guidance, Amazon Nova)
5. Gamification system (points, badges, leaderboard)
6. Career paths & roadmaps
7. Notifications
8. Dark mode
9. AR/EN language toggle (UI strings only)
10. Responsive design

## What's NOT Done ❌
1. **Course content bilingual storage** — No `title_ar`/`content_ar` fields in DB. Content is English-only.
2. **Course content rewrite** — Still AI-generated with dashes/separators. Needs professional rewrite.
3. **Code Sandbox** — No embedded terminal/compiler for technical courses
4. **Predefined exercise templates** — Not built
5. **AI Answer Evaluation** — No separate evaluation model for assessing user answers
6. **API routing AI** — No AI that selects appropriate API per scenario
7. **Production hardening** — DEBUG=True, SQLite backup still exists, no rate limiting on most endpoints

## AI Service Architecture
- **File**: `backend/services/ai_service.py`
- **Provider**: AWS Bedrock
- **Model**: `amazon.nova-lite-v1:0` (all tasks)
- **TaskTypes**: LEARNING_COACH, TUTOR_RESPONSE, ASSESSMENT_ANALYSIS, PATH_RECOMMENDATION, EVALUATION, QUIZ_VARIANTS, etc.
- **Converse API** used for Nova models
- **Singleton pattern** via `get_ai_service()`

## Key Fixes Applied
1. `SafeJWTCookieAuthentication` — returns None instead of 401 for public endpoints
2. Rate limiter `group` param fix — login was 500ing
3. Switched from Meta Llama (geo-blocked in Egypt) to Amazon Nova
4. No-cache headers on index.html to prevent stale SPA loads
5. `@fallback` nginx location for proper SPA routing

## Environment Variables (backend/.env)
```
SECRET_KEY=WY59cSNe7zpBo3nhydqkOMEM377cVvQO-Sfxh2Rh-PHgavPEAcvyoHP68_CdzXQaaZ8
POSTGRES_DB=eusam_db
POSTGRES_USER=eusam_user
POSTGRES_PASSWORD=eusam_pass_2024
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
AWS_ACCESS_KEY_ID=AKIAYKFQRAGECWYEMVYI
AWS_SECRET_ACCESS_KEY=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
AWS_BEDROCK_REGION=us-east-2
AI_MODEL=amazon.nova-lite-v1:0
```

## Seeding Convention
- Management commands: `backend/api/courses/management/commands/seed_cXX.py`
- Each file seeds 1 course + 10 cards
- Card mix: 4 Knowledge + 2 Quiz + 2 Action + 1 Discussion + 1 Power
- Idempotent (skip if slug exists)

## Next Phases (Pending)

### Phase 1: Bilingual Course Content
- Add `title_ar`, `description_ar`, `content_ar` to Course and Card models
- Rewrite content properly (no AI dashes, proper grammar)
- Translate all to Arabic
- Frontend reads content based on i18n.language

### Phase 2: Code Sandbox
- Embed code editor (Monaco) + execution engine (Judge0/Piston API)
- Predefined templates per card type
- Sandbox UI in CoursePlayer for quiz/action cards

### Phase 3: AI Evaluation
- Separate from chatbot
- Evaluates user answers (correct/incorrect)
- Uses predefined templates for discussion/open-ended
- High accuracy, understands context
- API routing layer for selecting appropriate evaluation strategy
