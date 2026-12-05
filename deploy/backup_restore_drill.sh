#!/usr/bin/env bash
# E-USAM backup restore drill (P09, ADR-P09-003). Run by the OWNER on the host.
#
# What it does:
#   1. Refuses if free disk space is too low.
#   2. Takes a pg_dump from container eusam-db (read-only), or uses the newest dump in a folder.
#   3. Checks the dump is not empty (test -s).
#   4. Starts a THROWAWAY postgres container (no network, no published port) and restores into it.
#   5. Counts rows in a few core tables, restored vs live (SELECT only), and prints RTO and RPO.
#   6. Removes only the container it started (and the dump it took, unless --keep-dump).
# It never writes to the live database and never reads or prints .env.production.
#
# Usage:
#   deploy/backup_restore_drill.sh --dry-run                 # print the plan, run no docker
#   deploy/backup_restore_drill.sh                           # new dump, then restore drill
#   deploy/backup_restore_drill.sh --use-latest /some/dir    # newest *.dump / *.sql.gz style file in dir
#   deploy/backup_restore_drill.sh --keep-dump               # keep the dump this run took
#
# Env names (all optional):
#   DRILL_LIVE_CONTAINER   default eusam-db
#   DRILL_DUMP_DIR         where new dumps go, default $HOME/eusam-drill (created, mode 700)
#   DRILL_IMAGE            default postgres:15-alpine (same as docker-compose.yml, never pulled)
#   DRILL_TABLES           space list, default "users_user courses_course"
#   DRILL_MIN_FREE_MB      free space floor on top of the estimate, default 2048
#   DRILL_RPO_HOURS        default 24, RPO target from ADR-P09-003 (proposal)
#   DRILL_RTO_MINUTES      default 240, RTO target from ADR-P09-003 (proposal)
# Exit codes: 0 pass, 1 drill failed, 2 bad arguments, 3 refused (disk space or live container).
# Limit: only custom-format dumps (pg_dump -Fc) are restored. An existing dump in another
# format fails at the restore step and is reported, not guessed.
set -euo pipefail

DRY=0
KEEP_DUMP=0
USE_LATEST_DIR=""

while [ "$#" -gt 0 ]; do
  case "$1" in
    --dry-run) DRY=1 ;;
    --keep-dump) KEEP_DUMP=1 ;;
    --use-latest)
      shift
      [ "$#" -gt 0 ] || { echo "--use-latest needs a folder" >&2; exit 2; }
      USE_LATEST_DIR="$1"
      ;;
    -h|--help) awk 'NR>1 && /^#/ {print; next} NR>1 {exit}' "$0"; exit 0 ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
  shift
done

LIVE="${DRILL_LIVE_CONTAINER:-eusam-db}"
DUMP_DIR="${DRILL_DUMP_DIR:-$HOME/eusam-drill}"
IMAGE="${DRILL_IMAGE:-postgres:15-alpine}"
TABLES="${DRILL_TABLES:-users_user courses_course}"
MIN_FREE_MB="${DRILL_MIN_FREE_MB:-2048}"
RPO_HOURS="${DRILL_RPO_HOURS:-24}"
RTO_MINUTES="${DRILL_RTO_MINUTES:-240}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
DRILL_NAME="eusam-drill-${STAMP}"
DUMP_FILE=""
DUMP_IS_OURS=0
CONTAINER_STARTED=0
FAILED=0

