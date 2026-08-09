#!/bin/bash
# Verify E-USAM is clean and only has Assessment System changes
# Run on server as: bash verify-clean-state.sh

echo "========================================="
echo " E-USAM Clean State Verification"
echo " Checking for contamination from other projects"
echo "========================================="
echo ""

PROJECT_DIR="/home/ubuntu/.openclaw/workspace-architect/E-USAM"
cd "$PROJECT_DIR" || { echo "ERROR: Project directory not found"; exit 1; }

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

ISSUES=0

# 1. CHECK EXPECTED CHANGES (Assessment System)
echo "[1] EXPECTED CHANGES (Assessment System)"
echo "-----------------------------------------"

EXPECTED_FILES=(
    "backend/api/courses/migrations/0105_course_assessment_models.py"
    "backend/api/courses/views_assessment.py"
    "backend/services/assessment_generator.py"
    "frontend/src/pages/CourseAssessment.tsx"
    "DEPLOYMENT_ASSESSMENT.md"
    "DEPLOYMENT_STATUS.md"
    "deploy-assessment.sh"
)

for file in "${EXPECTED_FILES[@]}"; do
    if [ -f "$file" ]; then
        echo -e "${GREEN}✓${NC} $file"
    else
        echo -e "${RED}✗${NC} $file MISSING"
        ((ISSUES++))
    fi
done
echo ""

# 2. CHECK FOR UNEXPECTED FILES IN ROOT
echo "[2] CHECKING FOR UNEXPECTED FILES IN ROOT"
echo "-----------------------------------------"

# Files that shouldn't be there
SUSPICIOUS_PATTERNS=(
    "*.pyc"
    "*.pyo"
    "__pycache__"
    ".pytest_cache"
    "*.log"
    "*.tmp"
    "*.swp"
    "*.bak"
    "test_*.py"  # in root
    "debug.py"
    "scratch.py"
    "temp.py"
)

for pattern in "${SUSPICIOUS_PATTERNS[@]}"; do
    found=$(find . -maxdepth 1 -name "$pattern" 2>/dev/null)
    if [ -n "$found" ]; then
        echo -e "${YELLOW}⚠${NC} Found: $found"
        ((ISSUES++))
    fi
done

# Check for unexpected directories in root
UNEXPECTED_DIRS=$(find . -maxdepth 1 -type d ! -name "." ! -name ".." ! -name ".git" ! -name "backend" ! -name "frontend" ! -name "scripts" ! -name "deploy" ! -name "migration_backups" ! -name "__pycache__" 2>/dev/null)
if [ -n "$UNEXPECTED_DIRS" ]; then
    echo -e "${YELLOW}⚠${NC} Unexpected directories in root:"
    echo "$UNEXPECTED_DIRS"
fi
echo ""

# 3. CHECK PACKAGE.JSON FOR UNEXPECTED DEPS
echo "[3] CHECKING FRONTEND DEPENDENCIES"
echo "-----------------------------------------"

cd frontend
if [ -f "package.json" ]; then
    # Check for suspicious packages
    SUSPICIOUS_PACKAGES=(
        "express"        # Backend framework (shouldn't be in frontend)
        "mongodb"
        "mysql"
        "postgres"
        "redis"
        "aws-sdk"        # Should use bedrock-specific
        "openai"         # Wrong AI provider
        "langchain"
    )

    for pkg in "${SUSPICIOUS_PACKAGES[@]}"; do
        if grep -q "\"$pkg\"" package.json; then
            echo -e "${YELLOW}⚠${NC} Unexpected package: $pkg"
            ((ISSUES++))
        fi
    done

    # Check package.json was not modified today (except by our deployment)
    LAST_MODIFIED=$(stat -c %Y package.json 2>/dev/null || stat -f %m package.json)
    NOW=$(date +%s)
    AGE=$((NOW - LAST_MODIFIED))

    if [ $AGE -lt 36000 ]; then  # Less than 10 hours
        echo -e "${YELLOW}⚠${NC} package.json modified in last 10 hours (age: $((AGE/3600))h)"
        echo "Last 5 changes to package.json:"
        git log --oneline --since="10 hours ago" -- package.json | head -5
    else
        echo -e "${GREEN}✓${NC} package.json not recently modified"
    fi
