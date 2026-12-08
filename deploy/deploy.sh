#!/usr/bin/env bash
# E-USAM backend deploy (T-22 slice 1). systemd + gunicorn model only.
#
# Usage:
#   DEPLOY_EXPECTED_HOST=<name> deploy/deploy.sh <40-char origin/main SHA>            # dry-run (default)
#   DEPLOY_EXPECTED_HOST=<name> deploy/deploy.sh <40-char origin/main SHA> --apply    # real run
#
# Env names (values are never printed):
#   DEPLOY_EXPECTED_HOST  required. Must equal `hostname`, else refuse.
#   BACKUP_MAX_AGE_DAYS   default 2. Newest ok backup record must be this young.
#   DEPLOY_REPO_DIR       default: parent of this script's folder.
#   (manage.py runs as `uv run --no-sync python manage.py`; uv must be on PATH)
#   DEPLOY_BACKEND_UNIT   default eusam-backend. Only this unit is restarted.
#   DEPLOY_WORKER_UNIT    default eusam-rq-worker. Restarted after the backend, only if
#                         `systemctl list-unit-files` shows it. Else: "worker unit not installed, skipped".
#   DEPLOY_MODE           optional. "staging" turns on the staging guard (see docs/runbooks/staging.md):
#                         needs DEPLOY_PRODUCTION_HOST, STAGING_DB_NAME, a non-production DEPLOY_BACKEND_UNIT.
#   DEPLOY_LOG            default $HOME/eusam-deploy.log (the lock file is DEPLOY_LOG + .lock)
#   HEALTH_URL            default http://127.0.0.1:8002/api/v1/health/
#   SMOKE_URL             optional. Arabic page URL for the RTL check. Skipped if empty.
#   FRONTEND_PUBLISH_DIR  optional. Absolute path of an existing directory (not /).
#                         If set, frontend/dist is copied there after the build (no delete).
#
# The backend reads its own .env. This script does not load any env file.
# Apply mode needs: branch main checked out, passwordless sudo for the restart (or root),
# a writable log file. Only one --apply run at a time (flock).
# Exit codes: 0 ok, 1 refused or failed, 2 bad arguments, 3 dry-run says it WOULD refuse.
# Never auto-rolls back. Migrations are never reversed by this script.
set -Eeuo pipefail

DRY=1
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
BACKUP_MAX_AGE_DAYS="${BACKUP_MAX_AGE_DAYS:-2}"
SUDO=""
if [ "$(id -u)" != "0" ]; then SUDO="sudo"; fi

ROLLBACK_ARMED=0
PREV_SHA=""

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
  line="$(date -u +%Y-%m-%dT%H:%M:%SZ) $*"
  if [ "$DRY" = 1 ]; then
    printf '%s\n' "$line"
  else
    printf '%s\n' "$line" | tee -a "$LOG_FILE"
  fi
}

die() {
  log "REFUSE/ERROR: $*"
  exit 1
}

# refuse "msg": apply mode stops with exit 1. Dry-run prints WOULD REFUSE and exits 3.
refuse() {
  if [ "$DRY" = 1 ]; then
    log "WOULD REFUSE: $*"
    exit 3
  fi
  die "$*"
}

print_rollback() {
  log "FAILED after the code changed. Code is NOT rolled back automatically."
  log "Migrations are NOT reversed. Check: ($BACKEND_DIR) uv run --no-sync python manage.py showmigrations"
  if [ -z "$PREV_SHA" ]; then
    log "No rollback SHA was recorded. Find the old commit with: git -C $REPO_DIR reflog"
    return 0
  fi
  log "To put the old code back, run exactly:"
  log "  DEPLOY_EXPECTED_HOST=${DEPLOY_EXPECTED_HOST:-<host>} $REPO_DIR/deploy/rollback.sh $PREV_SHA --apply"
}

on_exit() {
  local rc=$?
  if [ "$rc" -ne 0 ] && [ "$ROLLBACK_ARMED" = 1 ]; then
    print_rollback
  fi
  if [ "$rc" -ne 0 ]; then log "DEPLOY EXIT CODE $rc"; fi
}
trap on_exit EXIT

