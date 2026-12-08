#!/usr/bin/env bash
# Test for deploy/release/email_worker_cutover_v1.sh with a fake python, fake systemctl and temp unit dir.
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
script="$here/../release/email_worker_cutover_v1.sh"
units="$here/../systemd"
tmp="$(mktemp -d)"
fails=0
check() { # name, haystack, needle, expect (1=present, 0=absent)
  if grep -q -- "$3" <<<"$2"; then got=1; else got=0; fi
  if [ "$got" = "$4" ]; then echo "ok   $1"; else echo "FAIL $1"; fails=$((fails + 1)); fi
}

# 0. syntax, no exit command, resend is never confirmed
bash -n "$script" && echo "ok   bash -n" || { echo "FAIL bash -n"; fails=$((fails + 1)); }
check "no exit in script" "$(grep -n -E '^[[:space:]]*exit( |$)' "$script")" "." 0
check "resend never confirmed" "$(grep -n 'resend_critical_emails.*--confirm' "$script")" "." 0
check "requeue confirm only after dry run" "$(grep -c 'requeue_email_jobs --confirm' "$script")" "^1$" 1

# fake repo
fake="$tmp/repo"
mkdir -p "$fake/backend/.venv/bin" "$fake/deploy/systemd" "$tmp/units" "$tmp/bin" "$tmp/state"
cp "$units"/*.service "$units"/*.timer "$fake/deploy/systemd/"
cat > "$fake/backend/.venv/bin/python" <<'FAKE'
#!/usr/bin/env bash
# args: manage.py COMMAND [--confirm]
cmd="$2"; mode="$3"
echo "$cmd $mode" >> "$STATE/calls"
case "$cmd" in
  rq_queue_report) echo "QUEUE|name=default|queued=$(cat "$STATE/default")|failed=0|scheduled=0"; echo "QUEUE|name=email|queued=$(cat "$STATE/email")|failed=0|scheduled=0" ;;
  requeue_email_jobs)
    n="$(cat "$STATE/default")"
    if [ "$mode" = "--confirm" ]; then
      echo "MODE|MOVE"; echo "$n" > "$STATE/email"; echo 0 > "$STATE/default"
      echo "RESULT|email_jobs_found=$n|moved=$FAKE_MOVED|failed=0|missing=0"
    else
      echo "MODE|DRY-RUN"; echo "RESULT|email_jobs_found=$n|moved=0|failed=0|missing=0"
    fi ;;
  resend_critical_emails)
    echo "MODE|$FAKE_RESEND_MODE"; echo "TYPE|course_completion|found=36|will_send=30|skipped=6 []"; echo "pre_gate_included=4"; echo "oldest_completion_included=2026-10-01|since_days=60" ;;
esac
FAKE
chmod +x "$fake/backend/.venv/bin/python"
cat > "$tmp/bin/systemctl" <<'FAKE'
#!/usr/bin/env bash
echo "$@" >> "$STATE/sc"
case "$1" in
  cat) printf '[Service]\nExecStart=%s\n' "$FAKE_EXEC" ;;
  is-active|is-enabled) if [ "$FAKE_ACTIVE" = "yes" ]; then exit 0; else exit 3; fi ;;
  *) exit 0 ;;
esac
FAKE
chmod +x "$tmp/bin/systemctl"

runit() { # extra env words...
  echo 56 > "$tmp/state/default"; echo 0 > "$tmp/state/email"; : > "$tmp/state/calls"; : > "$tmp/state/sc"
  env -i PATH="$tmp/bin:/usr/bin:/bin" HOME="$tmp" STATE="$tmp/state" REPO="$fake" UNIT_DIR="$tmp/units" SUDO= \
    BACKUP_DIR="$tmp/backups" WAIT_SECS=0 ENV_FILES=/nonexistent FAKE_MOVED=56 FAKE_RESEND_MODE="DRY-RUN" \
    FAKE_EXEC="/x/python manage.py rqworker default" FAKE_ACTIVE=yes "$@" /bin/bash "$script" 2>&1
}

# 1. happy path, email worker not started
out="$(runit)"
check "step 1 pass" "$out" "PASS step 1" 1
check "step 2 moved 56" "$out" "PASS step 2: moved 56 of 56" 1
check "step 3 not started" "$out" "NOT started" 1
check "email worker not enabled" "$(cat "$tmp/state/sc")" "enable --now eusam-rq-email-worker" 0
check "default worker started" "$(cat "$tmp/state/sc")" "enable --now eusam-rq-worker" 1
check "timer enabled" "$(cat "$tmp/state/sc")" "enable --now eusam-email-monitor.timer" 1
check "step 6 pass" "$out" "PASS step 6" 1
check "resend counts printed" "$out" "SUMMARY| resend dry run: TYPE|course_completion|found=36|will_send=30" 1
check "pre_gate printed" "$out" "resend dry run: pre_gate_included=4" 1
check "done line" "$out" "SUMMARY| DONE" 1
check "unit files copied" "$(ls "$tmp/units")" "eusam-rq-email-worker.service" 1
check "resend called without confirm" "$(grep resend "$tmp/state/calls")" "confirm" 0
check "queue report saved" "$(ls "$tmp/backups")" "rq_queue_report-before" 1

# 2. second run: idempotent, nothing to move, units unchanged
echo 0 > "$tmp/state/default"
out="$(env -i PATH="$tmp/bin:/usr/bin:/bin" HOME="$tmp" STATE="$tmp/state" REPO="$fake" UNIT_DIR="$tmp/units" SUDO= \
  BACKUP_DIR="$tmp/backups" WAIT_SECS=0 ENV_FILES=/nonexistent FAKE_MOVED=0 FAKE_RESEND_MODE="DRY-RUN" \
  FAKE_EXEC="/x/python manage.py rqworker default" FAKE_ACTIVE=yes /bin/bash "$script" 2>&1)"
check "rerun nothing to move" "$out" "PASS step 2: nothing to move" 1
check "rerun unit unchanged" "$out" "already installed, unchanged" 1
check "rerun done" "$out" "SUMMARY| DONE" 1

# 3. SES ready starts the email worker
out="$(runit SES_PRODUCTION_READY=yes)"
check "ready: email worker enabled" "$(cat "$tmp/state/sc")" "enable --now eusam-rq-email-worker" 1
check "ready: step 3 pass" "$out" "PASS step 3: eusam-rq-email-worker enabled and running" 1

# 4. a move that does not match stops and prints the undo
out="$(runit FAKE_MOVED=10)"
check "partial move fails" "$out" "FAIL step 2" 1
check "undo printed" "$out" "UNDO" 1
check "stops after fail: no step 3" "$out" "step 3" 0

# 5. default worker that serves email gets the repo unit
out="$(runit FAKE_EXEC="/x/python manage.py rqworker default email")"
check "bad default unit replaced" "$out" "installing the repo copy" 1
check "still bad stops" "$out" "FAIL step 4" 1

# 6. resend output not marked dry run stops
out="$(runit FAKE_RESEND_MODE=SEND)"
check "non dry run stops" "$out" "FAIL step 7" 1

# 7. units not active after start
out="$(runit FAKE_ACTIVE=no)"
check "inactive default worker fails" "$out" "FAIL step 4: eusam-rq-worker is not active" 1

rm -r "$tmp"
if [ "$fails" -eq 0 ]; then echo "ALL PASS"; else echo "$fails FAILED"; fi
[ "$fails" -eq 0 ]
