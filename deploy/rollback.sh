#!/usr/bin/env bash
# E-USAM backend rollback (T-22 slice 1). CODE ONLY. systemd + gunicorn model.
#
# Usage:
#   DEPLOY_EXPECTED_HOST=<name> deploy/rollback.sh <40-char SHA>            # dry-run (default)
#   DEPLOY_EXPECTED_HOST=<name> deploy/rollback.sh <40-char SHA> --apply
#
# Env names: DEPLOY_EXPECTED_HOST (required), DEPLOY_REPO_DIR, DEPLOY_VENV_DIR,
# DEPLOY_ENV_FILE, DEPLOY_BACKEND_UNIT, DEPLOY_LOG, HEALTH_URL, FRONTEND_PUBLISH_DIR.
#
# WARNING: migrations are NOT reversed. Old code may fail on new columns or tables.
# Check with: backend/.venv/bin/python manage.py showmigrations
# Reverse a migration by hand only after reading the plan and having a fresh dump.
set -Eeuo pipefail

APPLY=0
FORCE_DRY=0
TARGET_SHA=""
for arg in "$@"; do
  case "$arg" in
    --apply) APPLY=1 ;;
    --dry-run) FORCE_DRY=1 ;;
    -h|--help) sed -n '2,13p' "$0"; exit 0 ;;
    -*) echo "unknown flag: $arg" >&2; exit 2 ;;
    *)
      if [ -n "$TARGET_SHA" ]; then echo "only one SHA allowed" >&2; exit 2; fi
      TARGET_SHA="$arg"
      ;;
  esac
done
DRY=1
if [ "$APPLY" = 1 ] && [ "$FORCE_DRY" = 0 ]; then DRY=0; fi

REPO_DIR="${DEPLOY_REPO_DIR:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
BACKEND_DIR="$REPO_DIR/backend"
FRONTEND_DIR="$REPO_DIR/frontend"
VENV_DIR="${DEPLOY_VENV_DIR:-$BACKEND_DIR/.venv}"
PY="$VENV_DIR/bin/python"
UNIT="${DEPLOY_BACKEND_UNIT:-eusam-backend}"
LOG_FILE="${DEPLOY_LOG:-$HOME/eusam-deploy.log}"
HEALTH_URL="${HEALTH_URL:-http://127.0.0.1:8002/api/v1/health/}"
SUDO=""
if [ "$(id -u)" != "0" ]; then SUDO="sudo"; fi

log() {
  local line
  line="$(date -u +%Y-%m-%dT%H:%M:%SZ) ROLLBACK $*"
  if [ "$DRY" = 1 ]; then printf '%s\n' "$line"; else printf '%s\n' "$line" | tee -a "$LOG_FILE"; fi
}
die() { log "REFUSE/ERROR: $*"; exit 1; }

step() {
  local label="$1" dir="$2"
  shift 2
  local cmd="$*"
  log "STEP: $label"
  if [ "$DRY" = 1 ]; then
    log "  dry-run, would run in $dir: ${cmd:0:160}"
    return 0
  fi
  (cd "$dir" && "$@")
}

log "=== start. mode=$([ "$DRY" = 1 ] && echo dry-run || echo APPLY) target=${TARGET_SHA:-none} ==="
log "WARNING: code only. Migrations are NOT reversed. Run showmigrations and read the result."

[[ "$TARGET_SHA" =~ ^[0-9a-f]{40}$ ]] || die "arg 1 must be a full 40-character SHA"
[ -n "${DEPLOY_EXPECTED_HOST:-}" ] || die "DEPLOY_EXPECTED_HOST is not set"
CURRENT_HOST="$(hostname)"
if [ "$CURRENT_HOST" != "$DEPLOY_EXPECTED_HOST" ]; then
  if [ "$DRY" = 1 ]; then
    log "WOULD REFUSE: host is '$CURRENT_HOST', expected '$DEPLOY_EXPECTED_HOST'"
  else
    die "host is '$CURRENT_HOST', expected '$DEPLOY_EXPECTED_HOST'"
  fi
fi

if [ "$DRY" = 0 ]; then
  if [ -n "${DEPLOY_ENV_FILE:-}" ]; then
    [ -r "$DEPLOY_ENV_FILE" ] || die "DEPLOY_ENV_FILE is not readable"
    set -a
    # shellcheck disable=SC1090
    . "$DEPLOY_ENV_FILE"
    set +a
  fi
  [ -x "$PY" ] || die "python not found at $PY (set DEPLOY_VENV_DIR)"
  log "current HEAD: $(git -C "$REPO_DIR" rev-parse HEAD)"
  git -C "$REPO_DIR" cat-file -e "${TARGET_SHA}^{commit}" || die "commit $TARGET_SHA is not in this checkout"
  if [ -n "$(git -C "$REPO_DIR" status --porcelain --untracked-files=no)" ]; then
    die "server checkout has local changes to tracked files. Stop and look."
  fi
fi
export DJANGO_SETTINGS_MODULE="${DJANGO_SETTINGS_MODULE:-config.settings.production}"

# Detached checkout of the old commit. No reset, no clean, no deletes.
step "1: git checkout --detach $TARGET_SHA" "$REPO_DIR" git checkout --detach "$TARGET_SHA"
step "2: pip install -r requirements.txt" "$BACKEND_DIR" "$VENV_DIR/bin/pip" install -r requirements.txt
step "3: collectstatic --noinput" "$BACKEND_DIR" "$PY" manage.py collectstatic --noinput
step "4: npm ci" "$FRONTEND_DIR" npm ci
step "5: npm run build" "$FRONTEND_DIR" npm run build
if [ -n "${FRONTEND_PUBLISH_DIR:-}" ]; then
  step "6: copy frontend/dist to FRONTEND_PUBLISH_DIR" "$FRONTEND_DIR" rsync -a --delete dist/ "$FRONTEND_PUBLISH_DIR"/
else
  log "STEP 6: skipped, FRONTEND_PUBLISH_DIR not set"
fi
step "7: restart $UNIT" "$REPO_DIR" $SUDO systemctl restart "$UNIT"

log "STEP 8: health check"
if [ "$DRY" = 1 ]; then
  log "  dry-run, would poll $HEALTH_URL up to 10 times for status healthy"
else
  ok=0
  for i in 1 2 3 4 5 6 7 8 9 10; do
    if body="$(curl -fsS --max-time 10 "$HEALTH_URL" 2>/dev/null)" && printf '%s' "$body" | grep -Eq '"status": *"healthy"'; then
      log "HEALTH ok (attempt $i)"; ok=1; break
    fi
    log "HEALTH not ready (attempt $i of 10)"; sleep 3
  done
  [ "$ok" = 1 ] || die "health check failed after rollback. Look at: journalctl -u $UNIT, and showmigrations."
fi

step "9: showmigrations (read-only, read it now)" "$BACKEND_DIR" "$PY" manage.py showmigrations
log "=== done. code is at $TARGET_SHA (detached HEAD). Migrations were NOT reversed. ==="