# step "label" dir cmd...   -> logs, and runs the command only in apply mode.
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

BACKUP_CHECK_PY=$(cat <<'PY'
import os, sys
from django.utils import timezone
from api.admin_ai.models import BackupRecord
mx = float(os.environ["BACKUP_MAX_AGE_DAYS"])
r = BackupRecord.objects.filter(kind="backup", ok=True).order_by("-happened_at").first()
if r is None:
    print("no ok backup record found")
    sys.exit(1)
age = (timezone.now() - r.happened_at).total_seconds() / 86400.0
print("newest ok backup record: %.1f days old (max %s)" % (age, mx))
sys.exit(0 if 0 <= age <= mx else 1)  # a future date is refused
PY
)

worker_unit_installed() {
  local listed
  listed="$(systemctl list-unit-files "${WORKER_UNIT}.service" --no-legend 2>/dev/null || true)"
  printf '%s\n' "$listed" | grep -q "^${WORKER_UNIT}\.service"
}

check_health() {
  # The health "commit" field is the first 7 characters of backend/.git_sha (written in step d3).
  # The regex allows zero or more spaces: DRF output is compact, like {"status":"healthy",...}.
  local i body commit want="${TARGET_SHA:0:7}"
  for i in 1 2 3 4 5 6 7 8 9 10; do
    if body="$(curl -fsS --max-time 10 "$HEALTH_URL" 2>/dev/null)" && printf '%s' "$body" | grep -Eq '"status": *"healthy"'; then
      commit="$(printf '%s' "$body" | sed -nE 's/.*"commit": *"([^"]*)".*/\1/p')"
      if [ "$commit" = "$want" ]; then
        log "HEALTH ok at $HEALTH_URL (attempt $i). commit $commit matches the target."
        return 0
      fi
      log "HEALTH healthy but commit is '${commit:-missing}', expected $want (attempt $i of 10)"
    else
      log "HEALTH not ready (attempt $i of 10)"
    fi
    sleep 3
  done
  return 1
}

smoke_check() {
  if [ -z "${SMOKE_URL:-}" ]; then
    log "SMOKE: skipped, SMOKE_URL not set"
    return 0
  fi
  log "STEP: Arabic smoke check on SMOKE_URL"
  if [ "$DRY" = 1 ]; then
    log "  dry-run, would curl SMOKE_URL and look for lang=\"ar\" and dir=\"rtl\" on the html tag"
    return 0
  fi
  local html
  html="$(curl -fsSL --max-time 15 "$SMOKE_URL")" || return 1
  printf '%s' "$html" | grep -Eq '<html[^>]* lang="ar"' || { log "SMOKE fail: lang=\"ar\" missing"; return 1; }
  printf '%s' "$html" | grep -Eq '<html[^>]* dir="rtl"' || { log "SMOKE fail: dir=\"rtl\" missing"; return 1; }
  log "SMOKE ok: lang=\"ar\" and dir=\"rtl\" found"
}

log "=== deploy start. mode=$([ "$DRY" = 1 ] && echo dry-run || echo APPLY) target=${TARGET_SHA:-none} repo=$REPO_DIR ==="

# Input check
if ! [[ "$TARGET_SHA" =~ ^[0-9a-f]{40}$ ]]; then
  die "arg 1 must be the full 40-character origin/main SHA"
fi

# (a) host-name check. Read-only, so it also runs in dry-run.
[ -n "${DEPLOY_EXPECTED_HOST:-}" ] || die "DEPLOY_EXPECTED_HOST is not set"
CURRENT_HOST="$(hostname)"
if [ "$CURRENT_HOST" != "$DEPLOY_EXPECTED_HOST" ]; then
  refuse "host is '$CURRENT_HOST', expected '$DEPLOY_EXPECTED_HOST'"
fi
log "STEP a: host name ok ($CURRENT_HOST)"

# (a2s) staging guard. Only when DEPLOY_MODE=staging. Refuses any production name.
# Needs: DEPLOY_PRODUCTION_HOST (the production host name), STAGING_DB_NAME (not eusam_db),
# DEPLOY_BACKEND_UNIT (not eusam-backend). FRONTEND_PUBLISH_DIR must not be /var/www/eusam.
# The backup-record check (step b) is skipped in staging: its database is a copy.
STAGING=0
if [ "${DEPLOY_MODE:-}" = "staging" ]; then
  STAGING=1
  [ -n "${DEPLOY_PRODUCTION_HOST:-}" ] || die "staging mode needs DEPLOY_PRODUCTION_HOST (the production host name, to refuse it)"
  [ "$CURRENT_HOST" != "$DEPLOY_PRODUCTION_HOST" ] || refuse "staging mode on the production host '$CURRENT_HOST'"
  [ "$DEPLOY_EXPECTED_HOST" != "$DEPLOY_PRODUCTION_HOST" ] || refuse "DEPLOY_EXPECTED_HOST is the production host in staging mode"
  [ -n "${STAGING_DB_NAME:-}" ] || refuse "staging mode needs STAGING_DB_NAME"
  case "$STAGING_DB_NAME" in
    eusam_db|eusam|eusam_prod|eusam_production|"${PRODUCTION_DB_NAME:-eusam_db}")
      refuse "STAGING_DB_NAME '$STAGING_DB_NAME' is a production database name" ;;
    *staging*|*stg*) ;;
    *) refuse "STAGING_DB_NAME '$STAGING_DB_NAME' must contain 'staging' or 'stg'" ;;
  esac
  [ "${DEPLOY_BACKEND_UNIT:-eusam-backend}" != "eusam-backend" ] || refuse "staging mode needs DEPLOY_BACKEND_UNIT set to a staging unit, not eusam-backend"
  [ "${FRONTEND_PUBLISH_DIR:-}" != "/var/www/eusam" ] || refuse "FRONTEND_PUBLISH_DIR is the production web root"
  log "STEP a2s: staging guard ok (db=$STAGING_DB_NAME unit=$UNIT)"
