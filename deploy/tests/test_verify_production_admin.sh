#!/bin/bash
# Tests the /admin/ check of scripts/verify_production.sh with a fake curl and openssl on PATH.
# Needs real jq. Usage: bash deploy/tests/test_verify_production_admin.sh
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
mkdir -p "$TMP/bin"

# Fake curl: admin answer comes from FAKE_ADMIN_CODE and FAKE_ADMIN_LOC.
cat > "$TMP/bin/curl" <<'EOF'
#!/bin/bash
out=""; fmt=""; url=""
while [ $# -gt 0 ]; do
    case "$1" in
        -o) out="$2"; shift 2 ;;
        -w) fmt="$2"; shift 2 ;;
        --max-time|-X|-H|-d) shift 2 ;;
        -*) shift ;;
        *) url="$1"; shift ;;
    esac
done
code=200; body=""; loc=""
case "$url" in
    */django-admin/) code=302; loc="https://edu.example.com/django-admin/login/?next=/django-admin/" ;;
    */admin/) code="$FAKE_ADMIN_CODE"; loc="$FAKE_ADMIN_LOC" ;;
    */api/v1/health/) body='{"status":"healthy","commit":"abc1234","migrations_pending":false}' ;;
    */api/v1/courses/) body='{"results":[]}' ;;
    */api/v1/auth/login/) code=400 ;;
    */api/v1/nonexistent-page-xyz/) body='Not found' ;;
    */assets/*) body='js' ;;
    *) body='<div id="root"></div><script src="/assets/app.js"></script>' ;;
esac
if [ -n "$out" ] && [ "$out" != "/dev/null" ]; then printf '%s' "$body" > "$out"; fi
if [ -n "$fmt" ]; then
    fmt="${fmt//%\{http_code\}/$code}"
    fmt="${fmt//%\{redirect_url\}/$loc}"
    printf '%s' "$fmt"
else
    printf '%s' "$body"
fi
EOF
cat > "$TMP/bin/openssl" <<'EOF'
#!/bin/bash
echo "Verify return code: 0 (ok)"
EOF
chmod +x "$TMP/bin/curl" "$TMP/bin/openssl"

FAILS=0
# run_case NAME EXPECTED_EXIT ADMIN_CODE ADMIN_LOC
run_case() {
    local name="$1" want="$2"
    FAKE_ADMIN_CODE="$3" FAKE_ADMIN_LOC="$4" PATH="$TMP/bin:$PATH" \
        bash "$ROOT/scripts/verify_production.sh" https://edu.example.com > "$TMP/out.txt" 2>&1
    local got=$?
    if [ "$got" = "$want" ]; then
        echo "PASS: $name (exit $got)"
    else
        echo "FAIL: $name (exit $got, wanted $want)"; cat "$TMP/out.txt"; FAILS=$((FAILS + 1))
    fi
}

run_case "200 passes" 0 200 ""
run_case "302 to /admin/login/ passes" 0 302 "https://edu.example.com/admin/login/?next=/admin/"
run_case "302 to another host fails" 1 302 "https://evil.example.org/admin/login/"
run_case "302 to same host other path fails" 1 302 "https://edu.example.com/somewhere/"
run_case "500 fails" 1 500 ""
run_case "no answer (000) fails" 1 000 ""

[ "$FAILS" -eq 0 ] && echo "ALL PASSED" && exit 0
echo "$FAILS FAILED"; exit 1
