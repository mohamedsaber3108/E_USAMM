#!/usr/bin/env bash
# Tests for the staging guard in deploy/deploy.sh (DEPLOY_MODE=staging).
# Dry-run only, plus one apply refusal that stops before any change. No network, no real deploy.
# Run: bash deploy/tests/test_staging_guard.sh
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCRIPT="$HERE/../deploy.sh"
TMP="$(mktemp -d)"
trap 'rm -rf -- "$TMP"' EXIT
PASS=0
FAIL=0
ok() { PASS=$((PASS + 1)); echo "ok   $1"; }
bad() { FAIL=$((FAIL + 1)); echo "FAIL $1"; }

SHA="0123456789abcdef0123456789abcdef01234567"
export DEPLOY_REPO_DIR="$TMP/repo"
mkdir -p "$DEPLOY_REPO_DIR/backend" "$DEPLOY_REPO_DIR/frontend"
export DEPLOY_LOG="$TMP/deploy.log"
export HOME="$TMP"
HOST="$(hostname)"
unset FRONTEND_PUBLISH_DIR SMOKE_URL DEPLOY_BACKEND_UNIT PRODUCTION_DB_NAME

# run <expected rc> <label> <grep text> [env assignments...] -- extra deploy args
check() {
  local want="$1" label="$2" text="$3"
  shift 3
  local rc=0
  env "$@" > "$TMP/out.txt" 2>&1 || rc=$?
  if [ "$rc" = "$want" ] && grep -q -- "$text" "$TMP/out.txt"; then ok "$label"
  else bad "$label (rc=$rc, want $want)"; cat "$TMP/out.txt"; fi
}

bash -n "$SCRIPT" && ok "bash -n" || bad "bash -n"

GOOD=(DEPLOY_MODE=staging "DEPLOY_EXPECTED_HOST=$HOST" DEPLOY_PRODUCTION_HOST=prod-host-name
  STAGING_DB_NAME=eusam_staging DEPLOY_BACKEND_UNIT=eusam-backend-staging)

check 0 "staging with safe names passes (dry-run)" "staging guard ok" "${GOOD[@]}" bash "$SCRIPT" "$SHA"
check 0 "staging dry-run skips the backup check" "skipped in staging mode" "${GOOD[@]}" bash "$SCRIPT" "$SHA"
check 3 "refuses when this host is the production host" "production host" "${GOOD[@]}" "DEPLOY_PRODUCTION_HOST=$HOST" bash "$SCRIPT" "$SHA"
check 1 "refuses without DEPLOY_PRODUCTION_HOST" "needs DEPLOY_PRODUCTION_HOST" "${GOOD[@]}" DEPLOY_PRODUCTION_HOST= bash "$SCRIPT" "$SHA"
check 3 "refuses database eusam_db" "production database name" "${GOOD[@]}" STAGING_DB_NAME=eusam_db bash "$SCRIPT" "$SHA"
check 3 "refuses database named PRODUCTION_DB_NAME" "production database name" "${GOOD[@]}" PRODUCTION_DB_NAME=other_db STAGING_DB_NAME=other_db bash "$SCRIPT" "$SHA"
check 3 "refuses a database name without staging or stg" "must contain" "${GOOD[@]}" STAGING_DB_NAME=mydb bash "$SCRIPT" "$SHA"
check 3 "refuses a missing database name" "needs STAGING_DB_NAME" "${GOOD[@]}" STAGING_DB_NAME= bash "$SCRIPT" "$SHA"
check 3 "refuses the production unit name" "staging unit" "${GOOD[@]}" DEPLOY_BACKEND_UNIT=eusam-backend bash "$SCRIPT" "$SHA"
mkdir -p "$TMP/webroot"
check 3 "refuses the production web root" "production web root" "${GOOD[@]}" FRONTEND_PUBLISH_DIR=/var/www/eusam bash "$SCRIPT" "$SHA"
check 1 "apply refuses a production database name, nothing changed" "REFUSE/ERROR" "${GOOD[@]}" STAGING_DB_NAME=eusam_db bash "$SCRIPT" "$SHA" --apply

# Without DEPLOY_MODE the guard is off and the old behaviour stays.
check 0 "no DEPLOY_MODE: guard off, dry-run passes" "STEP a: host name ok" "DEPLOY_EXPECTED_HOST=$HOST" bash "$SCRIPT" "$SHA"

echo "passed=$PASS failed=$FAIL"
[ "$FAIL" = 0 ]
