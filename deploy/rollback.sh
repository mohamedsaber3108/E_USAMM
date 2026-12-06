#!/usr/bin/env bash
# E-USAM backend rollback (T-22 slice 1). CODE ONLY. systemd + gunicorn model.
#
# Usage:
#   DEPLOY_EXPECTED_HOST=<name> deploy/rollback.sh <40-char SHA>            # dry-run (default)
#   DEPLOY_EXPECTED_HOST=<name> deploy/rollback.sh <40-char SHA> --apply
#
# Env names: DEPLOY_EXPECTED_HOST (required), DEPLOY_REPO_DIR,
# DEPLOY_BACKEND_UNIT, DEPLOY_WORKER_UNIT (default eusam-rq-worker, restarted only if installed), DEPLOY_LOG (lock file is DEPLOY_LOG + .lock, shared with deploy.sh),
# HEALTH_URL, FRONTEND_PUBLISH_DIR (absolute existing directory, not /; copied without delete).
# The backend reads its own .env. This script does not load any env file.
# Apply mode needs: passwordless sudo for the restart (or root), a writable log file.
# Exit codes: 0 ok, 1 refused or failed, 2 bad arguments, 3 dry-run says it WOULD refuse.
#
# After a rollback the checkout is a detached HEAD. deploy.sh refuses until you run:
#   git -C <repo> checkout main
# WARNING: migrations are NOT reversed. Old code may fail on new columns or tables.
# Check with: uv run --no-sync python manage.py showmigrations
# Reverse a migration by hand only after reading the plan and having a fresh dump.
set -Eeuo pipefail

APPLY=0
FORCE_DRY=0
TARGET_SHA=""

usage() {
  awk 'NR>1 && /^#/ {print; next} NR>1 {exit}' "$0"
}

for arg in "$@"; do
  case "$arg" in
    --apply) APPLY=1 ;;
    --dry-run) FORCE_DRY=1 ;;
    -h|--help) usage; exit 0 ;;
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
# manage.py runs through uv, as in the image (plain python lacks the deps there).
MANAGE=(uv run --no-sync python manage.py)
UNIT="${DEPLOY_BACKEND_UNIT:-eusam-backend}"
WORKER_UNIT="${DEPLOY_WORKER_UNIT:-eusam-rq-worker}"
LOG_FILE="${DEPLOY_LOG:-$HOME/eusam-deploy.log}"
LOCK_FILE="${LOG_FILE}.lock"
HEALTH_URL="${HEALTH_URL:-http://127.0.0.1:8002/api/v1/health/}"
SUDO=""
if [ "$(id -u)" != "0" ]; then SUDO="sudo"; fi

# Apply mode, before anything else: the log must be writable, and only one run at a time.
if [ "$DRY" = 0 ]; then
  if ! ( : >>"$LOG_FILE" ) 2>/dev/null; then
    echo "REFUSE: log file is not writable: $LOG_FILE (set DEPLOY_LOG). Nothing was changed." >&2
    exit 1
  fi
  if ! command -v flock >/dev/null 2>&1; then
    echo "REFUSE: flock is not installed. Nothing was changed." >&2
    exit 1
  fi
  if ! ( : >>"$LOCK_FILE" ) 2>/dev/null; then
    echo "REFUSE: lock file is not writable: $LOCK_FILE. Nothing was changed." >&2
    exit 1
  fi
  exec 9>>"$LOCK_FILE"
  if ! flock -n 9; then
    echo "REFUSE: another deploy or rollback is running (lock $LOCK_FILE). Nothing was changed." >&2
    exit 1
  fi
fi

log() {
  local line
  line="$(date -u +%Y-%m-%dT%H:%M:%SZ) ROLLBACK $*"
  if [ "$DRY" = 1 ]; then printf '%s\n' "$line"; else printf '%s\n' "$line" | tee -a "$LOG_FILE"; fi
}
die() { log "REFUSE/ERROR: $*"; exit 1; }

# refuse "msg": apply mode stops with exit 1. Dry-run prints WOULD REFUSE and exits 3.
refuse() {
  if [ "$DRY" = 1 ]; then
    log "WOULD REFUSE: $*"
    exit 3
  fi
  die "$*"
}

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

