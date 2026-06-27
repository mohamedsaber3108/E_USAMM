# E-USAM — Gamified E-Learning Platform

A card-based gamified learning platform where students learn by flipping UNO-style cards, answering quizzes, completing action challenges, and tracking their progress.

## 📖 Documentation

- **[QUICK-START.md](QUICK-START.md)** — Fast setup guide with Docker (⚠️ Recommended if C drive is full)
- **[SETUP.md](SETUP.md)** — Complete setup instructions (Docker & Local)
- **[Instructions.md](Instructions.md)** — Detailed development guide

## 🚀 Quick Start

### Option 1: Docker (Recommended)

```bash
docker compose up --build
```

- **Frontend**: http://localhost
- **Backend API**: http://localhost:8000
- **Admin Panel**: http://localhost/admin (admin@usam.com / admin123)

### Option 2: Manual Setup

**Backend:**
```bash
cd backend
pip install uv
uv sync
cp .env.example .env  # Edit as needed
uv run python manage.py migrate
uv run python manage.py load_sample_courses
uv run python manage.py createsuperuser
uv run python manage.py runserver
```

**Frontend:**
```bash
cd frontend
npm install
cp .env .env.local  # Edit API URL if needed
npm run dev
```

## 🏗 Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Django 5.2, Django REST Framework, dj-rest-auth, JWT |
| Frontend | React 18, TypeScript, Vite, TailwindCSS, shadcn/ui |
| State | React Query, React Context |
| Database | SQLite (dev) / PostgreSQL (prod) |
| Admin | Django Unfold |
| Deployment | Docker, Nginx, Gunicorn |

## 📚 Features

### ✅ MVP (Current)
- **Course catalog** with filtering, search, and categories
- **Card-based learning** — 5 card types: Knowledge, Quiz, Action, Discussion, Power
- **3D card flip animation** (UNO-style)
- **Quiz system** with multiple choice, feedback, and scoring
- **Progress tracking** with real-time updates
- **User auth** (register, login, JWT cookies)
- **Enrollment system** (free courses)
- **My Learning dashboard** with stats
- **Course completion celebration** (confetti!)
- **Responsive design** (mobile-first)
- **Admin panel** with color-coded cards, progress bars, bulk actions
- **48-card sample course** pre-loaded

### 🔜 Phase 4 (Payments)
- Stripe checkout integration
- Subscription plans
- Course bundles
- Purchase history

## 📁 Project Structure

```
E-USAM/
├── backend/
│   ├── api/
│   │   ├── courses/     # Course models, views, serializers, admin
│   │   ├── users/       # Custom user model, auth
│   │   └── core/        # Shared utilities
│   ├── config/          # Django settings
│   ├── Dockerfile
│   └── entrypoint.sh
├── frontend/
│   ├── src/
│   │   ├── api/         # API client & types
│   │   ├── contexts/    # Auth context
│   │   ├── pages/       # All page components
│   │   ├── components/  # UI components
│   │   └── App.tsx      # Router setup
│   ├── Dockerfile
│   └── nginx.conf
└── docker-compose.yml
```

## 🔌 API Endpoints

### Public
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/courses/` | List published courses |
| GET | `/api/v1/courses/{slug}/` | Course detail |
| GET | `/api/v1/courses/{slug}/preview/` | Preview cards |
| GET | `/api/v1/courses/{slug}/reviews/` | Course reviews |
| GET | `/api/v1/categories/` | Course categories |

### Authenticated
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/courses/{slug}/enroll/` | Enroll in course |
| GET | `/api/v1/courses/{slug}/content/` | Full course content |
| POST | `/api/v1/cards/{id}/reveal/` | Reveal a card |
| POST | `/api/v1/cards/{id}/complete/` | Complete a card |
| GET | `/api/v1/enrollments/my-courses/` | My enrollments |
| GET | `/api/v1/my-progress/` | Dashboard stats |
| POST | `/api/v1/reviews/` | Submit review |

### Auth
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/auth/login` | Login |
| POST | `/api/v1/auth/logout` | Logout |
| POST | `/api/v1/auth/register/` | Register |
| GET | `/api/v1/auth/user/` | Current user |
| POST | `/api/v1/auth/token/refresh/` | Refresh JWT |

## 🎨 Card Types

| Type | Color | Purpose |
|------|-------|---------|
| 📘 Knowledge | Red | Core educational content |
| 🔵 Quiz | Blue | Multiple choice questions |
| 🟢 Action | Green | Practical challenges |
| 🟡 Discussion | Yellow | Reflection prompts |
| ⚫ Power | Black | Game mechanics (skip, reverse, etc.) |

## 🧪 Sample Course

Pre-loaded: **"Find Your Why — Skills, Niche & Value Proposition"**
- 48 cards (10 knowledge, 15 quiz, 10 action, 8 discussion, 5 power)
- 600 total points
- Freelancing/Niche category

## 📝 License

MIT
