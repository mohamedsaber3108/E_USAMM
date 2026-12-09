#!/usr/bin/env bash
# Test for deploy/release/email_worker_cutover_v1.sh with a fake python, a stateful fake systemctl,
# a temp git repo with a tag, and a temp unit dir.
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
script="$here/../release/email_worker_cutover_v1.sh"
units="$here/../systemd"
tmp="$(mktemp -d)"
fails=0
check() { # name, haystack, needle, expect (1=present, 0=absent)
  if grep -q -F -- "$3" <<<"$2"; then got=1; else got=0; fi
  if [ "$got" = "$4" ]; then echo "ok   $1"; else echo "FAIL $1"; fails=$((fails + 1)); fi
}

# 0. syntax, no exit command, no sourcing of env files, resend is never confirmed
bash -n "$script" && echo "ok   bash -n" || { echo "FAIL bash -n"; fails=$((fails + 1)); }
check "no exit in script" "$(grep -n -E '^[[:space:]]*exit( |$)' "$script")" "." 0
check "no sourcing" "$(grep -n -E '^[[:space:]]*(\.|source) ' "$script")" "." 0
check "resend never confirmed" "$(grep -n 'resend_critical_emails.*--confirm' "$script")" "." 0
check "requeue confirm only after dry run" "$(grep -c 'requeue_email_jobs --confirm' "$script")" "1" 1
check "aws vars unset for manage.py" "$(grep -c 'env -u AWS_ACCESS_KEY_ID -u AWS_SECRET_ACCESS_KEY -u AWS_SESSION_TOKEN' "$script")" "1" 1

