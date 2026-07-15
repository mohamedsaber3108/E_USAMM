#!/bin/bash
# E-USAM Development Server Quick Start Script
# This script starts all required services for development

echo "================================"
echo "E-USAM Development Server"
echo "================================"
echo ""

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Check if backend venv exists
if [ ! -d "backend/.venv" ]; then
    echo -e "${RED}Error: Backend virtual environment not found!${NC}"
    echo "Please run: cd backend && python -m venv .venv && pip install -r requirements.txt"
    exit 1
fi

# Check if frontend node_modules exists
if [ ! -d "frontend/node_modules" ]; then
    echo -e "${RED}Error: Frontend dependencies not installed!${NC}"
    echo "Please run: cd frontend && npm install"
    exit 1
fi

# Check if .env files exist
if [ ! -f "backend/.env" ]; then
    echo -e "${RED}Warning: backend/.env not found!${NC}"
    echo "Please create backend/.env with required configuration"
fi

if [ ! -f "frontend/.env" ]; then
    echo -e "${RED}Warning: frontend/.env not found!${NC}"
    echo "Please create frontend/.env with VITE_API_URL=http://localhost:8000/api"
fi

echo -e "${BLUE}Starting services...${NC}"
echo ""

# Function to cleanup on exit
cleanup() {
    echo ""
    echo -e "${RED}Shutting down services...${NC}"
    kill $BACKEND_PID 2>/dev/null
    kill $FRONTEND_PID 2>/dev/null
    exit 0
}

trap cleanup SIGINT SIGTERM

# Start Backend
echo -e "${GREEN}[1/2] Starting Django Backend...${NC}"
cd backend
source .venv/bin/activate 2>/dev/null || .venv/Scripts/activate 2>/dev/null
python manage.py runserver > ../logs/backend.log 2>&1 &
BACKEND_PID=$!
cd ..

sleep 3

# Check if backend started successfully
if ps -p $BACKEND_PID > /dev/null; then
    echo -e "${GREEN}✓ Backend started (PID: $BACKEND_PID)${NC}"
    echo "  URL: http://localhost:8000"
    echo "  Admin: http://localhost:8000/admin"
else
    echo -e "${RED}✗ Backend failed to start. Check logs/backend.log${NC}"
    exit 1
fi

# Start Frontend
echo -e "${GREEN}[2/2] Starting Vite Frontend...${NC}"
cd frontend
npm run dev > ../logs/frontend.log 2>&1 &
FRONTEND_PID=$!
cd ..

sleep 3

# Check if frontend started successfully
if ps -p $FRONTEND_PID > /dev/null; then
    echo -e "${GREEN}✓ Frontend started (PID: $FRONTEND_PID)${NC}"
    echo "  URL: http://localhost:5173"
else
    echo -e "${RED}✗ Frontend failed to start. Check logs/frontend.log${NC}"
    kill $BACKEND_PID 2>/dev/null
    exit 1
fi

echo ""
echo -e "${GREEN}================================${NC}"
echo -e "${GREEN}All services running!${NC}"
echo -e "${GREEN}================================${NC}"
echo ""
echo "Access the platform:"
echo "  • Frontend: http://localhost:5173"
echo "  • Backend API: http://localhost:8000/api"
echo "  • Admin Panel: http://localhost:8000/admin"
echo "  • API Docs: http://localhost:8000/api/schema/swagger-ui/"
echo ""
echo "Logs:"
echo "  • Backend: logs/backend.log"
echo "  • Frontend: logs/frontend.log"
echo ""
echo -e "${BLUE}Press Ctrl+C to stop all services${NC}"
echo ""

# Keep script running
wait