fi

# Publish dir check (read-only, runs in dry-run too).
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
  if [ "$(git -C "$REPO_DIR" symbolic-ref -q HEAD || true)" != "refs/heads/main" ]; then
    die "the checkout is not on branch main (detached HEAD after a rollback?). Run: git -C $REPO_DIR checkout main  and try again. Nothing was changed."
  fi
  log "STEP a2: preflight ok (log writable, lock held, sudo, branch main, uv)"
fi
export DJANGO_SETTINGS_MODULE="${DJANGO_SETTINGS_MODULE:-config.settings.production}"
export BACKUP_MAX_AGE_DAYS

# (b) backup check. Reads BackupRecord (same data as /api/v1/admin/backup-status/).
# Limit: records are typed by a superuser; this does not prove a backup file exists.
log "STEP b: backup check (max age ${BACKUP_MAX_AGE_DAYS} days)"
if [ "$STAGING" = 1 ]; then
  log "  skipped in staging mode (database is a copy)"
elif [ "$DRY" = 1 ]; then
  log "  dry-run, would run manage.py shell and read the newest ok BackupRecord of kind backup"
else
  if ! (cd "$BACKEND_DIR" && "${MANAGE[@]}" shell -c "$BACKUP_CHECK_PY"); then
    die "backup record missing or older than ${BACKUP_MAX_AGE_DAYS} days. Take a backup and record it first."
  fi
fi

# (c) record the current SHA for rollback
if [ "$DRY" = 1 ]; then
  log "STEP c: dry-run, would record current SHA with git rev-parse HEAD"
  PREV_SHA="<current-sha>"
else
  PREV_SHA="$(git -C "$REPO_DIR" rev-parse HEAD)"
  log "STEP c: rollback SHA = $PREV_SHA"
fi