# Prints a reason and returns 1 when FRONTEND_PUBLISH_DIR is set but unsafe.
check_publish_dir() {
  local d="${FRONTEND_PUBLISH_DIR:-}"
  if [ -z "$d" ]; then return 0; fi
  case "$d" in
    /*) ;;
    *) echo "FRONTEND_PUBLISH_DIR must be an absolute path"; return 1 ;;
  esac
  if [ ! -d "$d" ]; then echo "FRONTEND_PUBLISH_DIR is not an existing directory"; return 1; fi
  if [ "$(cd "$d" && pwd -P)" = "/" ]; then echo "FRONTEND_PUBLISH_DIR must not be /"; return 1; fi
  return 0
}

worker_unit_installed() {
  local listed
  listed="$(systemctl list-unit-files "${WORKER_UNIT}.service" --no-legend 2>/dev/null || true)"
  printf '%s\n' "$listed" | grep -q "^${WORKER_UNIT}\.service"
}

check_health() {
  # The regex allows zero or more spaces: DRF output is compact, like {"status":"healthy",...}.
  local i body
  for i in 1 2 3 4 5 6 7 8 9 10; do
    if body="$(curl -fsS --max-time 10 "$HEALTH_URL" 2>/dev/null)" && printf '%s' "$body" | grep -Eq '"status": *"healthy"'; then
      log "HEALTH ok (attempt $i)"
      return 0
    fi
    log "HEALTH not ready (attempt $i of 10)"
    sleep 3
  done
  return 1
}

log "=== start. mode=$([ "$DRY" = 1 ] && echo dry-run || echo APPLY) target=${TARGET_SHA:-none} ==="
log "WARNING: code only. Migrations are NOT reversed. Run showmigrations and read the result."

[[ "$TARGET_SHA" =~ ^[0-9a-f]{40}$ ]] || die "arg 1 must be a full 40-character SHA"
[ -n "${DEPLOY_EXPECTED_HOST:-}" ] || die "DEPLOY_EXPECTED_HOST is not set"
CURRENT_HOST="$(hostname)"
if [ "$CURRENT_HOST" != "$DEPLOY_EXPECTED_HOST" ]; then
  refuse "host is '$CURRENT_HOST', expected '$DEPLOY_EXPECTED_HOST'"
fi
log "host name ok ($CURRENT_HOST)"

if ! PUBLISH_MSG="$(check_publish_dir)"; then
  refuse "$PUBLISH_MSG"
fi

# Apply-only preflight. Nothing has changed yet if any of these refuse.
if [ "$DRY" = 0 ]; then
  command -v uv >/dev/null 2>&1 || die "uv not found on PATH. Nothing was changed."
  if [ -n "$SUDO" ]; then
    $SUDO -n -l systemctl restart "$UNIT" >/dev/null 2>&1 \
      || die "passwordless sudo for 'systemctl restart $UNIT' is not available. Fix sudoers or run as root. Nothing was changed."
  fi
  log "current HEAD: $(git -C "$REPO_DIR" rev-parse HEAD)"
  git -C "$REPO_DIR" cat-file -e "${TARGET_SHA}^{commit}" || die "commit $TARGET_SHA is not in this checkout"
  if [ -n "$(git -C "$REPO_DIR" status --porcelain --untracked-files=no)" ]; then
    die "server checkout has local changes to tracked files. Stop and look."
  fi
fi
export DJANGO_SETTINGS_MODULE="${DJANGO_SETTINGS_MODULE:-config.settings.production}"

# Detached checkout of the old commit. No reset, no clean, no deletes.
step "1: git checkout --detach $TARGET_SHA" "$REPO_DIR" git checkout --detach "$TARGET_SHA"
if [ "$DRY" = 1 ]; then
  log "STEP 1b: dry-run, would write the target SHA to $BACKEND_DIR/.git_sha (mode 0644)"
else
  # Health reads this file, so it must show the rollback target, not the failed deploy.
  printf '%s\n' "$TARGET_SHA" > "$BACKEND_DIR/.git_sha"
  chmod 0644 "$BACKEND_DIR/.git_sha"  # the service user must be able to read it, whatever the umask
  log "STEP 1b: wrote $BACKEND_DIR/.git_sha (mode 0644)"
fi
step "2: uv sync --no-dev (as in the Dockerfile)" "$BACKEND_DIR" uv sync --no-dev
step "3: collectstatic --noinput" "$BACKEND_DIR" "${MANAGE[@]}" collectstatic --noinput
step "4: npm ci" "$FRONTEND_DIR" npm ci
step "5: npm run build" "$FRONTEND_DIR" npm run build
if [ -n "${FRONTEND_PUBLISH_DIR:-}" ]; then
  # No --delete: files already in the target are never removed by this script.
  step "6: copy frontend/dist to FRONTEND_PUBLISH_DIR (no delete)" "$FRONTEND_DIR" rsync -a dist/ "$FRONTEND_PUBLISH_DIR"/
else
  log "STEP 6: skipped, FRONTEND_PUBLISH_DIR not set"
fi
step "7: restart $UNIT" "$REPO_DIR" $SUDO systemctl restart "$UNIT"

# Restart the RQ worker too, only when its unit is installed (P12 T10).
if [ "$DRY" = 1 ]; then
  log "STEP 7b: dry-run, would restart $WORKER_UNIT if systemctl list-unit-files shows it, else print 'worker unit not installed, skipped'"
elif worker_unit_installed; then
  step "7b: restart $WORKER_UNIT" "$REPO_DIR" $SUDO systemctl restart "$WORKER_UNIT"
else
  log "STEP 7b: worker unit not installed, skipped ($WORKER_UNIT)"
fi

log "STEP 8: health check"
if [ "$DRY" = 1 ]; then
  log "  dry-run, would poll $HEALTH_URL up to 10 times for status healthy"
else
  check_health || die "health check failed after rollback. Look at: journalctl -u $UNIT, and showmigrations."
fi

step "9: showmigrations (read-only, read it now)" "$BACKEND_DIR" "${MANAGE[@]}" showmigrations
log "=== done. code is at $TARGET_SHA (detached HEAD). Migrations were NOT reversed. ==="
log "NEXT: before the next deploy run: git -C $REPO_DIR checkout main  (deploy.sh refuses on a detached HEAD)."
