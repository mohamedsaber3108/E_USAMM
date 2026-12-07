#!/usr/bin/env bash
# Post-release watch. Prints counts only, never log content.
#   1. journalctl line count of 5xx for the backend unit over the window
#   2. the release_watch management command (failed rq jobs, synthetic failures)
# Usage: scripts/release_watch.sh [HOURS]        (default 24)
# Run it as the ubuntu user, with production settings and the backend env file loaded.
# The 5xx count needs gunicorn started with --access-logfile; otherwise it prints 5xx=unknown.
# Env names: DEPLOY_BACKEND_UNIT (default eusam-backend), WATCH_PYTHON, WATCH_MANAGE.
set -uo pipefail

HOURS="${1:-24}"
case "$HOURS" in
  ''|*[!0-9]*) echo "REFUSED: hours must be a whole number" >&2; exit 2 ;;
esac
[ "$HOURS" -ge 1 ] || { echo "REFUSED: hours must be 1 or more" >&2; exit 2; }

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
UNIT="${DEPLOY_BACKEND_UNIT:-eusam-backend}"
if [ -n "${WATCH_PYTHON:-}" ]; then
  PY="$WATCH_PYTHON"
elif [ -x "$HERE/../backend/.venv/bin/python" ]; then
  PY="$HERE/../backend/.venv/bin/python"
else
  PY="python3"
fi
MANAGE="${WATCH_MANAGE:-$HERE/../backend/manage.py}"

echo "release_watch window_hours=$HOURS unit=$UNIT"

# Match an HTTP status of 500-599 as a standalone number after a quoted request line.
if ! systemctl cat "$UNIT" 2>/dev/null | grep -q -- '--access-logfile'; then
  # Without gunicorn access lines in the journal a count of 0 would be false comfort.
  echo "5xx=unknown (no access log)"
elif LOG="$(journalctl -u "$UNIT" --since "$HOURS hours ago" --no-pager -o cat 2>/dev/null)"; then
  COUNT="$(printf '%s\n' "$LOG" | grep -c -E '" 5[0-9]{2}( |$)')"
  echo "journal_5xx_lines=${COUNT:-0}"
else
  echo "journal_5xx_lines=unavailable"
fi
unset LOG

# Thresholds: a count above the limit prints ALERT and the script returns non-zero.
# Env names: WATCH_MAX_FAILED_JOBS (default 5), WATCH_MAX_SYNTHETIC_FAILURES (default 3), WATCH_MAX_5XX (default 20).
BREACH=0
BADENV=0
for NAME in WATCH_MAX_FAILED_JOBS WATCH_MAX_SYNTHETIC_FAILURES WATCH_MAX_5XX; do
  case "${!NAME:-0}" in
    ''|*[!0-9]*) echo "REFUSED: $NAME must be a whole number" >&2; BADENV=1 ;;
  esac
done

if [ "$BADENV" -eq 1 ]; then
  BREACH=1
else
  if [ -n "${COUNT:-}" ] && [ "$COUNT" -gt "${WATCH_MAX_5XX:-20}" ]; then
    echo "ALERT journal_5xx_lines $COUNT > ${WATCH_MAX_5XX:-20}"
    BREACH=1
  fi
  if ! "$PY" "$MANAGE" release_watch --hours "$HOURS" \
    --max-failed-jobs "${WATCH_MAX_FAILED_JOBS:-5}" \
    --max-synthetic-failures "${WATCH_MAX_SYNTHETIC_FAILURES:-3}"; then
    BREACH=1
  fi
fi

if [ "$BREACH" -eq 0 ]; then
  echo "WATCH RESULT: OK"
else
  echo "WATCH RESULT: ALERT. STOP: check the release report and decide on rollback."
  false
fi
