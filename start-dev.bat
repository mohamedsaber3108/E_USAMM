@echo off
echo ======================================
echo E-USAM Platform - Development Startup
echo ======================================
echo.

echo Choose setup method:
echo 1. Docker (Recommended - Everything in containers)
echo 2. Local Development (Backend + Frontend separately)
echo.

set /p choice="Enter your choice (1 or 2): "

if "%choice%"=="1" goto docker
if "%choice%"=="2" goto local
echo Invalid choice!
goto end

:docker
echo.
echo Starting with Docker...
echo.
docker-compose up --build
goto end

:local
echo.
echo Starting Local Development...
echo.
echo Opening two terminal windows:
echo - Terminal 1: Backend (Django)
echo - Terminal 2: Frontend (React)
echo.
echo Press any key to continue...
pause >nul

start "E-USAM Backend" cmd /k "cd /d M:\E-USAM\backend && python manage.py runserver"
start "E-USAM Frontend" cmd /k "cd /d M:\E-USAM\frontend && npm run dev"

echo.
echo Development servers starting...
echo Backend will be at: http://localhost:8000
echo Frontend will be at: http://localhost:5173
echo.

:end
pause
