#!/bin/bash
set -e

echo "======================================"
echo "  Assessment System Deployment"
echo "======================================"
echo ""

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

BACKEND_DIR="/root/.openclaw/workspace-architect/E-USAM/backend"
FRONTEND_DIST="/root/.openclaw/workspace-architect/E-USAM/frontend/dist"
WEB_ROOT="/var/www/hub"

echo -e "${BLUE}[1/5]${NC} Pulling latest code..."
cd /root/.openclaw/workspace-architect/E-USAM
git pull origin main

echo ""
echo -e "${BLUE}[2/5]${NC} Running database migration..."
cd "$BACKEND_DIR"
source .venv/bin/activate
python manage.py migrate courses

echo ""
echo -e "${BLUE}[3/5]${NC} Deploying frontend..."
if [ -d "$FRONTEND_DIST" ]; then
    echo "Copying frontend build to $WEB_ROOT..."
    cp -r "$FRONTEND_DIST"/* "$WEB_ROOT"/
    echo -e "${GREEN}✓${NC} Frontend deployed"
else
    echo -e "${YELLOW}! Warning: Frontend dist/ not found. Build frontend first:${NC}"
    echo "  cd /root/.openclaw/workspace-architect/E-USAM/frontend && npm run build"
fi

echo ""
echo -e "${BLUE}[4/5]${NC} Restarting Django (Gunicorn)..."
cd "$BACKEND_DIR"

# Kill old processes
echo "Stopping old gunicorn processes..."
pkill -f 'gunicorn.*8002' || echo "No existing processes found"
sleep 2

# Start new
echo "Starting gunicorn on port 8002..."
gunicorn config.wsgi:application \
    --bind 127.0.0.1:8002 \
    --workers 3 \
    --timeout 120 \
    --daemon \
    --access-logfile logs/gunicorn-access.log \
    --error-logfile logs/gunicorn-error.log

sleep 3

echo ""
echo -e "${BLUE}[5/5]${NC} Verifying deployment..."

# Check gunicorn is running
if pgrep -f 'gunicorn.*8002' > /dev/null; then
    echo -e "${GREEN}✓${NC} Gunicorn running (PID: $(pgrep -f 'gunicorn.*8002' | head -1))"
else
    echo -e "${YELLOW}✗ Gunicorn not running!${NC}"
    exit 1
fi

# Health check
HEALTH=$(curl -s http://127.0.0.1:8002/api/v1/health/ || echo '{"status":"error"}')
if echo "$HEALTH" | grep -q '"status":"ok"'; then
    echo -e "${GREEN}✓${NC} API health check passed"
else
    echo -e "${YELLOW}✗ API health check failed${NC}"
    echo "Response: $HEALTH"
fi

# Check migration
MIGRATION_STATUS=$(python manage.py showmigrations courses 2>&1 | grep '0105_course_assessment_models' || echo "")
if echo "$MIGRATION_STATUS" | grep -q '\[X\]'; then
    echo -e "${GREEN}✓${NC} Migration 0105 applied"
else
    echo -e "${YELLOW}! Migration may not be applied:${NC}"
    echo "$MIGRATION_STATUS"
fi

echo ""
echo -e "${GREEN}======================================"
echo "  Deployment Complete!"
echo "======================================${NC}"
echo ""
echo "Next steps:"
echo "1. Enable assessment for a course in admin:"
echo "   https://your-domain.com/admin/courses/course/"
echo "   → Check 'require_assessment'"
echo ""
echo "2. Generate assessment questions:"
echo "   python manage.py shell"
echo "   >>> from api.courses.models import Course"
echo "   >>> from services.assessment_generator import get_assessment_generator"
echo "   >>> course = Course.objects.get(slug='your-course-slug')"
echo "   >>> gen = get_assessment_generator()"
echo "   >>> result = gen.generate_assessment(course, 20)"
echo "   >>> assessment = gen.save_assessment(course, result['questions'])"
echo ""
echo "3. Test the flow:"
echo "   - Complete all cards in the course"
echo "   - Modal should show 'Take Assessment' button"
echo "   - Navigate to /course/{slug}/assessment"
echo ""
echo "Logs:"
echo "  Django: tail -f $BACKEND_DIR/logs/gunicorn-error.log"
echo "  Access: tail -f $BACKEND_DIR/logs/gunicorn-access.log"
