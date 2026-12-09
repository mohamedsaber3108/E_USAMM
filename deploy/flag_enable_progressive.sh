#!/usr/bin/env bash
# Progressive flag enable (P12-S2-T04, ADR-P12-005). Owner-run on the host. ONE flag per run.
#
# Turns one feature flag on in the flags env file, restarts the backend unit, waits, then checks
# health (and the release watch, if set). If any check fails it puts the file back to the old
# value, restarts again, and prints the undo result. It never prints other lines of the file.
#
# Usage:
#   deploy/flag_enable_progressive.sh FLAG_NAME [--dry-run]
# Run one flag, read the SUMMARY, wait, then run the next flag. Do not run two at once.
#
# Env names (optional):
#   FLAGS_FILE        default /etc/eusam/flags.env
#   BACKEND_UNIT      default eusam-backend
#   HEALTH_URL        default http://127.0.0.1:8002/api/v1/health/
#   HEALTH_TRIES      default 5 (checks in a row that must all be healthy)
#   SETTLE_SECONDS    default 20 (wait after restart) and between checks
#   WATCH_CMD         optional command run after health, for example scripts/release_watch.sh 1
#   SUDO, SYSTEMCTL   default sudo and systemctl
# Refused: names with PAYMENT in them (live payments need the sandbox E2E and the owner), names
# that are not UPPER_CASE words, a missing flags file.
# Exit codes: 0 on, or already on. 1 failed and switched back. 2 bad arguments. 3 refused.
set -uo pipefail

FLAG=""; DRY=0
while [ "$#" -gt 0 ]; do
  case "$1" in
    --dry-run) DRY=1 ;;
    -h|--help) awk 'NR>1 && /^#/ {print; next} NR>1 {exit}' "$0"; exit 0 ;;
    -*) echo "unknown argument: $1" >&2; exit 2 ;;
    *) [ -z "$FLAG" ] || { echo "only one flag per run" >&2; exit 2; }; FLAG="$1" ;;
  esac
  shift
done
[ -n "$FLAG" ] || { echo "flag name required" >&2; exit 2; }

FILE="${FLAGS_FILE:-/etc/eusam/flags.env}"
UNIT="${BACKEND_UNIT:-eusam-backend}"
URL="${HEALTH_URL:-http://127.0.0.1:8002/api/v1/health/}"
TRIES="${HEALTH_TRIES:-5}"
SETTLE="${SETTLE_SECONDS:-20}"
SUDO="${SUDO-sudo}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"
for n in TRIES SETTLE; do
  [[ "${!n}" =~ ^[0-9]+$ ]] || { echo "$n must be a number" >&2; exit 2; }
done
[ "$TRIES" -ge 1 ] || { echo "HEALTH_TRIES must be 1 or more" >&2; exit 2; }

RES=()
say() { printf '%s\n' "$*"; }
res() { RES+=("$1|$2"); say "[$1] $2"; }
summary() {
  say ""
  say "================= SUMMARY ================="
  say "SUMMARY|flag=${FLAG}"
  local l
  for l in "${RES[@]:-}"; do [ -n "$l" ] && say "SUMMARY|$l"; done
  say "SUMMARY|RESULT=$1"
}
refuse() { res REFUSE "$1"; summary "REFUSED. Nothing was changed."; exit 3; }

[[ "$FLAG" =~ ^[A-Z][A-Z0-9_]*$ ]] || refuse "flag name must be UPPER_CASE words"
case "$FLAG" in *PAYMENT*) refuse "payment flags are not enabled by this script" ;; esac
[ -f "$FILE" ] || refuse "flags file not found: $FILE"

CUR="$(grep -E "^${FLAG}=" "$FILE" | tail -n 1 | cut -d= -f2-)"
if [ "$DRY" = 1 ]; then
  say "=== DRY RUN. Nothing is written or restarted. ==="
  say "PLAN: ${FLAG} is now '${CUR:-unset}' in ${FILE}. Set it to true, restart ${UNIT}, wait ${SETTLE} s,"
  say "PLAN: check ${URL} ${TRIES} times for status healthy${WATCH_CMD:+, then run the watch command}."
  say "PLAN: on any failure put '${CUR:-unset}' back and restart ${UNIT} again."
  exit 0
fi
if [ "$CUR" = "true" ]; then
  res PASS "${FLAG} is already true. Nothing changed."
  summary "PASS (no change)"; exit 0
fi

TMP="$(mktemp)"; BAK="$(mktemp)"
trap 'rm -f -- "$TMP" "$BAK"' EXIT
cp -- "$FILE" "$BAK" || refuse "cannot read $FILE"

write_value() {  # $1 = value, empty means remove the line
  awk -v k="$FLAG" -v v="$1" 'BEGIN{done=0} index($0,k"=")==1 {if(!done&&v!=""){print k"="v; done=1}; next} {print} END{if(!done&&v!="")print k"="v}' "$BAK" > "$TMP"
  $SUDO cp -- "$TMP" "$FILE"
}
restart() { $SUDO $SYSTEMCTL restart "$UNIT"; }

check() {
  local i body
  sleep "$SETTLE"
  for i in $(seq 1 "$TRIES"); do
    body="$(curl -fsS --max-time 10 "$URL" 2>/dev/null)" || { res FAIL "health check $i of $TRIES: no answer"; return 1; }
    printf '%s' "$body" | grep -Eq '"status": *"healthy"' || { res FAIL "health check $i of $TRIES: not healthy"; return 1; }
    [ "$i" -lt "$TRIES" ] && sleep "$SETTLE"
  done
  res PASS "health healthy ${TRIES} of ${TRIES} checks"
  if [ -n "${WATCH_CMD:-}" ]; then
    if $WATCH_CMD >/dev/null 2>&1; then res PASS "watch command ok"; else res FAIL "watch command reported an alert"; return 1; fi
  fi
  return 0
}

write_value "true" || { res FAIL "could not write $FILE"; summary "FAIL. File may be unchanged."; exit 1; }
res PASS "${FLAG}=true written"
if restart && check; then
  summary "PASS (${FLAG} is ON. Run the next flag only after you look at the site.)"
  exit 0
fi

res FAIL "switching ${FLAG} back to '${CUR:-unset}'"
write_value "$CUR"
if restart; then res PASS "restored old value and restarted ${UNIT}"; else res FAIL "restart after undo failed. Run: sudo systemctl status ${UNIT}"; fi
summary "FAIL (switched back)"
exit 1