# fake repo with a release tag and a deployed sha file
fake="$tmp/repo"
mkdir -p "$fake/backend/.venv/bin" "$fake/deploy/systemd" "$tmp/units" "$tmp/bin" "$tmp/state"
cp "$units"/*.service "$units"/*.timer "$fake/deploy/systemd/"
git -C "$fake" init -q
git -C "$fake" -c user.email=t@t -c user.name=t add deploy
git -C "$fake" -c user.email=t@t -c user.name=t commit -q -m one
git -C "$fake" tag release-11
tagsha="$(git -C "$fake" rev-parse release-11)"
cat > "$fake/backend/.venv/bin/python" <<'FAKE'
#!/usr/bin/env bash
# args: manage.py COMMAND [--confirm]
cmd="$2"; mode="$3"
echo "$cmd $mode" >> "$STATE/calls"
echo "AWSKEY=${AWS_ACCESS_KEY_ID:-unset}" >> "$STATE/envseen"
if [ -e "$STATE/act/eusam-rq-worker" ] && [ "$cmd" = "requeue_email_jobs" ] && [ "$mode" = "--confirm" ]; then echo "worker running during move" >> "$STATE/bad"; fi
case "$cmd" in
  rq_queue_report) echo "QUEUE|name=default|queued=$(cat "$STATE/default")|failed=0|scheduled=0"; echo "QUEUE|name=email|queued=$(cat "$STATE/email")|failed=0|scheduled=0"
    # email jobs show on default until moved, then on the email queue
    if [ "$(cat "$STATE/email")" = "0" ]; then q=default; else q=email; fi
    echo "JOBS|queue=$q|state=queued|function=tasks.notification_tasks.send_course_completion_email|count=36"
    echo "JOBS|queue=default|state=queued|function=api.notifications.tasks.create_notification|count=56"
    if [ "$FAKE_REPORT_FAIL_AFTER_MOVE" = "yes" ] && [ "$(cat "$STATE/email")" != "0" ]; then exit 1; fi
    if [ -n "$FAKE_EXTRA_JOB" ]; then echo "JOBS|queue=default|state=queued|function=$FAKE_EXTRA_JOB|count=1"; fi ;;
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
mkdir -p "$STATE/act" "$STATE/en"
case "$1" in
  cat) printf '[Service]\nExecStart=%s\n' "$FAKE_EXEC" ;;
  is-active) [ -e "$STATE/act/${@: -1}" ] ;;
  is-enabled) [ -e "$STATE/en/${@: -1}" ] ;;
  stop) rm -f "$STATE/act/$2" ;;
  start|restart) if [ "$FAKE_NEVER_START" != "yes" ]; then : > "$STATE/act/$2"; fi ;;
  enable) if [ "$2" = "--now" ]; then u="$3"; else u="$2"; fi
          : > "$STATE/en/$u"
          if [ "$2" = "--now" ] && [ "$FAKE_NEVER_START" != "yes" ]; then : > "$STATE/act/$u"; fi ;;
  disable) if [ "$2" = "--now" ]; then rm -f "$STATE/en/$3" "$STATE/act/$3"; fi ;;
  *) exit 0 ;;
esac
FAKE
chmod +x "$tmp/bin/systemctl"

setup() { # initially active units as words
  echo 56 > "$tmp/state/default"; echo 0 > "$tmp/state/email"
  rm -rf "$tmp/state/act" "$tmp/state/en" "$tmp/state/bad" "$tmp/state/envseen" "$tmp/backups" "$tmp/units"
  mkdir -p "$tmp/state/act" "$tmp/state/en" "$tmp/units"
  : > "$tmp/state/calls"; : > "$tmp/state/sc"
  local u; for u in "$@"; do : > "$tmp/state/act/$u"; done
  printf '%s\n' "$tagsha" > "$fake/backend/.git_sha"
}
runit() { # extra env words...
  env -i PATH="$tmp/bin:/usr/bin:/bin" HOME="$tmp" STATE="$tmp/state" REPO="$fake" UNIT_DIR="$tmp/units" SUDO= \
    BACKUP_DIR="$tmp/backups" WAIT_SECS=0 RELEASE_TAG=release-11 FAKE_MOVED=56 FAKE_RESEND_MODE="DRY-RUN" \
    AWS_ACCESS_KEY_ID=OLDSTALE FAKE_EXEC="/x/python manage.py rqworker default" "$@" /bin/bash "$script" 2>&1
}

# 1. happy path with the default worker running: stopped before the move, then restarted
setup eusam-rq-worker
out="$(runit START_DEFAULT_WORKER=yes)"
sc="$(cat "$tmp/state/sc")"
check "step 0 release ok" "$out" "PASS step 0: deployed commit is release-11" 1
check "step 1 pass" "$out" "PASS step 1" 1
check "step 2 moved 56" "$out" "PASS step 2: moved 56 of 56" 1
check "worker stopped before move" "$out" "stopped eusam-rq-worker before the move" 1
check "worker not running during move" "$(cat "$tmp/state/bad" 2>/dev/null)" "running during move" 0
check "step 3 not started" "$out" "NOT started" 1
check "email worker not enabled" "$sc" "enable --now eusam-rq-email-worker" 0
check "default worker enabled" "$sc" "enable eusam-rq-worker" 1
check "default worker restarted" "$sc" "restart eusam-rq-worker" 1
check "stale AWS var removed" "$(cat "$tmp/state/envseen")" "OLDSTALE" 0
check "timer enabled" "$sc" "enable --now eusam-email-monitor.timer" 1
check "step 6 pass" "$out" "PASS step 6" 1
check "resend counts printed" "$out" "SUMMARY| resend dry run: TYPE|course_completion|found=36|will_send=30" 1
check "pre_gate printed" "$out" "resend dry run: pre_gate_included=4" 1
check "done line" "$out" "SUMMARY| DONE" 1
check "unit files copied" "$(ls "$tmp/units")" "eusam-rq-email-worker.service" 1
check "resend called without confirm" "$(grep resend "$tmp/state/calls")" "confirm" 0
check "queue report saved" "$(ls "$tmp/backups")" "rq_queue_report-before" 1

# 2. no gate: JOBS lines printed, stops at step 4, worker stays stopped, not started
setup eusam-rq-worker
out="$(runit)"
check "gate message" "$out" "set START_DEFAULT_WORKER=yes to start; translate_course jobs may spend AI credits" 1
check "gate lists jobs" "$out" "function=api.notifications.tasks.create_notification|count=56" 1
check "gate stops: no step 5" "$out" "step 5" 0
check "gate not a failure" "$out" "FAIL" 0
check "gate: not restarted" "$(cat "$tmp/state/sc")" "restart eusam-rq-worker" 0
check "gate says stays stopped" "$out" "stopped by this run and stays stopped" 1
# step-4 list is fresh: moved email jobs must not be listed as waiting on default
gate_list="$(grep -F 'SUMMARY|   JOBS' <<<"$out")"
check "gate list: moved email job not on default" "$gate_list" "send_course_completion_email" 0
check "gate list: still lists create_notification" "$gate_list" "create_notification|count=56" 1
check "gate list says fresh" "$out" "fresh report, after the move" 1
# fresh report fails: clear message, not a failure
setup eusam-rq-worker
out="$(runit FAKE_REPORT_FAIL_AFTER_MOVE=yes)"
check "gate fallback message" "$out" "could not read a fresh queue report" 1
check "gate fallback not a failure" "$out" "FAIL" 0

# 3. second run: idempotent, nothing to move, units unchanged
setup eusam-rq-worker
runit START_DEFAULT_WORKER=yes > /dev/null
echo 0 > "$tmp/state/default"
out="$(runit START_DEFAULT_WORKER=yes)"
check "rerun nothing to move" "$out" "PASS step 2: nothing to move" 1
check "rerun unit unchanged" "$out" "already installed, unchanged" 1
check "rerun done" "$out" "SUMMARY| DONE" 1

# 4. SES ready starts the email worker
setup
out="$(runit SES_PRODUCTION_READY=yes START_DEFAULT_WORKER=yes)"
check "ready: email worker enabled" "$(cat "$tmp/state/sc")" "enable --now eusam-rq-email-worker" 1
check "ready: step 3 pass" "$out" "PASS step 3: eusam-rq-email-worker enabled and running" 1

# 5. email worker running without SES ready is stopped
setup eusam-rq-email-worker
out="$(runit START_DEFAULT_WORKER=yes)"
check "email worker stopped" "$(cat "$tmp/state/sc")" "stop eusam-rq-email-worker" 1
check "email stop said" "$out" "It is now stopped" 1
check "email worker not active after" "$(ls "$tmp/state/act")" "eusam-rq-email-worker" 0

# 6. a move that does not match stops; undo only names what this run changed
setup eusam-rq-worker
out="$(runit FAKE_MOVED=10 START_DEFAULT_WORKER=yes)"
check "partial move fails" "$out" "FAIL step 2" 1
check "undo printed" "$out" "UNDO" 1
check "stops after fail: no step 3" "$out" "step 3" 0
check "undo: worker stopped by run" "$out" "This run stopped eusam-rq-worker and it is still stopped" 1
check "undo: no email worker line" "$out" "disable --now eusam-rq-email-worker" 0
check "undo: no timer line" "$out" "disable --now eusam-email-monitor.timer" 0
setup
out="$(runit FAKE_MOVED=10)"
check "undo does not tell to stop an untouched worker" "$out" "stop eusam-rq-worker" 0

# 7. default worker that serves email gets the repo unit, with restore commands if replaced
setup
out="$(runit FAKE_EXEC="/x/python manage.py rqworker default email" START_DEFAULT_WORKER=yes)"
check "bad default unit replaced" "$out" "installing the repo copy" 1
check "still bad stops" "$out" "FAIL step 4" 1
setup
echo old > "$tmp/units/eusam-rq-worker.service"
out="$(runit FAKE_EXEC="/x/python manage.py rqworker default email" START_DEFAULT_WORKER=yes)"
check "restore cp from backup" "$out" "sudo cp $tmp/backups/eusam-rq-worker.service." 1
check "restore daemon-reload" "$out" "sudo systemctl daemon-reload" 1

# 8. resend output not marked dry run stops; timer undo present
setup
out="$(runit FAKE_RESEND_MODE=SEND START_DEFAULT_WORKER=yes)"
check "non dry run stops" "$out" "FAIL step 7" 1
check "timer undo (enabled by run)" "$out" "disable --now eusam-email-monitor.timer" 1
check "worker started by run undo" "$out" "sudo systemctl stop eusam-rq-worker" 1
check "moved jobs note" "$out" "56 moved email job(s) stay safe" 1

# 9. units not active after start
setup
out="$(runit FAKE_NEVER_START=yes START_DEFAULT_WORKER=yes)"
check "inactive default worker fails" "$out" "FAIL step 4: eusam-rq-worker is not active" 1

# 10. unknown mail job name aborts before anything changes
setup eusam-rq-worker
out="$(runit FAKE_EXTRA_JOB=api.x.send_mail_digest START_DEFAULT_WORKER=yes)"
check "unknown mail job aborts" "$out" "FAIL step 1: unknown job name(s) containing 'mail'" 1
check "worker untouched on abort" "$(cat "$tmp/state/sc")" "stop eusam-rq-worker" 0
check "nothing moved on abort" "$(grep -c requeue "$tmp/state/calls")" "0" 1

# 11. wrong deployed commit or missing tag stops at step 0
setup
echo 0000000000000000000000000000000000000000 > "$fake/backend/.git_sha"
out="$(runit)"
check "wrong commit stops" "$out" "FAIL step 0: deployed commit check failed" 1
check "wrong commit: no manage.py call" "$(cat "$tmp/state/calls")" "rq_queue_report" 0
setup
out="$(runit RELEASE_TAG=)"
check "no tag stops" "$out" "RELEASE_TAG is not set" 1

rm -r "$tmp"
if [ "$fails" -eq 0 ]; then echo "ALL PASS"; else echo "$fails FAILED"; fi
[ "$fails" -eq 0 ]
