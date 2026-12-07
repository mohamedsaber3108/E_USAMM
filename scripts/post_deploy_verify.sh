#!/usr/bin/env bash
# Post-deploy gate, owner-run. Prints PASS, FAIL or SKIP per step. Names and counts only.
#   1. audit_feature_wiring --strict   (SKIP if the command does not exist in this build)
#   2. Playwright role matrix, read-only (SKIP if frontend/e2e or npx is missing)
# Usage: bash scripts/post_deploy_verify.sh
# Env names: WATCH_PYTHON, WATCH_MANAGE, E2E_BASE_URL, E2E_<ROLE>_EMAIL, E2E_<ROLE>_PASSWORD
#   (roles FREE PLUS PRO ORG SUPER_ADMIN; a role with unset vars is skipped by the suite).
# Never prints env values. No exit call: the result is the last line and the return code.
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$HERE/.."
FAILS=0

if [ -n "${WATCH_PYTHON:-}" ]; then
  PY="$WATCH_PYTHON"
elif [ -x "$ROOT/backend/.venv/bin/python" ]; then
  PY="$ROOT/backend/.venv/bin/python"
else
  PY="python3"
fi
MANAGE="${WATCH_MANAGE:-$ROOT/backend/manage.py}"

step_wiring() {
  echo "== audit_feature_wiring --strict"
  if "$PY" "$MANAGE" help audit_feature_wiring >/dev/null 2>&1; then
    if "$PY" "$MANAGE" audit_feature_wiring --strict; then
      echo "PASS audit_feature_wiring"
    else
      echo "FAIL audit_feature_wiring"
      FAILS=$((FAILS + 1))
    fi
  else
    echo "SKIP audit_feature_wiring (command not in this build)"
  fi
}

step_playwright() {
  echo "== Playwright role matrix"
  if [ ! -d "$ROOT/frontend/e2e" ] || ! command -v npx >/dev/null 2>&1; then
    echo "SKIP playwright (frontend/e2e or npx missing)"
    return
  fi
  if (cd "$ROOT/frontend" && npx -y @playwright/test@1.52 test --config e2e/playwright.config.ts); then
    echo "PASS playwright"
  else
    echo "FAIL playwright"
    FAILS=$((FAILS + 1))
  fi
}

step_wiring
step_playwright

if [ "$FAILS" -eq 0 ]; then
  echo "RESULT PASS"
  true
else
  echo "RESULT FAIL ($FAILS step(s)). STOP: do not continue the release. See the rollback section of the release report."
  false
fi
