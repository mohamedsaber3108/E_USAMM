# E-USAM Platform - Claude Code Instructions

## Project Overview
- **Stack**: Django 5.2 + DRF backend, React 18 + Vite + Tailwind frontend
- **Server**: `/home/ubuntu/.openclaw/workspace-architect/E-USAM`
- **Virtual env**: `.venv` (activates as "django-app")
- **Service**: `eusam-backend.service` (Gunicorn port 8002)
- **Domain**: https://edu.usamif.com
- **Languages**: English + Arabic (bilingual)
- **AI Models**: AWS Bedrock (Nova Lite, DeepSeek v3.2, Llama4 Maverick)

## Architecture
- 16 Django apps: `api/users`, `api/courses`, `api/onboarding`, `api/analytics`, etc.
- 19 services in `backend/services/`
- Frontend: 37 pages, 94 components, React Query for data fetching
- Auth: JWT via `dj-rest-auth`, cookie-based (`eusam-auth`)
- User model uses **email** (not username) as primary identifier

## Mandatory Workflow

### Before ANY edit:
1. **Read the full file** (not just grep snippets)
2. **Check imports** — verify what's available
3. **Check types/interfaces** — verify property names match reality
4. **Check the call chain** — who calls this? what does it return?

### Before ANY deployment:
1. **Verify syntax** — `python -c "import module"` or build
2. **Check all imports resolve** — new functions must be imported in urls.py/index files
3. **Check URL routes** — ensure view is both imported AND in urlpatterns
4. **Build frontend** — `npm run build` must succeed
5. **Only then** restart service

### Django-specific:
- Function views need: `from rest_framework.decorators import api_view, permission_classes`
- Permission needs: `from rest_framework.permissions import IsAuthenticated`
- New views must be added to BOTH imports in urls.py AND urlpatterns list
- User model has NO `username` field — use `email`
- UserProfile is accessed via `user.profile`

### React-specific:
- `useAuth()` returns `{ user, isAuthenticated, isLoading, login, register, logout }`
- `isAuthenticated` is a **separate boolean**, NOT `user.is_authenticated`
- `user` object has: `id, email, first_name, last_name, is_staff, is_superuser`
- `user` does NOT have: `username, is_authenticated, profile` (profile is backend-only)
- Always use `isAuthenticated` from useAuth(), never `user?.is_authenticated`

## Key File Locations
- Backend settings: `backend/config/settings/base.py`
- API routes: `backend/config/urls.py` → each app's `urls.py`
- Frontend routes: `frontend/src/App.tsx`
- Auth context: `frontend/src/contexts/AuthContext.tsx`
- API client: `frontend/src/api/client.ts`
- Tour system: `frontend/src/lib/onboarding/engine.ts` (driver.js based)

## Deployment Commands
```bash
cd /home/ubuntu/.openclaw/workspace-architect/E-USAM/backend
source .venv/bin/activate
python manage.py makemigrations
python manage.py migrate
python manage.py collectstatic --noinput
sudo systemctl restart eusam-backend

cd ../frontend
npm run build
sudo systemctl reload nginx
```

## Skills Active
- `/task-observer` — Monitors retries, enforces verify-before-deploy
- `/impeccable` — Frontend quality standards
- `/superpowers` — Development methodology
- `/deep-check` — Full trace analysis before fixes
