#!/bin/bash
# Quick 60-Second Audit
# Run: bash quick-audit.sh

cd /home/ubuntu/.openclaw/workspace-architect/E-USAM || exit 1

echo "🔍 Quick E-USAM Audit (60 seconds)"
echo "===================================="
echo ""

# 1. Git Status
echo "1️⃣  Git Status:"
git status --short || echo "Clean"
echo ""

# 2. Last 3 Commits
echo "2️⃣  Last 3 Commits:"
git log --oneline -3
echo ""

# 3. Unexpected Files
echo "3️⃣  Checking Root Directory:"
UNEXPECTED=$(ls -a | grep -v -E "^\.\.?$|backend|frontend|scripts|deploy|\.git|README|LICENSE|DEPLOY|PHASE|MASTER|ARCHITECTURE|\.md$|\.sh$|\.py$|\.yml$|\.txt$|package|migration" | head -10)
if [ -z "$UNEXPECTED" ]; then
    echo "   ✓ Clean"
else
    echo "   ⚠ Unexpected files:"
    echo "$UNEXPECTED"
fi
echo ""

# 4. Python Packages
echo "4️⃣  Checking Python Packages:"
source backend/.venv/bin/activate 2>/dev/null
SUSPICIOUS=$(pip list 2>/dev/null | grep -iE "flask|fastapi|scrapy|celery|tensorflow|torch|mongodb|mysql-connector")
if [ -z "$SUSPICIOUS" ]; then
    echo "   ✓ No suspicious packages"
else
    echo "   ⚠ Found:"
    echo "$SUSPICIOUS"
fi
echo ""

# 5. NPM Packages
echo "5️⃣  Checking NPM Packages:"
cd frontend
SUSPICIOUS_NPM=$(grep -E "express|mongodb|mysql|redis|openai" package.json 2>/dev/null)
if [ -z "$SUSPICIOUS_NPM" ]; then
    echo "   ✓ No suspicious packages"
else
    echo "   ⚠ Found:"
    echo "$SUSPICIOUS_NPM"
fi
cd ..
echo ""

# 6. Environment Variables
echo "6️⃣  Checking Environment:"
UNEXPECTED_ENV=$(grep -iE "^(MONGODB|MYSQL|OPENAI|STRIPE|TWILIO)" backend/.env 2>/dev/null)
if [ -z "$UNEXPECTED_ENV" ]; then
    echo "   ✓ No unexpected env vars"
else
    echo "   ⚠ Found:"
    echo "$UNEXPECTED_ENV"
fi
HAS_AWS=$(grep -E "AWS_ACCESS_KEY_ID|AWS_SECRET_ACCESS_KEY" backend/.env 2>/dev/null)
if [ -n "$HAS_AWS" ]; then
    echo "   ✓ AWS credentials present (needed)"
fi
echo ""

# 7. Running Processes
echo "7️⃣  Checking Processes:"
UNEXPECTED_PROC=$(pgrep -x "mongod|mysql|redis-server|celery" 2>/dev/null)
if [ -z "$UNEXPECTED_PROC" ]; then
    echo "   ✓ No unexpected processes"
else
    echo "   ⚠ Found unexpected processes:"
    ps aux | grep -E "mongod|mysql|redis|celery" | grep -v grep
fi

if pgrep -f "gunicorn.*8002" > /dev/null; then
    echo "   ✓ Django running (port 8002)"
else
    echo "   ✗ Django NOT running"
fi
echo ""

# 8. Assessment System
echo "8️⃣  Verifying Assessment System:"
source backend/.venv/bin/activate
python manage.py shell << 'EOF'
from api.courses.models import Course, CourseAssessment
try:
    course = Course.objects.get(slug='javascript-essentials')
    assessment = course.assessment
    count = assessment.questions.count()
    print(f"   ✓ Assessment: {count} questions")
    print(f"   ✓ require_assessment: {course.require_assessment}")
except Exception as e:
    print(f"   ✗ Error: {e}")
EOF
echo ""

# 9. Deployed Frontend
echo "9️⃣  Checking Deployment:"
if [ -f "/var/www/hub/assets/CourseAssessment-"*".js" ]; then
    echo "   ✓ Assessment page deployed"
else
    echo "   ✗ Assessment page NOT found"
fi
LATEST=$(ls -t /var/www/hub/assets/*.js 2>/dev/null | head -1)
if [ -n "$LATEST" ]; then
    AGE=$(stat -c %Y "$LATEST" 2>/dev/null || stat -f %m "$LATEST")
    NOW=$(date +%s)
    HOURS=$(( (NOW - AGE) / 3600 ))
    echo "   ℹ  Last deployed: ${HOURS}h ago"
fi
echo ""

# 10. Database
echo "🔟 Checking Database:"
source backend/.venv/bin/activate
python manage.py showmigrations courses 2>/dev/null | grep "0105" || echo "   ✗ Migration not applied"
echo ""

echo "===================================="
echo "✅ Quick Audit Complete"
echo ""
echo "To run full audit: bash audit-last-10-hours.sh"
echo "To verify clean state: bash verify-clean-state.sh"