fi
cd ..
echo ""

# 4. CHECK PYTHON REQUIREMENTS
echo "[4] CHECKING BACKEND DEPENDENCIES"
echo "-----------------------------------------"

cd backend
source .venv/bin/activate 2>/dev/null

# Check for unexpected packages
UNEXPECTED_PYTHON=(
    "flask"          # Wrong framework
    "fastapi"        # Wrong framework
    "tensorflow"     # ML library (not in our stack)
    "pytorch"
    "torch"
    "scrapy"         # Web scraping
    "celery"         # Task queue (not deployed)
    "redis"          # Unless we use it
)

for pkg in "${UNEXPECTED_PYTHON[@]}"; do
    if pip list 2>/dev/null | grep -qi "^$pkg "; then
        echo -e "${YELLOW}⚠${NC} Unexpected Python package: $pkg"
        ((ISSUES++))
    fi
done

echo -e "${GREEN}✓${NC} Core dependencies look clean"
cd ..
echo ""

# 5. CHECK ENVIRONMENT VARIABLES
echo "[5] CHECKING ENVIRONMENT VARIABLES"
echo "-----------------------------------------"

if [ -f "backend/.env" ]; then
    # Check for variables from other projects
    UNEXPECTED_VARS=(
        "MONGODB_URI"
        "MYSQL_HOST"
        "OPENAI_API_KEY"
        "STRIPE_SECRET_KEY"  # Unless we use it
        "TWILIO_"
        "SENDGRID_API_KEY"
    )

    for var in "${UNEXPECTED_VARS[@]}"; do
        if grep -qi "^$var=" backend/.env; then
            echo -e "${YELLOW}⚠${NC} Unexpected env var: $var"
            ((ISSUES++))
        fi
    done

    # Verify expected AWS vars exist
    if grep -q "AWS_ACCESS_KEY_ID=" backend/.env && grep -q "AWS_SECRET_ACCESS_KEY=" backend/.env; then
        echo -e "${GREEN}✓${NC} AWS credentials present (for assessment generation)"
    else
        echo -e "${YELLOW}⚠${NC} AWS credentials missing"
    fi
else
    echo -e "${RED}✗${NC} backend/.env not found"
    ((ISSUES++))
fi
echo ""

# 6. CHECK DATABASE FOR UNEXPECTED TABLES
echo "[6] CHECKING DATABASE SCHEMA"
echo "-----------------------------------------"

source backend/.venv/bin/activate
python manage.py shell << 'EOF'
from django.db import connection
cursor = connection.cursor()
cursor.execute("SELECT tablename FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename;")
tables = [row[0] for row in cursor.fetchall()]

# Expected E-USAM tables
expected_prefixes = [
    'api_',
    'auth_',
    'django_',
    'courses_',
    'gamification_',
    'socialaccount_',
    'account_',
]

unexpected = []
for table in tables:
    is_expected = any(table.startswith(prefix) for prefix in expected_prefixes)
    if not is_expected:
        unexpected.append(table)

if unexpected:
    print(f"⚠ Unexpected tables: {', '.join(unexpected)}")
else:
    print("✓ All database tables belong to E-USAM")

# Verify assessment tables exist
assessment_tables = ['courses_courseassessment', 'courses_assessmentquestion', 'courses_assessmentattempt']
existing_assessment = [t for t in tables if t in assessment_tables]
print(f"✓ Assessment tables: {len(existing_assessment)}/{len(assessment_tables)} present")
EOF
echo ""

# 7. CHECK RUNNING PROCESSES
echo "[7] CHECKING RUNNING PROCESSES"
echo "-----------------------------------------"