log() { printf '%s DRILL %s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$*"; }
die() { log "FAIL: $*"; exit 1; }
refuse() { log "REFUSE: $*. Nothing was changed."; exit 3; }

# Table names go into SQL text, so only plain identifiers are allowed.
for t in $TABLES; do
  [[ "$t" =~ ^[a-z_][a-z0-9_]*$ ]] || { echo "bad table name in DRILL_TABLES: $t" >&2; exit 2; }
done
[[ "$LIVE" =~ ^[A-Za-z0-9_.-]+$ ]] || { echo "bad DRILL_LIVE_CONTAINER" >&2; exit 2; }
[[ "$MIN_FREE_MB" =~ ^[0-9]+$ ]] || { echo "DRILL_MIN_FREE_MB must be a number" >&2; exit 2; }

if [ "$DRY" = 1 ]; then
  log "=== DRY RUN. No docker command is run, no file is written. ==="
  log "PLAN 1: check free space in ${DUMP_DIR} and the docker data folder. Need live DB size x 3 + ${MIN_FREE_MB} MB. Refuse if lower."
  if [ -n "$USE_LATEST_DIR" ]; then
    log "PLAN 2: use the newest file in ${USE_LATEST_DIR} (no new dump)."
  else
    log "PLAN 2: docker exec ${LIVE} pg_dump -Fc (read-only) into ${DUMP_DIR}/eusam-drill-<time>.dump, mode 600."
  fi
  log "PLAN 3: test -s on the dump. Empty means FAIL."
  log "PLAN 4: docker run a throwaway container ${DRILL_NAME} from ${IMAGE} (no network, no port). pg_restore into it."
  log "PLAN 5: SELECT count(*) on: ${TABLES}. Restored vs live. FAIL if a table is missing or empty in the restore."
  log "PLAN 6: print RTO (seconds from start to checks done, target ${RTO_MINUTES} min) and RPO (dump age, target ${RPO_HOURS} h)."
  log "PLAN 7: docker rm -f ${DRILL_NAME} only. Remove the dump only if this run took it and --keep-dump is not set."
  log "Live database: SELECT and pg_dump only. No write."
  exit 0
fi

command -v docker >/dev/null 2>&1 || refuse "docker is not on PATH"

cleanup() {
  local rc=$?
  if [ "$CONTAINER_STARTED" = 1 ]; then
    # Only the name this run created. Never the live container.
    case "$DRILL_NAME" in
      eusam-drill-*) docker rm -f "$DRILL_NAME" >/dev/null 2>&1 && log "removed container ${DRILL_NAME}" ;;
    esac
  fi
  if [ "$DUMP_IS_OURS" = 1 ] && [ -n "$DUMP_FILE" ] && [ -f "$DUMP_FILE" ]; then
    if [ "$KEEP_DUMP" = 1 ]; then
      log "kept dump ${DUMP_FILE} (--keep-dump)"
    else
      rm -f -- "$DUMP_FILE" && log "removed dump ${DUMP_FILE} (taken by this run)"
    fi
  fi
  exit "$rc"
}
trap cleanup EXIT

START=$SECONDS
log "=== start ==="

# Live container must be running. Names the live container only for reads.
RUNNING="$(docker inspect -f '{{.State.Running}}' "$LIVE" 2>/dev/null || true)"
[ "$RUNNING" = "true" ] || refuse "container ${LIVE} is not running"

# Step 1: disk space.
LIVE_BYTES="$(docker exec "$LIVE" sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -At -c "select pg_database_size(current_database())"' 2>/dev/null || true)"
[[ "$LIVE_BYTES" =~ ^[0-9]+$ ]] || refuse "could not read the live database size"
NEED_MB=$(( (LIVE_BYTES * 3) / 1048576 + MIN_FREE_MB ))
mkdir -p -m 700 "$DUMP_DIR"
check_free() {
  local path="$1" free_mb
  free_mb="$(df -Pk "$path" | awk 'NR==2 {print int($4/1024)}')"
  log "free space at ${path}: ${free_mb} MB, need ${NEED_MB} MB"
  [ "$free_mb" -ge "$NEED_MB" ] || refuse "not enough free space at ${path} (${free_mb} MB < ${NEED_MB} MB). Free space first"
}
check_free "$DUMP_DIR"
DOCKER_ROOT="$(docker info -f '{{.DockerRootDir}}' 2>/dev/null || true)"
if [ -n "$DOCKER_ROOT" ] && [ -d "$DOCKER_ROOT" ]; then check_free "$DOCKER_ROOT"; fi

# Step 2 and 3: dump.
if [ -n "$USE_LATEST_DIR" ]; then
  [ -d "$USE_LATEST_DIR" ] || die "not a folder: ${USE_LATEST_DIR}"
  DUMP_FILE="$(ls -1t "$USE_LATEST_DIR" 2>/dev/null | head -n 1 || true)"
  [ -n "$DUMP_FILE" ] || die "no file in ${USE_LATEST_DIR}"
  DUMP_FILE="${USE_LATEST_DIR%/}/${DUMP_FILE}"
  [ -f "$DUMP_FILE" ] || die "newest entry is not a file: ${DUMP_FILE}"
  log "using existing dump ${DUMP_FILE}"
