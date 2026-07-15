# E-USAM Premium EdTech Platform - Deployment Guide

Complete guide to deploy and run the E-USAM platform with all latest features.

---

## 🚀 Quick Start (Development)

### Prerequisites
- Python 3.12+
- Node.js 18+
- PostgreSQL 14+ (or SQLite for development)
- Redis (for caching and background jobs)

---

## 📦 Backend Setup

### 1. Navigate to Backend Directory
```bash
cd backend
```

### 2. Create Virtual Environment
```bash
python -m venv .venv
```

### 3. Activate Virtual Environment

**Windows:**
```bash
.venv\Scripts\activate
```

**Linux/Mac:**
```bash
source .venv/bin/activate
```

### 4. Install Dependencies
```bash
pip install -r requirements.txt
# OR if using pyproject.toml:
pip install -e .
```

### 5. Install Additional Packages
```bash
pip install django-imagekit pillow pillow-avif-plugin django-ratelimit
```

### 6. Configure Environment Variables

Create `.env` file in `backend/` directory:

```env
# Django Settings
SECRET_KEY=your-secret-key-here-change-in-production
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
FRONTEND_URL=http://localhost:5173

# Database (PostgreSQL recommended for production)
POSTGRES_DB=eusam_db
POSTGRES_USER=eusam_user
POSTGRES_PASSWORD=your-password-here
POSTGRES_HOST=localhost
POSTGRES_PORT=5432

# For development, you can skip PostgreSQL and use SQLite
# Just comment out the POSTGRES_* variables above

# Redis
REDIS_HOST=localhost
REDIS_PORT=6379

# AWS Bedrock (AI Features)
AWS_REGION=us-east-1
AWS_ACCESS_KEY_ID=your-aws-key
AWS_SECRET_ACCESS_KEY=your-aws-secret

# Email (Optional - for production)
EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend
DEFAULT_FROM_EMAIL=noreply@eusam.com

# Stripe (Optional - for payments)
STRIPE_PUBLIC_KEY=pk_test_...
STRIPE_SECRET_KEY=sk_test_...
STRIPE_WEBHOOK_SECRET=whsec_...
```

### 7. Run Database Migrations
```bash
python manage.py migrate
```

### 8. Create Superuser (Admin)
```bash
python manage.py createsuperuser
```

### 9. Load Sample Data (Optional)
```bash
# Load course categories and sample courses
python manage.py loaddata fixtures/categories.json
python manage.py load_sample_courses
```

### 10. Generate ImageKit Cache (Optional)
```bash
python manage.py generateimages
```

### 11. Run Quality Audit (Check Course Content)
```bash
python manage.py audit_quality
```
This generates a CSV report with quality scores for all courses.

### 12. Start Redis Server
**Windows (if using Redis):**
```bash
redis-server
```

**Linux/Mac:**
```bash
sudo service redis-server start
```

### 13. Start Django Development Server
```bash
python manage.py runserver
```

Backend will be available at: **http://localhost:8000**

### 14. Start Background Worker (Optional - for async tasks)
```bash
python manage.py rqworker default
```

---

## 🎨 Frontend Setup

### 1. Navigate to Frontend Directory
```bash
cd frontend
```

### 2. Install Dependencies
```bash
npm install
```

### 3. Configure Environment Variables

Create `.env` file in `frontend/` directory:

```env
VITE_API_URL=http://localhost:8000/api
VITE_MEDIA_URL=http://localhost:8000/media
```

### 4. Start Development Server
```bash
npm run dev
```

Frontend will be available at: **http://localhost:5173**

### 5. Build for Production
```bash
npm run build
```

This creates optimized production files in `dist/` directory.

---

## 🔧 Additional Services

### Start All Services (Recommended)

**Terminal 1 - Backend:**
```bash
cd backend
.venv\Scripts\activate  # or source .venv/bin/activate
python manage.py runserver
```

**Terminal 2 - Frontend:**
```bash
cd frontend
npm run dev
```

**Terminal 3 - Redis (if using caching/background jobs):**
```bash
redis-server
```

**Terminal 4 - Background Worker (optional):**
```bash
cd backend
.venv\Scripts\activate
python manage.py rqworker default
```

---

## 🌐 Access the Platform

### Development URLs

| Service | URL | Description |
|---------|-----|-------------|
| **Frontend** | http://localhost:5173 | Main user interface |
| **Backend API** | http://localhost:8000/api | REST API endpoints |
| **Admin Panel** | http://localhost:8000/admin | Django admin interface |
| **API Docs** | http://localhost:8000/api/schema/swagger-ui/ | Swagger documentation |
| **Redoc** | http://localhost:8000/api/schema/redoc/ | API documentation |

### Admin Panel Access
- URL: http://localhost:8000/admin
- Username: (your superuser email)
- Password: (your superuser password)

---

## 📊 Key Features to Test

