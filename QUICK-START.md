# 🚀 E-USAM Quick Start Guide

## ⚠️ CRITICAL: Disk Space Issue

Your **C: drive is 100% full**. This prevents installing Node.js and Python packages locally.

## ✅ SOLUTION: Use Docker (Recommended)

Docker will handle everything in containers without filling your C drive further.

---

## Prerequisites

1. **Docker Desktop** - [Download here](https://www.docker.com/products/docker-desktop/)
2. **Git** - Already installed ✓

---

## Setup Steps (5 minutes)

### Step 1: Navigate to Project
```bash
cd M:\E-USAM
```

### Step 2: Check Docker is Running
```bash
docker --version
```

You should see something like: `Docker version 24.0.x`

### Step 3: Build and Start Everything
```bash
docker-compose up --build
```

This command will:
- Build the backend Docker image (Django + Python)
- Build the frontend Docker image (React + Node.js)
- Start both services
- Set up the database
- Connect everything together

**First time run:** This takes 5-10 minutes to download and build images.

**Subsequent runs:** Takes only 10-30 seconds to start.

### Step 4: Wait for Startup

You'll see logs from both services. Wait for:
```
eusam-backend  | Starting development server at http://0.0.0.0:8000/
eusam-frontend | VITE ready in XXXms
```

### Step 5: Create Admin User

Open a **new terminal** and run:
```bash
docker exec -it eusam-backend python manage.py createsuperuser
```

Follow the prompts to create your admin account.

### Step 6: Load Sample Data (Optional)

Load the sample course with 48 cards:
```bash
docker exec -it eusam-backend python manage.py load_sample_courses
```

---

## 🎉 Access Your Application

| Service | URL | Description |
|---------|-----|-------------|
| **Frontend** | http://localhost | Main user interface |
| **Backend API** | http://localhost:8000 | REST API |
| **Admin Panel** | http://localhost:8000/admin | Course management |
| **API Docs** | http://localhost:8000/swagger/ | Interactive API docs |

---

## 🛑 Stopping the Application

In the terminal where docker-compose is running:
- Press `Ctrl+C` to stop gracefully
- Or run: `docker-compose down`

---

## 🔄 Restarting the Application

```bash
cd M:\E-USAM
docker-compose up
```

No need to rebuild unless you change code.

---

## 🧹 Alternative: Free Up C Drive Space (If You Want Local Development)

If you want to develop locally without Docker, you MUST free up space on C drive first:

### Quick Wins:
1. **Clean Windows Temp:**
   ```bash
   cleanmgr
   ```
   - Select C: drive
   - Check "Temporary files", "Downloads folder", "Recycle Bin"
   - Click OK

2. **Clear npm cache:**
   ```bash
   npm cache clean --force
   ```

3. **Clear Python pip cache:**
   ```bash
   pip cache purge
   ```

4. **Windows Disk Cleanup:**
   - Run Disk Cleanup as Administrator
   - Clean system files
   - Remove old Windows updates

5. **Move large applications to M: drive**

### You Need:
- At least **5GB free** on C drive for local development
- Or use Docker (doesn't need C drive space)

---

## 📚 Development Workflow

### Viewing Logs
```bash
# All services
docker-compose logs -f

# Backend only
docker-compose logs -f backend

# Frontend only
docker-compose logs -f frontend
```

### Running Django Commands
```bash
# General format
docker exec -it eusam-backend python manage.py <command>

# Examples:
docker exec -it eusam-backend python manage.py migrate
docker exec -it eusam-backend python manage.py shell
docker exec -it eusam-backend python manage.py makemigrations
```

### Accessing Container Shell
```bash
# Backend
docker exec -it eusam-backend bash

# Frontend
docker exec -it eusam-frontend sh
```

### Rebuilding After Code Changes

**Most changes don't need rebuild:**
- Backend: Auto-reloads on Python file changes
- Frontend: Hot module replacement on save

**When you DO need to rebuild:**
- Changed `requirements.txt` / `pyproject.toml`
- Changed `package.json`
- Changed `Dockerfile` or `docker-compose.yml`

```bash
docker-compose up --build
```

---

## 🐛 Troubleshooting

### "Cannot connect" or "Address already in use"

**Check what's using port 80 or 8000:**
```bash
netstat -ano | findstr ":80"
netstat -ano | findstr ":8000"
```

**Stop conflicting service:**
- IIS: `iisreset /stop`
- Other apps: Check Task Manager

**Or change ports in `docker-compose.yml`:**
```yaml
ports:
  - "8080:80"     # Frontend on 8080 instead of 80
  - "8001:8000"   # Backend on 8001 instead of 8000
```

### "docker: command not found"

Docker Desktop is not running or not installed.

1. Install Docker Desktop
2. Start Docker Desktop
3. Wait for it to fully start (whale icon in system tray)

### Frontend shows "API connection failed"

Backend might not be ready yet. Wait 30 seconds and refresh.

### "No space left on device" (even with Docker)

Docker is trying to write logs or volumes to C drive.

**Move Docker data to M drive:**
1. Open Docker Desktop
2. Settings → Resources → Advanced
3. Change "Disk image location" to M:\DockerData
4. Apply & Restart

---

## 🎯 Next Steps

1. ✅ **Log in to Admin:** http://localhost:8000/admin
   - Create courses, manage users, view enrollments

2. ✅ **Explore the Frontend:** http://localhost
   - Browse courses
   - Sign up as a student
   - Enroll in a course
   - Experience the card-based learning

3. ✅ **Check API Docs:** http://localhost:8000/swagger/
   - Interactive API documentation
   - Test endpoints directly

4. ✅ **Read Full Setup Guide:** See `SETUP.md` for detailed information

---

## 📞 Need Help?

- Full setup guide: `SETUP.md`
- Detailed instructions: `Instructions.md`
- Project structure: See `SETUP.md`

---

## 🎓 Understanding the Platform

**E-USAM** is a gamified e-learning platform with:

- **Card-based courses:** Like UNO cards - reveal and complete
- **5 card types:** Knowledge, Quiz, Action, Discussion, Power
- **Progress tracking:** Real-time progress with points
- **Admin panel:** Full course management
- **Modern UI:** React + Tailwind + shadcn/ui

**Your Current Branch:** `setup/local-development` (created from `develop`)

---

## 🚀 You're All Set!

Start the platform and explore:
```bash
cd M:\E-USAM
docker-compose up
```

Happy coding! 🎉
