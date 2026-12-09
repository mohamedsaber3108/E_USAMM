#!/usr/bin/env bash
# Restore drill for ONE GIVEN dump (P09-S2-T15, ADR-P09-003). Owner-run on the host.
#
# Restores a custom-format dump (pg_dump -Fc) into a THROWAWAY postgres container with no network
# and no published port, then compares row counts. It never connects to the live database.
# It refuses any container or database name that looks like production.
#
# Usage:
#   deploy/restore_drill_dump.sh --dump /path/to/file.dump [--tables "users_user courses_course"] [--expect /path/counts.txt] [--dry-run]
#
# --expect file: one line per table, "table=N". Restored count must equal N. Without it, a missing
#   or empty table is a FAIL and any other count is reported only.
# Env names (optional): DRILL_IMAGE (default postgres:15-alpine, never pulled), DRILL_DB (default
#   drill_restore, must start with drill_), DRILL_TABLES, DRILL_MIN_FREE_MB (default 2048).
# Output: SUMMARY|... lines. Last line is SUMMARY|RESULT=PASS or SUMMARY|RESULT=FAIL (reason).
# Exit codes: 0 pass, 1 fail, 2 bad arguments, 3 refused.
# Undo: the script removes only the container it started (name starts with eusam-drill-).
# If it was killed, list leftovers with: docker ps -a --filter name=eusam-drill-
set -uo pipefail

DUMP=""; EXPECT=""; DRY=0
TABLES="${DRILL_TABLES:-users_user courses_course}"
IMAGE="${DRILL_IMAGE:-postgres:15-alpine}"
DB="${DRILL_DB:-drill_restore}"
MIN_FREE_MB="${DRILL_MIN_FREE_MB:-2048}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
NAME="eusam-drill-${STAMP}-$$"
STARTED=0
RES=()

say() { printf '%s\n' "$*"; }
res() { RES+=("$1|$2"); say "[$1] $2"; }
summary() {
  say ""
  say "================= SUMMARY ================="
  say "SUMMARY|dump=${DUMP:-none}"
  say "SUMMARY|container=${NAME}"
  local l
  for l in "${RES[@]:-}"; do [ -n "$l" ] && say "SUMMARY|$l"; done
  say "SUMMARY|RESULT=$1"
}
refuse() { res REFUSE "$1"; summary "REFUSED ($1). Nothing was changed."; exit 3; }
fail() { res FAIL "$1"; summary "FAIL ($1)"; exit 1; }
cleanup() {
  local rc=$?
  if [ "$STARTED" = 1 ]; then
    case "$NAME" in eusam-drill-*) docker rm -f "$NAME" >/dev/null 2>&1 && say "removed container $NAME" ;; esac
  fi
  exit "$rc"
}
trap cleanup EXIT

while [ "$#" -gt 0 ]; do
  case "$1" in
    --dump) shift; [ "$#" -gt 0 ] || { echo "--dump needs a file" >&2; exit 2; }; DUMP="$1" ;;
    --tables) shift; [ "$#" -gt 0 ] || { echo "--tables needs a list" >&2; exit 2; }; TABLES="$1" ;;
    --expect) shift; [ "$#" -gt 0 ] || { echo "--expect needs a file" >&2; exit 2; }; EXPECT="$1" ;;
    --dry-run) DRY=1 ;;
    -h|--help) awk 'NR>1 && /^#/ {print; next} NR>1 {exit}' "$0"; trap - EXIT; exit 0 ;;
    *) echo "unknown argument: $1" >&2; trap - EXIT; exit 2 ;;
  esac
  shift
done
[ -n "$DUMP" ] || { echo "--dump is required" >&2; trap - EXIT; exit 2; }
for t in $TABLES; do
  [[ "$t" =~ ^[a-z_][a-z0-9_]*$ ]] || { echo "bad table name: $t" >&2; trap - EXIT; exit 2; }
done
[[ "$MIN_FREE_MB" =~ ^[0-9]+$ ]] || { echo "DRILL_MIN_FREE_MB must be a number" >&2; trap - EXIT; exit 2; }
[[ "$IMAGE" =~ ^[A-Za-z0-9_./:-]+$ ]] || { echo "bad DRILL_IMAGE" >&2; trap - EXIT; exit 2; }