### 1. **Masar AI Coach** (Phase 13.3 Item 3 ✅)
- Navigate to: http://localhost:5173/ai-coach
- New Masar icon branding
- Bilingual AI responses
- Course recommendations
- Context-aware suggestions

### 2. **Course Quality Review** (Phase 13.3 Item 4 ✅)
- Admin Panel → Courses
- View quality badges (color-coded scores)
- Use admin action: "📊 Calculate quality scores"
- Use admin action: "✅ Mark as quality reviewed"
- Or run: `python manage.py audit_quality`

### 3. **Weekly Goals & Achievements** (Gamification)
- View in My Learning dashboard
- Set weekly card completion goals
- Achievement popup notifications
- XP and level progress tracking

### 4. **Image Optimization** (Performance)
- Course thumbnails auto-generated in WebP
- Responsive images (1x, 2x, mobile)
- Faster page loads

### 5. **PWA Support** (Mobile)
- Visit site on mobile
- "Add to Home Screen" prompt
- Offline fallback page
- Service worker caching

### 6. **Profile Page** (Phase 13.3 Item 5 - Next)
- Navigate to: http://localhost:5173/profile
- View user info, achievements, certificates
- Update preferences

---

## 🧪 Testing & Quality Checks

### Backend Tests
```bash
cd backend
python manage.py test
```

### Frontend Tests
```bash
cd frontend
npm run test
```

### Type Checking (Frontend)
```bash
npm run type-check
```

### Linting (Frontend)
```bash
npm run lint
```

### Build Check (Frontend)
```bash
npm run build
```

---

## 📈 Database Management

### Create New Migration
```bash
python manage.py makemigrations
```

### Apply Migrations
```bash
python manage.py migrate
```

### Reset Database (Development Only)
```bash
python manage.py flush
python manage.py migrate
python manage.py createsuperuser
```

---

## 🔍 Debugging

### Backend Logs
- Django logs appear in terminal where `runserver` is running
- Check `logs/` directory if file logging is configured

### Frontend Logs
- Open browser DevTools (F12)
- Check Console tab for errors
- Network tab for API requests

### Common Issues

**Backend won't start:**
- Check `.env` file exists and is configured
- Verify database connection settings
- Run `python manage.py check`

**Frontend won't start:**
- Clear npm cache: `npm cache clean --force`
- Delete `node_modules` and reinstall: `rm -rf node_modules && npm install`
- Check `.env` file for correct API URL

**Images not loading:**
- Ensure `MEDIA_ROOT` and `MEDIA_URL` are configured
- Run `python manage.py collectstatic`
- Check file permissions on `media/` directory

**Redis connection errors:**
- Start Redis server: `redis-server`
- Check Redis is running: `redis-cli ping` (should return PONG)

---

## 🚢 Production Deployment

### Backend (Django)

1. **Set Environment to Production**
   ```env
   DEBUG=False
   ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com
   ```

2. **Collect Static Files**
   ```bash
   python manage.py collectstatic --noinput
   ```

3. **Use Production Server (Gunicorn)**
   ```bash
   pip install gunicorn
   gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 4
   ```

4. **Use Production Database (PostgreSQL)**
   - Configure PostgreSQL credentials in `.env`
   - Run migrations: `python manage.py migrate`

5. **Configure HTTPS**
   - Use Nginx or Apache as reverse proxy
   - Enable SSL with Let's Encrypt

### Frontend (React)

1. **Build Production Bundle**
   ```bash
   npm run build
   ```

2. **Serve with Nginx or Apache**
   - Copy `dist/` contents to web root
   - Configure reverse proxy to backend API

3. **Environment Variables**
   ```env
   VITE_API_URL=https://api.yourdomain.com
   VITE_MEDIA_URL=https://api.yourdomain.com/media
   ```

---

## 📝 Phase 13.3 Completion Status

| Item | Status | Description |
|------|--------|-------------|
| 1. Navigation Architecture | ✅ Complete | Pre/post-login nav separation |
| 2. First Login Welcome | ✅ Complete | Onboarding overlay |
| 3. Masar AI Branding | ✅ Complete | Icon components, translations, system prompt |
| 4. Course Quality Review | ✅ Complete | Audit script, admin actions, quality scoring |
| 5. Profile Page | 🔄 Next | Dedicated profile page with all sections |

**Progress: 4/5 Complete (80%)**

---

## 🆘 Support & Resources

- **Documentation:** Check `docs/` directory
- **API Docs:** http://localhost:8000/api/schema/swagger-ui/
- **GitHub Issues:** Report bugs and feature requests
- **Admin Guide:** See `ADMIN_GUIDE.md` for admin panel usage

---

## 🎉 Next Steps

1. **Complete Profile Page** (Phase 13.3 Item 5)
2. **Test all features** in development
3. **Run quality audit** on all courses
4. **Deploy to staging** environment
5. **User acceptance testing**
6. **Production deployment**

---

**Happy Coding! 🚀**

For questions or issues, check the logs or open a GitHub issue.
