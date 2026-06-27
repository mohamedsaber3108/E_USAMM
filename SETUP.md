# E-USAM Platform - Setup Guide

## 🚀 Quick Start (Recommended - Using Docker)

### Prerequisites
- Docker Desktop installed
- Git

### Setup Steps

1. **Clone and checkout the develop branch:**
   ```bash
   git clone https://github.com/Mahmoud-Elwazeer/E-USAM.git
   cd E-USAM
   git checkout develop
   ```

2. **Start the application with Docker:**
   ```bash
   docker-compose up --build
   ```

3. **Access the application:**
   - Frontend: http://localhost
   - Backend API: http://localhost:8000
   - Admin Panel: http://localhost:8000/admin

4. **Create superuser (in a new terminal):**
   ```bash
   docker exec -it eusam-backend python manage.py createsuperuser
   ```

5. **Load sample course data:**
   ```bash
   docker exec -it eusam-backend python manage.py load_sample_courses
   ```

---

## 💻 Local Development Setup (Without Docker)

### Prerequisites
- Python 3.12+
- Node.js 18+ and npm
- Redis (optional, for caching)
- Git

### Backend Setup

1. **Navigate to backend directory:**
   ```bash
   cd backend
   ```

2. **Create and activate virtual environment:**
   ```bash
   # Windows
   python -m venv venv
   venv\Scripts\activate

   # Linux/Mac
   python -m venv venv
   source venv/bin/activate
   ```

3. **Install uv package manager (recommended):**
   ```bash
   pip install uv
   ```

4. **Install dependencies using uv:**
   ```bash
   uv pip install -e ".[dev]"
   ```

   Or using regular pip:
   ```bash
   pip install -r requirements.txt
   ```

5. **Create .env file:**
   ```bash
   cp .env.example .env
   ```

   Edit `.env` with your settings:
   ```env
   DJANGO_SECRET_KEY=your-secret-key-here
   ENVIRONMENT=development
   FRONTEND_URL=http://localhost:5173
   DEFAULT_FROM_EMAIL=noreply@eusam.local
   REDIS_URL=redis://localhost:6379/0
   BREVO_API_KEY=
   ```

6. **Run migrations:**
   ```bash
   python manage.py migrate
   ```

7. **Create superuser:**
   ```bash
   python manage.py createsuperuser
   ```

8. **Load sample course data:**
   ```bash
   python manage.py load_sample_courses
   ```

9. **Run development server:**
   ```bash
   python manage.py runserver
   ```

   Backend will be available at: http://localhost:8000

### Frontend Setup

1. **Navigate to frontend directory:**
   ```bash
   cd frontend
   ```

2. **Install dependencies:**
   ```bash
   npm install
   ```

3. **Create .env file:**
   ```bash
   # Create .env.local file
   echo "VITE_API_URL=http://localhost:8000/api/v1" > .env.local
   ```

4. **Start development server:**
   ```bash
   npm run dev
   ```

   Frontend will be available at: http://localhost:5173

---

## 📚 Project Structure

```
E-USAM/
├── backend/                 # Django backend
│   ├── api/                # API apps (courses, accounts, etc.)
│   ├── config/             # Django settings
│   ├── manage.py           # Django management script
│   └── pyproject.toml      # Python dependencies
├── frontend/               # React frontend
│   ├── src/
│   │   ├── components/    # React components
│   │   ├── pages/         # Page components
│   │   ├── api/           # API client
│   │   └── hooks/         # Custom hooks
│   └── package.json       # Node dependencies
├── course-template/        # Sample course data
└── docker-compose.yml     # Docker configuration
```

---

## 🔑 Default Credentials (After Setup)

- **Admin Panel:** http://localhost:8000/admin
  - Username: (created during `createsuperuser`)
  - Password: (created during `createsuperuser`)

---

## 🧪 Testing

### Backend Tests
```bash
cd backend
python manage.py test
```

### Frontend Tests
```bash
cd frontend
npm test
```

---

## 🛠️ Useful Commands

### Backend Commands

```bash
# Run migrations
python manage.py migrate

# Create migrations
python manage.py makemigrations

# Create superuser
python manage.py createsuperuser

# Load sample data
python manage.py load_sample_courses

# Clear sample data
python manage.py load_sample_courses --clear

# Run development server
python manage.py runserver

# Open Django shell
python manage.py shell

# Collect static files (production)
python manage.py collectstatic
```

### Frontend Commands

```bash
# Install dependencies
npm install

# Start dev server
npm run dev

# Build for production
npm run build

# Preview production build
npm run preview

# Run linter
npm run lint
```

### Docker Commands

```bash
# Build and start containers
docker-compose up --build

# Start containers (background)
docker-compose up -d

# Stop containers
docker-compose down

# View logs
docker-compose logs -f

# Execute command in container
docker exec -it eusam-backend python manage.py <command>

# Rebuild containers
docker-compose up --build --force-recreate
```

---

## 🐛 Troubleshooting

### Issue: Port already in use
- **Backend (8000):** Stop other Django/Python servers or change port in `docker-compose.yml`
- **Frontend (80 or 5173):** Stop other web servers or change port

### Issue: Database errors
```bash
# Reset database (Docker)
docker-compose down -v
docker-compose up --build

# Reset database (Local)
cd backend
rm db.sqlite3
python manage.py migrate
python manage.py createsuperuser
```

### Issue: Module not found (Backend)
```bash
# Reinstall dependencies
cd backend
pip install -r requirements.txt
# or
uv pip install -e ".[dev]"
```

### Issue: Dependencies error (Frontend)
```bash
# Clean install
cd frontend
rm -rf node_modules package-lock.json
npm install
```

### Issue: CORS errors
- Check `FRONTEND_URL` in backend `.env` matches your frontend URL
- Ensure backend is running and accessible

### Issue: Disk space error
- The C drive is full (100% used). Consider:
  - Cleaning up temporary files
  - Moving project to M drive which has more space
  - Using Docker volumes on M drive

---

## 🚢 Deployment

See [Instructions.md](./Instructions.md) for detailed deployment instructions.

---

## 📖 Additional Resources

- **Backend:** Django REST Framework documentation
- **Frontend:** React + Vite + shadcn/ui documentation
- **Instructions:** See [Instructions.md](./Instructions.md) for detailed development prompts

---

## 💡 Features

- ✅ **Course Management:** Create and manage card-based courses
- ✅ **Gamified Learning:** UNO-style card game interface
- ✅ **Progress Tracking:** Real-time progress updates
- ✅ **Authentication:** JWT-based auth with cookies
- ✅ **Admin Panel:** Django Unfold admin interface
- ✅ **Responsive Design:** Mobile-first design with Tailwind CSS
- ✅ **API Documentation:** Swagger/OpenAPI docs at `/swagger/`

---

## 🤝 Contributing

1. Create a new branch from `develop`
2. Make your changes
3. Test thoroughly
4. Submit a pull request

---

## 📄 License

[Add your license information here]