else
  DUMP_FILE="${DUMP_DIR}/eusam-drill-${STAMP}.dump"
  DUMP_IS_OURS=1
  log "taking pg_dump from ${LIVE} (read-only)"
  ( umask 077; docker exec "$LIVE" sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc' > "$DUMP_FILE" ) \
    || die "pg_dump failed"
fi
test -s "$DUMP_FILE" || die "dump is empty or missing: ${DUMP_FILE}"
DUMP_BYTES="$(stat -c %s "$DUMP_FILE")"
DUMP_MTIME="$(stat -c %Y "$DUMP_FILE")"
log "dump ok: ${DUMP_BYTES} bytes"

# Step 4: throwaway container. No network, no published port, trust auth inside it only.
log "starting throwaway container ${DRILL_NAME}"
docker run -d --pull=never --name "$DRILL_NAME" --network none \
  -e POSTGRES_HOST_AUTH_METHOD=trust -e POSTGRES_DB=drill "$IMAGE" >/dev/null \
  || die "could not start the throwaway container (is ${IMAGE} on this host?)"
CONTAINER_STARTED=1
READY=0
for i in $(seq 1 30); do
  if docker exec "$DRILL_NAME" pg_isready -U postgres -d drill >/dev/null 2>&1; then READY=1; break; fi
  sleep 2
done
[ "$READY" = 1 ] || die "throwaway database did not become ready in 60 s"

log "restoring into ${DRILL_NAME} (not into ${LIVE})"
RESTORE_START=$SECONDS
docker exec -i "$DRILL_NAME" pg_restore -U postgres -d drill --no-owner --no-privileges --exit-on-error < "$DUMP_FILE" \
  || die "pg_restore failed. See the runbook, section On failure"
log "restore took $(( SECONDS - RESTORE_START )) s"

# Step 5: row counts. Live side is SELECT only.
log "row counts (table: restored / live)"
for t in $TABLES; do
  R="$(docker exec "$DRILL_NAME" psql -U postgres -d drill -At -c "select count(*) from public.${t}" 2>/dev/null || true)"
  L="$(docker exec "$LIVE" sh -c "psql -U \"\$POSTGRES_USER\" -d \"\$POSTGRES_DB\" -At -c 'select count(*) from public.${t}'" 2>/dev/null || true)"
  if ! [[ "$R" =~ ^[0-9]+$ ]]; then
    log "  ${t}: MISSING in restore  <-- FAIL"; FAILED=1; continue
  fi
  if [ "$R" = "0" ]; then
    log "  ${t}: ${R} / ${L:-?}  <-- FAIL (restored table is empty)"; FAILED=1; continue
  fi
  if [[ "$L" =~ ^[0-9]+$ ]] && [ "$R" -gt "$L" ]; then
    log "  ${t}: ${R} / ${L}  <-- FAIL (restore has more rows than live)"; FAILED=1; continue
  fi
  log "  ${t}: ${R} / ${L:-?}  ok (live may be higher: rows added after the dump)"
done

# Step 6: RTO and RPO.
NOW="$(date +%s)"
AGE_S=$(( NOW - DUMP_MTIME ))
RTO_S=$(( SECONDS - START ))
log "RPO (dump age): ${AGE_S} s = $(( AGE_S / 3600 )) h. Target ${RPO_HOURS} h."
log "RTO (this drill, start to counts): ${RTO_S} s = $(( RTO_S / 60 )) min. Target ${RTO_MINUTES} min."
[ "$AGE_S" -le $(( RPO_HOURS * 3600 )) ] || { log "RPO over target"; FAILED=1; }
[ "$RTO_S" -le $(( RTO_MINUTES * 60 )) ] || { log "RTO over target"; FAILED=1; }

if [ "$FAILED" = 0 ]; then
  log "=== PASS. Record the result with the restore-test form in the admin backup page. ==="
  exit 0
fi
log "=== FAIL. See docs/ops/BACKUP_RESTORE_DRILL.md, section On failure. ==="
exit 1
