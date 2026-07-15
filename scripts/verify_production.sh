#!/bin/bash
# Production Verification Script for E-USAM
# Run after deployment to verify all critical endpoints are working.
# Usage: bash scripts/verify_production.sh

DOMAIN="${1:-https://edu.usamif.com}"
PASS=0
FAIL=0

check() {
    local desc="$1"
    local url="$2"
    local expected_status="${3:-200}"

    status=$(curl -s -o /dev/null -w "%{http_code}" --max-time 10 "$url")
    if [ "$status" = "$expected_status" ]; then
        echo "  [PASS] $desc ($url) -> $status"
        PASS=$((PASS + 1))
    else
        echo "  [FAIL] $desc ($url) -> $status (expected $expected_status)"
        FAIL=$((FAIL + 1))
    fi
}

echo "============================================"
echo "  E-USAM Production Verification"
echo "  Domain: $DOMAIN"
echo "  Time: $(date)"
echo "============================================"
echo ""

echo "--- Core Endpoints ---"
check "Homepage" "$DOMAIN/"
check "API Health" "$DOMAIN/api/v1/health/"
check "Courses API" "$DOMAIN/api/v1/courses/"
check "Sitemap" "$DOMAIN/api/sitemap.xml"

echo ""
echo "--- Auth Endpoints ---"
check "Login endpoint (POST accepted)" "$DOMAIN/api/v1/auth/login/" "405"

echo ""
echo "--- Static Assets ---"
check "Robots.txt" "$DOMAIN/robots.txt"

echo ""
echo "--- Security Checks ---"
debug_check=$(curl -s --max-time 10 "$DOMAIN/api/v1/health/" | grep -c "debug")
if [ "$debug_check" = "0" ]; then
    echo "  [PASS] DEBUG mode is OFF"
    PASS=$((PASS + 1))
else
    echo "  [FAIL] DEBUG mode may be ON"
    FAIL=$((FAIL + 1))
fi

ssl_check=$(curl -sI --max-time 10 "$DOMAIN/" | grep -i "strict-transport-security")
if [ -n "$ssl_check" ]; then
    echo "  [PASS] HSTS header present"
    PASS=$((PASS + 1))
else
    echo "  [FAIL] HSTS header missing"
    FAIL=$((FAIL + 1))
fi

xframe_check=$(curl -sI --max-time 10 "$DOMAIN/api/v1/health/" | grep -i "x-frame-options")
if [ -n "$xframe_check" ]; then
    echo "  [PASS] X-Frame-Options header present"
    PASS=$((PASS + 1))
else
    echo "  [FAIL] X-Frame-Options header missing"
    FAIL=$((FAIL + 1))
fi

echo ""
echo "============================================"
echo "  Results: $PASS passed, $FAIL failed"
echo "============================================"

if [ "$FAIL" -gt 0 ]; then
    exit 1
fi
