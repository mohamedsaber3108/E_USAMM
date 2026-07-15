@echo off
REM E-USAM Development Server Quick Start Script (Windows)
REM This script starts all required services for development

echo ================================
echo E-USAM Development Server
echo ================================
echo.

REM Check if backend venv exists
if not exist "backend\.venv" (
    echo [ERROR] Backend virtual environment not found!
    echo Please run: cd backend ^&^& python -m venv .venv ^&^& .venv\Scripts\pip install -r requirements.txt
    pause
    exit /b 1
)

REM Check if frontend node_modules exists
if not exist "frontend\node_modules" (
    echo [ERROR] Frontend dependencies not installed!
    echo Please run: cd frontend ^&^& npm install
    pause
    exit /b 1
)

REM Check if .env files exist
if not exist "backend\.env" (
    echo [WARNING] backend\.env not found!
    echo Please create backend\.env with required configuration
)

if not exist "frontend\.env" (
    echo [WARNING] frontend\.env not found!
    echo Please create frontend\.env with VITE_API_URL=http://localhost:8000/api
)

echo Starting services...
echo.

REM Create logs directory if it doesn't exist
if not exist "logs" mkdir logs

REM Start Backend
echo [1/2] Starting Django Backend...
start "E-USAM Backend" /MIN cmd /c "cd backend && .venv\Scripts\activate && python manage.py runserver > ..\logs\backend.log 2>&1"

timeout /t 5 /nobreak >nul

echo [OK] Backend starting...
echo   URL: http://localhost:8000
echo   Admin: http://localhost:8000/admin
echo.

REM Start Frontend
echo [2/2] Starting Vite Frontend...
start "E-USAM Frontend" /MIN cmd /c "cd frontend && npm run dev > ..\logs\frontend.log 2>&1"

timeout /t 5 /nobreak >nul

echo [OK] Frontend starting...
echo   URL: http://localhost:5173
echo.

echo ================================
echo All services starting!
echo ================================
echo.
echo Access the platform:
echo   - Frontend: http://localhost:5173
echo   - Backend API: http://localhost:8000/api
echo   - Admin Panel: http://localhost:8000/admin
echo   - API Docs: http://localhost:8000/api/schema/swagger-ui/
echo.
echo Logs:
echo   - Backend: logs\backend.log
echo   - Frontend: logs\frontend.log
echo.
echo Services are running in background windows
echo Close those windows to stop the services
echo.
pause