# (d) fetch, then fast-forward to the exact SHA
step "d1: git fetch origin main" "$REPO_DIR" git fetch origin main
if [ "$DRY" = 0 ]; then
  REMOTE_SHA="$(git -C "$REPO_DIR" rev-parse origin/main)"
  [ "$REMOTE_SHA" = "$TARGET_SHA" ] || die "origin/main is $REMOTE_SHA, not the requested $TARGET_SHA"
  if [ -n "$(git -C "$REPO_DIR" status --porcelain --untracked-files=no)" ]; then
    die "server checkout has local changes to tracked files. Stop and look. Nothing was changed."
  fi
  git -C "$REPO_DIR" merge-base --is-ancestor HEAD "$TARGET_SHA" \
    || die "HEAD is not an ancestor of $TARGET_SHA, so this is not a fast-forward"
  ROLLBACK_ARMED=1
  git -C "$REPO_DIR" merge --ff-only "$TARGET_SHA"
  [ "$(git -C "$REPO_DIR" rev-parse HEAD)" = "$TARGET_SHA" ] || die "HEAD is not $TARGET_SHA after merge"
  log "STEP d2: fast-forwarded to $TARGET_SHA"
  # d3: the health endpoint reads this file (untracked, in .gitignore) to show the commit.
  printf '%s\n' "$TARGET_SHA" > "$BACKEND_DIR/.git_sha"
  chmod 0644 "$BACKEND_DIR/.git_sha"  # the service user must be able to read it, whatever the umask
  log "STEP d3: wrote $BACKEND_DIR/.git_sha (mode 0644)"
else
  log "STEP d2: dry-run, would check origin/main == target, clean tree, ancestor, then git merge --ff-only"
  log "STEP d3: dry-run, would write the target SHA to $BACKEND_DIR/.git_sha"
fi

# (f, then e) Frontend build first, so a build failure stops the run before the database migrates.
step "f1: npm ci" "$FRONTEND_DIR" npm ci
step "f2: npm run build" "$FRONTEND_DIR" npm run build

# (e) backend dependencies, migrate, static files
step "e1: uv sync --no-dev (as in the Dockerfile)" "$BACKEND_DIR" uv sync --no-dev
step "e2: migrate --noinput (forward only)" "$BACKEND_DIR" "${MANAGE[@]}" migrate --noinput
step "e3: collectstatic --noinput" "$BACKEND_DIR" "${MANAGE[@]}" collectstatic --noinput

# (f3) publish the frontend build
if [ -n "${FRONTEND_PUBLISH_DIR:-}" ]; then
  # No --delete: files already in the target are never removed by this script.
  step "f3: copy frontend/dist to FRONTEND_PUBLISH_DIR (no delete)" "$FRONTEND_DIR" rsync -a dist/ "$FRONTEND_PUBLISH_DIR"/
else
  log "STEP f3: skipped, FRONTEND_PUBLISH_DIR not set (build output stays in frontend/dist)"
fi

# (g) restart the backend unit only
step "g: restart $UNIT" "$REPO_DIR" $SUDO systemctl restart "$UNIT"

# (g2) restart the RQ worker too, only when its unit is installed (P12 T10).
if [ "$DRY" = 1 ]; then
  log "STEP g2: dry-run, would restart $WORKER_UNIT if systemctl list-unit-files shows it, else print 'worker unit not installed, skipped'"
elif worker_unit_installed; then
  step "g2: restart $WORKER_UNIT" "$REPO_DIR" $SUDO systemctl restart "$WORKER_UNIT"
else
  log "STEP g2: worker unit not installed, skipped ($WORKER_UNIT)"
fi

# (h) health and smoke
log "STEP h: health check"
if [ "$DRY" = 1 ]; then
  log "  dry-run, would poll $HEALTH_URL up to 10 times for status healthy and commit ${TARGET_SHA:0:7} (first 7 of target)"
else
  check_health || die "health check failed"
fi
if [ "$DRY" = 0 ]; then
  smoke_check || die "Arabic smoke check failed"
else
  smoke_check
fi

ROLLBACK_ARMED=0
log "=== deploy done. target=$TARGET_SHA previous=$PREV_SHA ==="
