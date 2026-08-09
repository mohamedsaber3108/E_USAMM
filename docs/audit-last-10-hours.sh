#!/bin/bash
# Comprehensive 10-Hour Audit Script
# Run on server: bash audit-last-10-hours.sh

echo "========================================"
echo "  E-USAM 10-Hour Audit Report"
echo "  Date: $(date)"
echo "========================================"
echo ""

PROJECT_DIR="/home/ubuntu/.openclaw/workspace-architect/E-USAM"
cd "$PROJECT_DIR" || exit 1

# 1. GIT CHANGES
echo "[1] GIT COMMITS (Last 10 Hours)"
echo "----------------------------------------"
git log --since="10 hours ago" --oneline --all || echo "No commits"
echo ""
echo "Files changed in recent commits:"
git diff --name-status HEAD~3 HEAD 2>/dev/null || echo "No changes"
echo ""

# 2. FILE MODIFICATIONS
echo "[2] RECENTLY MODIFIED FILES"
echo "----------------------------------------"
echo "Backend files modified in last 10 hours:"
find backend -type f -mmin -600 2>/dev/null | head -20
echo ""
echo "Frontend files modified in last 10 hours:"
find frontend -type f -mmin -600 2>/dev/null | head -20
echo ""

# 3. PYTHON PACKAGES
echo "[3] PYTHON ENVIRONMENT CHECK"
echo "----------------------------------------"
source backend/.venv/bin/activate 2>/dev/null
pip list --format=freeze > /tmp/current-packages.txt
echo "Total packages: $(wc -l < /tmp/current-packages.txt)"
echo ""
echo "Recently installed (check pip history):"
grep -E "Successfully installed|Requirement already satisfied" ~/.pip/pip.log 2>/dev/null | tail -10 || echo "No pip log"
echo ""

# 4. NPM PACKAGES
echo "[4] NODE PACKAGES CHECK"
echo "----------------------------------------"
cd frontend
echo "Package.json last modified:"
stat -c "%y %n" package.json 2>/dev/null || stat -f "%Sm %N" package.json
echo ""
echo "Node_modules size:"
du -sh node_modules 2>/dev/null || echo "Not found"
echo ""
cd ..

# 5. RUNNING PROCESSES
echo "[5] RUNNING PROCESSES"
echo "----------------------------------------"
echo "Django/Gunicorn:"
ps aux | grep -E "gunicorn|django" | grep -v grep
echo ""
echo "Node/NPM:"
ps aux | grep -E "node|npm" | grep -v grep | head -5
echo ""

# 6. DATABASE CHANGES
echo "[6] DATABASE MIGRATIONS"
echo "----------------------------------------"
source backend/.venv/bin/activate
python backend/manage.py showmigrations courses | tail -5
echo ""
echo "Recent migrations:"
ls -lht backend/api/courses/migrations/*.py | head -5
echo ""

# 7. ENVIRONMENT VARIABLES
echo "[7] ENVIRONMENT FILES"
echo "----------------------------------------"
echo "Backend .env modified:"
stat -c "%y" backend/.env 2>/dev/null || stat -f "%Sm" backend/.env
echo ""
echo "Environment variables set (non-sensitive):"
grep -E "^[A-Z_]+=" backend/.env 2>/dev/null | grep -v -E "SECRET|KEY|PASSWORD" | head -10
echo ""

# 8. DEPLOYED FILES
echo "[8] DEPLOYED FRONTEND FILES"
echo "----------------------------------------"
echo "Recently deployed to /var/www/hub:"
ls -lht /var/www/hub/assets/*.js 2>/dev/null | head -10
echo ""

# 9. SYSTEM PACKAGES
echo "[9] SYSTEM PACKAGES (APT)"
echo "----------------------------------------"
echo "Recently installed system packages:"
grep " install " /var/log/apt/history.log 2>/dev/null | tail -10 || echo "No apt history"
echo ""

# 10. DOCKER/SERVICES
echo "[10] DOCKER & SERVICES"
echo "----------------------------------------"
echo "Docker containers:"
docker ps 2>/dev/null || echo "Docker not running / not installed"
echo ""
echo "Systemd services related to project:"
systemctl list-units --type=service --state=running | grep -E "gunicorn|django|node|npm|eusam" || echo "None found"
echo ""

# 11. NGINX CONFIGURATION
echo "[11] NGINX CONFIGURATION"
echo "----------------------------------------"
echo "Nginx configs modified in last 10 hours:"
find /etc/nginx -type f -mmin -600 2>/dev/null || echo "None"
echo ""

# 12. SUSPICIOUS FILES
echo "[12] SUSPICIOUS FILES CHECK"
echo "----------------------------------------"
echo "Files in project root (non-standard):"
ls -la . | grep -v -E "^d|README|LICENSE|\.git|backend|frontend|scripts|deploy|package|node_modules"
echo ""
echo "Temp/cache files:"
find . -type f -name "*.tmp" -o -name "*.cache" -o -name ".DS_Store" 2>/dev/null | head -10
echo ""

# 13. LOGS
echo "[13] RECENT ERROR LOGS"
echo "----------------------------------------"
echo "Django errors (last 20 lines):"
tail -20 backend/logs/gunicorn-error.log 2>/dev/null || echo "No log file"
echo ""

# 14. DISK USAGE
echo "[14] DISK USAGE"
echo "----------------------------------------"
echo "Project size:"
du -sh . 2>/dev/null
echo ""
echo "Backend size:"
du -sh backend 2>/dev/null
echo ""
echo "Frontend size:"
du -sh frontend 2>/dev/null
echo ""

# 15. ASSESSMENT SYSTEM (Today's Work)
echo "[15] ASSESSMENT SYSTEM VERIFICATION"
echo "----------------------------------------"
source backend/.venv/bin/activate
python manage.py shell << 'EOF'
from api.courses.models import Course, CourseAssessment, AssessmentQuestion
try:
    course = Course.objects.get(slug='javascript-essentials')
    assessment = course.assessment
    print(f"✓ Assessment exists: {assessment.questions.count()} questions")
except:
    print("✗ No assessment found")
EOF
echo ""

echo "========================================"
echo "  Audit Complete"
echo "========================================"
echo ""
echo "WHAT TO CHECK:"
echo "1. Files modified outside project scope"
echo "2. Unexpected packages installed"
echo "3. Services running that don't belong"
echo "4. Environment variables from other project"
echo "5. Files in wrong directories"
echo ""
echo "Generated: $(date)"