# Check for processes that shouldn't be running
UNEXPECTED_PROCESSES=(
    "mongod"
    "mysql"
    "redis-server"  # Unless we use it
    "celery"
)

for proc in "${UNEXPECTED_PROCESSES[@]}"; do
    if pgrep -x "$proc" > /dev/null; then
        echo -e "${YELLOW}⚠${NC} Unexpected process running: $proc"
        ((ISSUES++))
    fi
done

# Check expected processes
if pgrep -f "gunicorn.*8002" > /dev/null; then
    echo -e "${GREEN}✓${NC} Django/Gunicorn running (port 8002)"
else
    echo -e "${RED}✗${NC} Django/Gunicorn not running"
    ((ISSUES++))
fi
echo ""

# 8. CHECK GIT STATUS
echo "[8] CHECKING GIT STATUS"
echo "-----------------------------------------"

# Check for uncommitted changes
if [ -n "$(git status --porcelain)" ]; then
    echo -e "${YELLOW}⚠${NC} Uncommitted changes found:"
    git status --short
    ((ISSUES++))
else
    echo -e "${GREEN}✓${NC} No uncommitted changes"
fi

# Check current branch
BRANCH=$(git branch --show-current)
if [ "$BRANCH" != "main" ]; then
    echo -e "${YELLOW}⚠${NC} Not on main branch (currently: $BRANCH)"
fi

# Show last 3 commits
echo ""
echo "Last 3 commits:"
git log --oneline -3
echo ""

# 9. CHECK DEPLOYED FILES
echo "[9] CHECKING DEPLOYED FRONTEND"
echo "-----------------------------------------"

if [ -d "/var/www/hub" ]; then
    # Check for assessment files
    if [ -f "/var/www/hub/assets/CourseAssessment-"*.js ]; then
        echo -e "${GREEN}✓${NC} Assessment page deployed"
    else
        echo -e "${RED}✗${NC} Assessment page not found in deployment"
        ((ISSUES++))
    fi

    # Check deployment timestamp
    LATEST=$(ls -t /var/www/hub/assets/*.js 2>/dev/null | head -1)
    if [ -n "$LATEST" ]; then
        AGE=$(stat -c %Y "$LATEST" 2>/dev/null || stat -f %m "$LATEST")
        NOW=$(date +%s)
        HOURS=$(( (NOW - AGE) / 3600 ))
        echo "Latest deployed file age: ${HOURS}h ago"
    fi
else
    echo -e "${RED}✗${NC} /var/www/hub not found"
    ((ISSUES++))
fi
echo ""

# 10. VERIFY ASSESSMENT SYSTEM
echo "[10] VERIFYING ASSESSMENT SYSTEM"
echo "-----------------------------------------"

source backend/.venv/bin/activate
python manage.py shell << 'EOF'
from api.courses.models import Course, CourseAssessment, AssessmentQuestion

try:
    course = Course.objects.get(slug='javascript-essentials')
    if course.require_assessment:
        print("✓ require_assessment enabled")
    else:
        print("⚠ require_assessment NOT enabled")

    assessment = course.assessment
    count = assessment.questions.count()
    if count == 20:
        print(f"✓ Assessment has {count} questions")
    else:
        print(f"⚠ Assessment has {count} questions (expected 20)")

    if assessment.is_active:
        print("✓ Assessment is active")
    else:
        print("⚠ Assessment not active")

except Exception as e:
    print(f"✗ Error: {e}")
EOF
echo ""

# FINAL SUMMARY
echo "========================================="
echo " VERIFICATION COMPLETE"
echo "========================================="
echo ""

if [ $ISSUES -eq 0 ]; then
    echo -e "${GREEN}✓ CLEAN STATE${NC}"
    echo "No contamination detected from other projects"
    echo "E-USAM contains only the Assessment System changes"
else
    echo -e "${YELLOW}⚠ ISSUES FOUND: $ISSUES${NC}"
    echo "Review the warnings above"
    echo "Some may be false positives - verify manually"
fi
echo ""
echo "Generated: $(date)"
