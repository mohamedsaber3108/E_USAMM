#!/bin/bash
# Production Verification Script for E-USAM
# Usage: bash scripts/verify_production.sh

DOMAIN="https://edu.usamif.com"
PASS=0
FAIL=0

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
NC='\033[0m'

echo "============================================"
echo "  E-USAM Production Verification"
echo "  Domain: $DOMAIN"
echo "  Time: $(date)"
echo "============================================"

# 1. Homepage 200
status=$(curl -s -o /dev/null -w "%{http_code}" --max-time 10 "$DOMAIN/")
if [ "$status" = "200" ]; then
    echo -e "${GREEN}✅ Homepage returns 200${NC}"
    PASS=$((PASS + 1))
else
    echo -e "${RED}❌ Homepage failed ($status)${NC}"
    FAIL=$((FAIL + 1))
fi

# 2. API Health
health=$(curl -s --max-time 10 "$DOMAIN/api/health/")
if echo "$health" | grep -qi "ok\|healthy\|status"; then
    echo -e "${GREEN}✅ API Health OK${NC}"
    PASS=$((PASS + 1))
else
    echo -e "${RED}❌ API Health failed${NC}"
    FAIL=$((FAIL + 1))
fi

# 3. Courses API returns data
courses_count=$(curl -s --max-time 10 "$DOMAIN/api/courses/" | jq '.results | length' 2>/dev/null)
if [ "$courses_count" -gt 0 ] 2>/dev/null; then
    echo -e "${GREEN}✅ Courses API: $courses_count courses${NC}"
    PASS=$((PASS + 1))
else
    echo -e "${RED}❌ Courses API empty or failed${NC}"
    FAIL=$((FAIL + 1))
fi

# 4. Login endpoint accepts POST
login_status=$(curl -s -o /dev/null -w "%{http_code}" --max-time 10 -X POST "$DOMAIN/api/auth/login/")
if [ "$login_status" != "000" ]; then
    echo -e "${GREEN}✅ Login endpoint accepts POST ($login_status)${NC}"
    PASS=$((PASS + 1))
else
    echo -e "${RED}❌ Login endpoint unreachable${NC}"
    FAIL=$((FAIL + 1))
fi

# 5. Static files (CSS)
static_status=$(curl -s -o /dev/null -w "%{http_code}" --max-time 10 "$DOMAIN/static/css/main.css")
if [ "$static_status" = "200" ] || [ "$static_status" = "304" ]; then
    echo -e "${GREEN}✅ Static files load ($static_status)${NC}"
    PASS=$((PASS + 1))
else
    echo -e "${RED}❌ Static files failed ($static_status)${NC}"
    FAIL=$((FAIL + 1))
fi

# 6. SSL Certificate
ssl_result=$(openssl s_client -connect edu.usamif.com:443 < /dev/null 2>&1 | grep 'Verify return code')
if echo "$ssl_result" | grep -q "ok"; then
    echo -e "${GREEN}✅ SSL Certificate valid${NC}"
    PASS=$((PASS + 1))
else
    echo -e "${RED}❌ SSL Certificate issue${NC}"
    FAIL=$((FAIL + 1))
fi

# 7. DEBUG is False (404 should be styled, not Django debug)
debug_404=$(curl -s --max-time 10 "$DOMAIN/nonexistent-page-xyz" | grep -c "Django\|Traceback\|DEBUG")
if [ "$debug_404" = "0" ]; then
    echo -e "${GREEN}✅ DEBUG is False (no Django debug page)${NC}"
    PASS=$((PASS + 1))
else
    echo -e "${RED}❌ DEBUG may be ON (Django debug detected)${NC}"
    FAIL=$((FAIL + 1))
fi

echo ""
echo "============================================"
echo "  Results: $PASS passed, $FAIL failed"
echo "============================================"

[ "$FAIL" -gt 0 ] && exit 1