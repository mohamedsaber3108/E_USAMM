#!/bin/bash
# Production Verification Script for E-USAM
# Usage: bash scripts/verify_production.sh [DOMAIN]
# Exit 1 when any check fails. Needs curl and jq. No secrets are used.

DOMAIN="${1:-https://edu.usamif.com}"
HOST="${DOMAIN#*://}"
PASS=0
FAIL=0

GREEN='\033[0;32m'
RED='\033[0;31m'
NC='\033[0m'

ok() { echo -e "${GREEN}✅ $1${NC}"; PASS=$((PASS + 1)); }
bad() { echo -e "${RED}❌ $1${NC}"; FAIL=$((FAIL + 1)); }
code() { curl -s -o /dev/null -w "%{http_code}" --max-time 15 "$@"; }

echo "============================================"
echo "  E-USAM Production Verification"
echo "  Domain: $DOMAIN"
echo "  Time: $(date)"
echo "============================================"

# 1. Homepage 200 (SPA index; keep the body for the asset check)
home_file=$(mktemp)
status=$(curl -s -o "$home_file" -w "%{http_code}" --max-time 15 "$DOMAIN/")
if [ "$status" = "200" ]; then ok "Homepage returns 200"; else bad "Homepage failed ($status)"; fi

# 2. API health: healthy, show commit, no pending migrations
health=$(curl -s --max-time 15 "$DOMAIN/api/v1/health/")
h_status=$(echo "$health" | jq -r '.status' 2>/dev/null)
h_commit=$(echo "$health" | jq -r '.commit // "missing"' 2>/dev/null)
h_pending=$(echo "$health" | jq -r '.migrations_pending | tostring' 2>/dev/null)
echo "   commit=$h_commit migrations_pending=$h_pending"
if [ "$h_status" = "healthy" ]; then ok "API health is healthy"; else bad "API health failed (status=$h_status)"; fi
if [ "$h_pending" = "false" ]; then
    ok "No pending migrations"
else
    bad "migrations_pending is '$h_pending' (expected false)"
fi

# 3. Courses API: 200 and JSON results
courses_file=$(mktemp)
courses_status=$(curl -s -o "$courses_file" -w "%{http_code}" --max-time 15 "$DOMAIN/api/v1/courses/")
if [ "$courses_status" = "200" ] && jq -e '.results | type == "array"' "$courses_file" >/dev/null 2>&1; then
    ok "Courses API: 200, $(jq '.results | length' "$courses_file") courses on page 1"
else
    bad "Courses API failed ($courses_status)"
fi

# 4. Categories API (router path: /api/v1/categories/)
cat_status=$(code "$DOMAIN/api/v1/categories/")
if [ "$cat_status" = "200" ]; then ok "Categories API returns 200"; else bad "Categories API failed ($cat_status)"; fi

# 5. Login endpoint: a bad POST must answer, never 5xx
login_status=$(code -X POST -H "Content-Type: application/json" -d '{}' "$DOMAIN/api/v1/auth/login/")
if [ "$login_status" != "000" ] && [ "$login_status" -lt 500 ] 2>/dev/null; then
    ok "Login endpoint answers POST ($login_status)"
else
    bad "Login endpoint failed ($login_status)"
fi

# 6. Arabic homepage (the SPA sets lang/dir in the browser, so check 200)
ar_status=$(code "$DOMAIN/?lang=ar")
if [ "$ar_status" = "200" ]; then ok "Arabic homepage returns 200"; else bad "Arabic homepage failed ($ar_status)"; fi

# 7. Admin route: 200, or 302 to /admin/login on the same host (no redirect following)
admin_out=$(curl -s -o /dev/null -w "%{http_code} %{redirect_url}" --max-time 15 "$DOMAIN/admin/")
admin_status="${admin_out%% *}"
admin_loc="${admin_out#* }"
if [ "$admin_status" = "200" ]; then
    ok "Admin route returns 200"
elif [ "$admin_status" = "302" ]; then
    case "$admin_loc" in
        "$DOMAIN"/admin/login|"$DOMAIN"/admin/login/*) ok "Admin route returns 302 to ${admin_loc#"$DOMAIN"}" ;;
        *) bad "Admin route 302 goes elsewhere ($admin_loc)" ;;
    esac
else
    bad "Admin route failed ($admin_status)"
fi

# 8. Built asset: first /assets/*.js named in the homepage (Vite build output)
asset=$(grep -oE '/assets/[^"]+\.js' "$home_file" | head -1)
if [ -n "$asset" ]; then
    asset_status=$(code "$DOMAIN$asset")
    if [ "$asset_status" = "200" ] || [ "$asset_status" = "304" ]; then ok "Built asset loads ($asset)"; else bad "Built asset failed ($asset_status $asset)"; fi
else
    bad "No /assets/*.js found in homepage HTML"
fi

# 9. SSL certificate
ssl_result=$(openssl s_client -connect "$HOST:443" -servername "$HOST" < /dev/null 2>&1 | grep 'Verify return code')
if echo "$ssl_result" | grep -q "ok"; then ok "SSL Certificate valid"; else bad "SSL Certificate issue"; fi

# 10. DEBUG is off (404 page must not be a Django debug page)
debug_404=$(curl -s --max-time 15 "$DOMAIN/api/v1/nonexistent-page-xyz/" | grep -c "Traceback\|DEBUG = True\|You're seeing this error")
if [ "$debug_404" = "0" ]; then ok "DEBUG is off"; else bad "DEBUG may be ON (Django debug page detected)"; fi

# 11. SPA admin pages must load directly: 200 and the SPA shell (<div id="root">)
for p in /admin /admin/practice-templates /admin/ai-control /admin/packages /admin/approvals /admin/xp-rules /admin/feature-flags; do
    spa_file=$(mktemp)
    spa_status=$(curl -s -o "$spa_file" -w "%{http_code}" --max-time 15 "$DOMAIN$p")
    if [ "$spa_status" = "200" ] && grep -q 'id="root"' "$spa_file"; then
        ok "Direct load $p returns the SPA shell"
    else
        bad "Direct load $p failed ($spa_status, SPA shell missing or wrong)"
    fi
    rm -f "$spa_file"
done

# 12. Django admin moved to /django-admin/: 302 to its login page
dj_out=$(curl -s -o /dev/null -w "%{http_code} %{redirect_url}" --max-time 15 "$DOMAIN/django-admin/")
dj_status="${dj_out%% *}"
dj_loc="${dj_out#* }"
if [ "$dj_status" = "302" ]; then
    case "$dj_loc" in
        "$DOMAIN"/django-admin/login/*) ok "Django admin returns 302 to ${dj_loc#"$DOMAIN"}" ;;
        *) bad "Django admin 302 goes elsewhere ($dj_loc)" ;;
    esac
else
    bad "Django admin /django-admin/ failed ($dj_status, expected 302)"
fi

rm -f "$home_file" "$courses_file"

echo ""
echo "============================================"
echo "  Results: $PASS passed, $FAIL failed"
echo "============================================"

[ "$FAIL" -gt 0 ] && exit 1
exit 0