# Production-name guard: the target database must be a drill name and must not look like production.
[[ "$DB" =~ ^drill_[a-z0-9_]+$ ]] || refuse "database name '$DB' must start with drill_"
case "$DB $NAME" in
  *prod*|*live*|*eusam_db*|*eusam-db*) refuse "name '$DB' looks like production" ;;
esac

if [ "$DRY" = 1 ]; then
  say "=== DRY RUN. No docker command, no file write. ==="
  say "PLAN 1: test -s ${DUMP}; check free disk (dump size x 3 + ${MIN_FREE_MB} MB)."
  say "PLAN 2: docker run throwaway ${NAME} from ${IMAGE}, --network none, db ${DB}."
  say "PLAN 3: pg_restore -l, then pg_restore into ${DB} inside the throwaway container only."
  say "PLAN 4: count rows of: ${TABLES}${EXPECT:+ and compare with ${EXPECT}}."
  say "PLAN 5: remove container ${NAME}."
  trap - EXIT
  exit 0
fi

command -v docker >/dev/null 2>&1 || refuse "docker is not on PATH"
[ -f "$DUMP" ] || fail "dump file not found: $DUMP"
[ -s "$DUMP" ] || fail "dump file is empty: $DUMP"
res PASS "dump present ($(stat -c %s "$DUMP") bytes)"

if [ -n "$EXPECT" ]; then
  [ -f "$EXPECT" ] || fail "expect file not found: $EXPECT"
  while IFS= read -r line; do
    [ -z "$line" ] && continue
    [[ "$line" =~ ^[a-z_][a-z0-9_]*=[0-9]+$ ]] || { echo "bad line in expect file" >&2; trap - EXIT; exit 2; }
  done < "$EXPECT"
fi

DUMP_MB=$(( $(stat -c %s "$DUMP") / 1048576 ))
NEED=$(( DUMP_MB * 3 + MIN_FREE_MB ))
FREE="$(df -Pk "$(dirname "$DUMP")" | awk 'NR==2 {print int($4/1024)}')"
[ "${FREE:-0}" -ge "$NEED" ] || refuse "free disk ${FREE:-0} MB is under the ${NEED} MB needed"
res PASS "free disk ${FREE} MB, need ${NEED} MB"

START=$SECONDS
docker run -d --pull=never --name "$NAME" --network none \
  -e POSTGRES_HOST_AUTH_METHOD=trust -e "POSTGRES_DB=$DB" "$IMAGE" >/dev/null \
  || fail "could not start the throwaway container (is $IMAGE on this host?)"
STARTED=1
READY=0
for _ in $(seq 1 30); do
  if docker exec "$NAME" pg_isready -U postgres -d "$DB" >/dev/null 2>&1; then READY=1; break; fi
  sleep "${DRILL_POLL_SECONDS:-2}"
done
[ "$READY" = 1 ] || fail "throwaway database not ready in 60 s"
res PASS "throwaway database ready"

docker exec -i "$NAME" pg_restore -l < "$DUMP" >/dev/null 2>&1 || fail "dump is not a readable custom-format dump (pg_restore -l failed)"
res PASS "dump listing readable"
docker exec -i "$NAME" pg_restore -U postgres -d "$DB" --no-owner --no-privileges --exit-on-error < "$DUMP" >/dev/null 2>&1 \
  || fail "pg_restore failed"
res PASS "pg_restore finished"

BAD=0
for t in $TABLES; do
  R="$(docker exec "$NAME" psql -U postgres -d "$DB" -At -c "select count(*) from public.${t}" 2>/dev/null || true)"
  if ! [[ "$R" =~ ^[0-9]+$ ]]; then res FAIL "table ${t} missing in restore"; BAD=1; continue; fi
  X=""
  [ -n "$EXPECT" ] && X="$(grep -E "^${t}=" "$EXPECT" | head -n 1 | cut -d= -f2)"
  if [ -n "$X" ]; then
    if [ "$R" = "$X" ]; then res PASS "rows ${t}=${R} (expected ${X})"; else res FAIL "rows ${t}=${R}, expected ${X}"; BAD=1; fi
  elif [ "$R" = "0" ]; then res FAIL "rows ${t}=0 (empty)"; BAD=1
  else res PASS "rows ${t}=${R}"; fi
done
res INFO "restore drill took $(( SECONDS - START )) s (RTO sample)"

[ "$BAD" = 0 ] || { summary "FAIL (row counts)"; exit 1; }
summary "PASS"
exit 0
